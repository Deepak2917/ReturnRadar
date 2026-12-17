"""Repository for persistent embeddings and NumPy cosine similarity search."""

from __future__ import annotations

import json
from typing import Sequence

import numpy as np
from sqlalchemy.orm import Session

from app.models import IssueExemplar, PolicyClause, PolicyEmbedding, Product, ProductEmbedding
from app.services.param2_client import Param2EmbeddingClient
from app.utils.text_utils import sha256_text


def cosine_similarity_scores(query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """Compute cosine similarity between a 1-D query vector and 2-D document matrix."""
    if matrix.size == 0:
        return np.empty((0,), dtype=np.float32)

    q = np.asarray(query_vec, dtype=np.float32)
    q_norm = float(np.linalg.norm(q))
    if q_norm == 0.0:
        return np.zeros((matrix.shape[0],), dtype=np.float32)
    q_unit = q / q_norm

    m = np.asarray(matrix, dtype=np.float32)
    m_norms = np.linalg.norm(m, axis=1, keepdims=True)
    m_norms = np.where(m_norms == 0.0, 1.0, m_norms)
    m_unit = m / m_norms
    return (m_unit @ q_unit).astype(np.float32)


def build_product_embedding_text(product: Product) -> str:
    """Construct concise, privacy-safe text for product indexing."""
    seller_name = product.seller.name if product.seller else "Unknown Seller"
    parts = [
        f"Product: {product.name}",
        f"Brand: {product.brand}",
        f"Category: {product.category}",
    ]
    if product.model_number:
        parts.append(f"Model: {product.model_number}")
    parts.append(f"Seller: {seller_name}")
    parts.append(f"Description: {product.description}")
    return " | ".join(parts)


def build_clause_embedding_text(clause: PolicyClause) -> str:
    """Construct structured policy clause text preserving headings and scope."""
    parts = [
        f"Seller: {clause.seller_name}",
        f"Category: {clause.category}",
        f"Type: {clause.clause_type}",
        f"Remedy: {clause.remedy_type}",
        f"Section: {clause.section_title}",
    ]
    if clause.product_scope:
        parts.append(f"Scope: {clause.product_scope}")
    parts.append(clause.content)
    return " | ".join(parts)


def clause_channel(clause: PolicyClause) -> str:
    """Map clause_type to one of the four exception-aware retrieval channels."""
    if clause.clause_type == "exception" or clause.is_mandatory_exception:
        return "exception"
    if clause.clause_type in {"condition", "documentation"}:
        return "condition"
    if clause.clause_type in {"warranty", "alternative_support"}:
        return "alternative"
    return "general"


class EmbeddingRepository:
    """Manages persistent SQLite embeddings and incremental Param 2 indexing."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def sync_product_embeddings(self, client: Param2EmbeddingClient, model_id: str) -> dict[str, int]:
        """Index products only when missing or content_hash changed."""
        products = self.db.query(Product).order_by(Product.id.asc()).all()
        to_embed: list[tuple[Product, str, str]] = []
        skipped = 0

        for product in products:
            text = build_product_embedding_text(product)
            digest = sha256_text(text)
            existing = (
                self.db.query(ProductEmbedding)
                .filter(ProductEmbedding.product_id == product.id, ProductEmbedding.model_id == model_id)
                .first()
            )
            if existing and existing.content_hash == digest:
                skipped += 1
                continue
            to_embed.append((product, text, digest))

        if to_embed:
            vectors = client.embed_documents([item[1] for item in to_embed])
            for idx, (product, text, digest) in enumerate(to_embed):
                vec = vectors[idx]
                existing = (
                    self.db.query(ProductEmbedding)
                    .filter(ProductEmbedding.product_id == product.id, ProductEmbedding.model_id == model_id)
                    .first()
                )
                vec_json = json.dumps([round(float(x), 7) for x in vec.tolist()])
                if existing:
                    existing.content_text = text
                    existing.content_hash = digest
                    existing.dimension = int(vec.shape[0])
                    existing.vector_json = vec_json
                else:
                    self.db.add(
                        ProductEmbedding(
                            product_id=product.id,
                            content_text=text,
                            content_hash=digest,
                            model_id=model_id,
                            dimension=int(vec.shape[0]),
                            vector_json=vec_json,
                        )
                    )
            self.db.commit()

        return {"indexed": len(to_embed), "skipped": skipped, "total": len(products)}

    def sync_policy_embeddings(self, client: Param2EmbeddingClient, model_id: str) -> dict[str, int]:
        """Index policy clauses only when missing or content_hash changed."""
        clauses = self.db.query(PolicyClause).order_by(PolicyClause.id.asc()).all()
        to_embed: list[tuple[PolicyClause, str, str, str]] = []
        skipped = 0

        for clause in clauses:
            text = build_clause_embedding_text(clause)
            digest = sha256_text(text)
            channel = clause_channel(clause)
            existing = (
                self.db.query(PolicyEmbedding)
                .filter(PolicyEmbedding.clause_id == clause.id, PolicyEmbedding.model_id == model_id)
                .first()
            )
            if existing and existing.content_hash == digest and existing.channel == channel:
                skipped += 1
                continue
            to_embed.append((clause, channel, text, digest))

        if to_embed:
            vectors = client.embed_documents([item[2] for item in to_embed])
            for idx, (clause, channel, text, digest) in enumerate(to_embed):
                vec = vectors[idx]
                existing = (
                    self.db.query(PolicyEmbedding)
                    .filter(PolicyEmbedding.clause_id == clause.id, PolicyEmbedding.model_id == model_id)
                    .first()
                )
                vec_json = json.dumps([round(float(x), 7) for x in vec.tolist()])
                if existing:
                    existing.channel = channel
                    existing.content_text = text
                    existing.content_hash = digest
                    existing.dimension = int(vec.shape[0])
                    existing.vector_json = vec_json
                else:
                    self.db.add(
                        PolicyEmbedding(
                            clause_id=clause.id,
                            channel=channel,
                            content_text=text,
                            content_hash=digest,
                            model_id=model_id,
                            dimension=int(vec.shape[0]),
                            vector_json=vec_json,
                        )
                    )
            self.db.commit()

        return {"indexed": len(to_embed), "skipped": skipped, "total": len(clauses)}

    def sync_issue_exemplars(self, client: Param2EmbeddingClient, model_id: str) -> dict[str, int]:
        """Index curated multilingual issue exemplars only when missing or changed."""
        exemplars = self.db.query(IssueExemplar).order_by(IssueExemplar.id.asc()).all()
        to_embed: list[tuple[IssueExemplar, str]] = []
        skipped = 0

        for ex in exemplars:
            digest = sha256_text(ex.example_text)
            if ex.model_id == model_id and ex.content_hash == digest and ex.vector_json:
                skipped += 1
                continue
            to_embed.append((ex, digest))

        if to_embed:
            vectors = client.embed_documents([item[0].example_text for item in to_embed])
            for idx, (ex, digest) in enumerate(to_embed):
                vec = vectors[idx]
                ex.content_hash = digest
                ex.model_id = model_id
                ex.dimension = int(vec.shape[0])
                ex.vector_json = json.dumps([round(float(x), 7) for x in vec.tolist()])
            self.db.commit()

        return {"indexed": len(to_embed), "skipped": skipped, "total": len(exemplars)}

    def load_product_vectors(self, product_ids: Sequence[int] | None = None) -> tuple[list[ProductEmbedding], np.ndarray]:
        query = self.db.query(ProductEmbedding)
        if product_ids is not None:
            if not product_ids:
                return [], np.empty((0, 0), dtype=np.float32)
            query = query.filter(ProductEmbedding.product_id.in_(list(product_ids)))
        rows = query.order_by(ProductEmbedding.id.asc()).all()
        if not rows:
            return [], np.empty((0, 0), dtype=np.float32)
        matrix = np.asarray([json.loads(r.vector_json) for r in rows], dtype=np.float32)
        return rows, matrix

    def load_policy_vectors(
        self,
        channel: str | None = None,
        clause_ids: Sequence[int] | None = None,
    ) -> tuple[list[PolicyEmbedding], np.ndarray]:
        query = self.db.query(PolicyEmbedding)
        if channel:
            query = query.filter(PolicyEmbedding.channel == channel)
        if clause_ids is not None:
            if not clause_ids:
                return [], np.empty((0, 0), dtype=np.float32)
            query = query.filter(PolicyEmbedding.clause_id.in_(list(clause_ids)))
        rows = query.order_by(PolicyEmbedding.id.asc()).all()
        if not rows:
            return [], np.empty((0, 0), dtype=np.float32)
        matrix = np.asarray([json.loads(r.vector_json) for r in rows], dtype=np.float32)
        return rows, matrix

    def load_issue_exemplar_vectors(self) -> tuple[list[IssueExemplar], np.ndarray]:
        rows = (
            self.db.query(IssueExemplar)
            .filter(IssueExemplar.vector_json.is_not(None))
            .order_by(IssueExemplar.id.asc())
            .all()
        )
        if not rows:
            return [], np.empty((0, 0), dtype=np.float32)
        matrix = np.asarray([json.loads(r.vector_json) for r in rows if r.vector_json], dtype=np.float32)
        return rows, matrix

    def embedding_counts(self) -> dict[str, int]:
        return {
            "products": self.db.query(ProductEmbedding).count(),
            "policies": self.db.query(PolicyEmbedding).count(),
            "issue_exemplars": self.db.query(IssueExemplar).filter(IssueExemplar.vector_json.is_not(None)).count(),
        }
