"""Policy conflict detection and cross-seller comparison service."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import PolicyClause, Product, Seller
from app.repositories.embedding_repository import EmbeddingRepository, cosine_similarity_scores
from app.services.param2_client import Param2EmbeddingClient


class PolicyComparisonService:
    """Detects equivalent policy conflicts and compares seller protections."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = EmbeddingRepository(db)

    def _same_applicability(self, a: PolicyClause, b: PolicyClause) -> bool:
        """Compare ONLY when product/category, seller, remedy, and applicability match."""
        if a.id == b.id:
            return False
        if a.remedy_type != b.remedy_type:
            return False
        if a.seller_name.lower() != b.seller_name.lower():
            return False
        if a.category.lower() != b.category.lower():
            return False
        # Do not compare warranty (months) against replacement (days)
        if a.duration_unit and b.duration_unit and a.duration_unit != b.duration_unit:
            return False
        scope_a = (a.product_scope or "").lower().strip()
        scope_b = (b.product_scope or "").lower().strip()
        if scope_a and scope_b and scope_a != scope_b:
            return False
        return True

    def detect_conflicts(
        self,
        seller_name: str | None = None,
        category: str | None = None,
        product_name: str | None = None,
        client: Param2EmbeddingClient | None = None,
    ) -> list[dict[str, Any]]:
        """Identify conflicting values across equivalent policy documents."""
        query = self.db.query(PolicyClause)
        if seller_name:
            query = query.filter(PolicyClause.seller_name == seller_name)
        if category:
            query = query.filter(PolicyClause.category == category)
        clauses = query.order_by(PolicyClause.id.asc()).all()

        # Load Param 2 embeddings if available to enrich semantic alignment score
        emb_rows, matrix = self.repo.load_policy_vectors(clause_ids=[c.id for c in clauses])
        vec_by_clause_id: dict[int, Any] = {}
        for idx, row in enumerate(emb_rows):
            vec_by_clause_id[row.clause_id] = matrix[idx]

        conflicts: list[dict[str, Any]] = []
        seen_pairs: set[tuple[int, int]] = set()

        product_haystack = (product_name or "").lower()
        if product_name:
            prod_row = self.db.query(Product).filter(Product.name == product_name).first()
            if prod_row:
                product_haystack = f"{product_name} {prod_row.description}".lower()

        for i in range(len(clauses)):
            for j in range(i + 1, len(clauses)):
                a = clauses[i]
                b = clauses[j]
                if not self._same_applicability(a, b):
                    continue
                if a.document_id == b.document_id:
                    continue
                if product_name and a.product_scope:
                    scopes = [s.strip().lower() for s in a.product_scope.split(",")]
                    if not any(s in product_haystack for s in scopes) and "all" not in scopes:
                        continue

                diffs: list[str] = []
                if a.duration_value is not None and b.duration_value is not None and a.duration_value != b.duration_value:
                    diffs.append(
                        f"Duration mismatch: {a.duration_value} {a.duration_unit or ''} vs {b.duration_value} {b.duration_unit or ''}".strip()
                    )
                if a.counting_basis and b.counting_basis and a.counting_basis != b.counting_basis:
                    diffs.append(f"Counting basis mismatch: {a.counting_basis} vs {b.counting_basis}")

                if not diffs:
                    continue

                pair_key = (min(a.id, b.id), max(a.id, b.id))
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                sim_score: float | None = None
                if a.id in vec_by_clause_id and b.id in vec_by_clause_id:
                    va = vec_by_clause_id[a.id]
                    vb = vec_by_clause_id[b.id]
                    sim_score = round(float(cosine_similarity_scores(va, vb.reshape(1, -1))[0]), 4)

                precautionary_days = None
                if a.duration_value is not None and b.duration_value is not None and a.duration_unit == "days":
                    precautionary_days = min(a.duration_value, b.duration_value)

                conflicts.append(
                    {
                        "conflict_id": f"CONF-{a.id}-{b.id}",
                        "seller_name": a.seller_name,
                        "category": a.category,
                        "remedy_type": a.remedy_type,
                        "semantic_similarity": sim_score,
                        "review_required": True,
                        "precautionary_shorter_window_days": precautionary_days,
                        "detected_difference": "; ".join(diffs),
                        "source_a": {
                            "clause_id": a.id,
                            "clause_code": a.clause_code,
                            "document_title": a.document.title if a.document else "",
                            "policy_version": a.document.policy_version if a.document else "",
                            "source_page": a.source_page,
                            "remedy_type": a.remedy_type,
                            "duration_value": a.duration_value,
                            "duration_unit": a.duration_unit,
                            "counting_basis": a.counting_basis,
                            "content": a.content,
                        },
                        "source_b": {
                            "clause_id": b.id,
                            "clause_code": b.clause_code,
                            "document_title": b.document.title if b.document else "",
                            "policy_version": b.document.policy_version if b.document else "",
                            "source_page": b.source_page,
                            "remedy_type": b.remedy_type,
                            "duration_value": b.duration_value,
                            "duration_unit": b.duration_unit,
                            "counting_basis": b.counting_basis,
                            "content": b.content,
                        },
                        "note": (
                            "Potential policy inconsistency detected. Legal precedence is not assumed; "
                            "consider using the shorter precautionary deadline."
                        ),
                    }
                )

        return conflicts

    def compare_sellers_for_product(self, product_query: str) -> dict[str, Any]:
        """Compare price, return, replacement, warranty, exclusions, and docs across sellers."""
        products = self.db.query(Product).order_by(Product.id.asc()).all()
        q_lower = product_query.strip().lower()
        matched = [
            p for p in products
            if q_lower in p.name.lower() or q_lower in f"{p.brand} {p.name}".lower() or q_lower in (p.model_number or "").lower()
        ]
        if not matched:
            return {"query": product_query, "offers": [], "available_products": sorted({p.name for p in products})}

        offers: list[dict[str, Any]] = []
        for p in matched:
            seller: Seller | None = p.seller
            seller_name = seller.name if seller else "Unknown Seller"
            seller_clauses = (
                self.db.query(PolicyClause)
                .filter(
                    PolicyClause.seller_name == seller_name,
                    PolicyClause.category.in_([p.category, "All", "General"]),
                )
                .all()
            )
            exclusions = [c.content for c in seller_clauses if c.clause_type == "exception"]
            docs = [c.content for c in seller_clauses if c.clause_type == "documentation"]
            restrictions = [c.content for c in seller_clauses if c.clause_type == "condition"]

            missing_fields: list[str] = []
            if p.return_duration_days is None:
                missing_fields.append("return_duration_days")
            if p.replacement_duration_days is None:
                missing_fields.append("replacement_duration_days")
            if p.warranty_duration_months is None:
                missing_fields.append("warranty_duration_months")

            offers.append(
                {
                    "product_id": p.id,
                    "product_name": p.name,
                    "brand": p.brand,
                    "category": p.category,
                    "model_number": p.model_number,
                    "seller_name": seller_name,
                    "seller_type": seller.seller_type if seller else "unknown",
                    "price_inr": float(p.default_price),
                    "return_duration_days": p.return_duration_days,
                    "return_counting_basis": p.return_counting_basis,
                    "replacement_duration_days": p.replacement_duration_days,
                    "replacement_counting_basis": p.replacement_counting_basis,
                    "warranty_duration_months": p.warranty_duration_months,
                    "warranty_provider": p.warranty_provider,
                    "pickup_available": seller.pickup_available if seller else None,
                    "return_restrictions": restrictions[:2],
                    "important_exclusions": exclusions[:3],
                    "required_documentation": docs[:2],
                    "missing_information": missing_fields,
                }
            )

        offers.sort(key=lambda o: o["price_inr"])
        return {
            "query": product_query,
            "offers": offers,
            "available_products": sorted({p.name for p in products}),
        }
