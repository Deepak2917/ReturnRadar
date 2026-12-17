"""Semantic and deterministic retrieval services for ReturnRadar.

Implements:
- ProductRetrievalService
- IssueMatchingService
- PolicyRetrievalService
- ExceptionRetrievalService

Strict compliance:
- Semantic modes require BharatGen Param 2 embeddings.
- Never fabricates vectors or falls back to another AI model.
- Separates general, condition, exception, and alternative channels.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import IssueExemplar, PolicyClause, Product, Purchase
from app.repositories.embedding_repository import (
    EmbeddingRepository,
    build_clause_embedding_text,
    build_product_embedding_text,
    cosine_similarity_scores,
)
from app.services.param2_client import Param2EmbeddingClient, Param2Error, Param2UnavailableError
from app.utils.text_utils import redact_pii, tokenize_keywords


@dataclass
class RetrievalCandidate:
    item_id: int
    score: float
    channel: str
    reason: str


class ProductRetrievalService:
    """Retrieves matching user purchases using Param 2 or deterministic keyword baseline."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.repo = EmbeddingRepository(db)

    def _keyword_score(self, query_tokens: set[str], text: str) -> float:
        doc_tokens = tokenize_keywords(text)
        if not query_tokens or not doc_tokens:
            return 0.0
        overlap = query_tokens & doc_tokens
        if not overlap:
            return 0.0
        return round(len(overlap) / max(1.0, (len(query_tokens) ** 0.5) * (len(doc_tokens) ** 0.25)), 4)

    def search_purchases_keyword(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        q_tokens = tokenize_keywords(query)
        purchases = self.db.query(Purchase).order_by(Purchase.id.asc()).all()
        scored: list[tuple[Purchase, float]] = []
        for p in purchases:
            text = f"{p.product_name} {p.brand} {p.category} {p.model_number or ''} {p.seller_name}"
            score = self._keyword_score(q_tokens, text)
            if score >= 0.28:
                scored.append((p, score))
        scored.sort(key=lambda item: item[1], reverse=True)
        return [
            {
                "purchase": p,
                "score": score,
                "match_method": "keyword_baseline",
            }
            for p, score in scored[:limit]
        ]

    def search_purchases_param2(
        self,
        query_vector: np.ndarray,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        purchases = self.db.query(Purchase).order_by(Purchase.id.asc()).all()
        product_ids = [p.product_id for p in purchases if p.product_id is not None]
        emb_rows, matrix = self.repo.load_product_vectors(product_ids=product_ids)
        if not emb_rows:
            return []

        scores = cosine_similarity_scores(query_vector, matrix)
        score_by_product: dict[int, float] = {}
        for idx, row in enumerate(emb_rows):
            score_by_product[row.product_id] = float(scores[idx])

        results: list[dict[str, Any]] = []
        for p in purchases:
            if p.product_id and p.product_id in score_by_product:
                sim = round(score_by_product[p.product_id], 4)
                if sim >= self.settings.product_match_threshold:
                    results.append(
                        {
                            "purchase": p,
                            "score": sim,
                            "match_method": "param2_embedding",
                        }
                    )
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]

    def is_ambiguous(self, candidates: list[dict[str, Any]]) -> bool:
        if len(candidates) < 2:
            return False
        top = candidates[0]["score"]
        second = candidates[1]["score"]
        return (top - second) <= self.settings.product_ambiguity_margin


class IssueMatchingService:
    """Identifies consumer issue categories across regional Indian languages."""

    KEYWORD_HINTS: dict[str, set[str]] = {
        "functional_defect": {
            "not", "working", "broken", "sound", "charging", "charge", "defect", "dead", "drain",
            "flicker", "stopped", "noise", "heating", "రావడం", "లేదు", "సౌండ్", "ఛార్జ్", "ఆగిపోయింది",
            "आवाज़", "आवाज", "काम", "चार्ज", "बंद", "खराब", "left", "side", "earbud", "earbuds",
        },
        "preference_dissatisfaction": {
            "like", "dislike", "quality", "uncomfortable", "preference", "mind", "color", "colour",
            "నచ్చలేదు", "బాగోలేదు", "పసంద్", "पसंद", "अच्छा", "नहीं", "quality",
        },
        "size_mismatch": {
            "size", "fit", "tight", "loose", "small", "large", "exchange", "సైజు", "సరిపోవడం",
            "చిన్న", "పెద్ద", "साइज", "फिट", "छोटा", "बड़ा",
        },
        "wrong_item": {
            "wrong", "different", "colour", "color", "incorrect", "another", "ordered", "తప్పు",
            "వేరే", "బదులు", "गलत", "दूसरा", "अलग",
        },
        "missing_accessories": {
            "missing", "cable", "charger", "screw", "manual", "box", "accessory", "accessories",
            "రాలేదు", "తక్కువ", "कम", "गायब", "नहीं",
        },
        "accidental_damage": {
            "dropped", "fell", "water", "liquid", "spill", "cracked", "screen", "accidental",
            "పడిపోయింది", "నీరు", "పగిలింది", "गिर", "पानी", "टूट",
        },
    }

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.repo = EmbeddingRepository(db)

    def match_issue_keyword(self, query: str) -> dict[str, Any]:
        q_tokens = tokenize_keywords(query)
        q_lower = query.lower()
        scores: dict[str, int] = {}
        for category, hints in self.KEYWORD_HINTS.items():
            hits = sum(1 for h in hints if h in q_tokens or h in q_lower)
            if hits > 0:
                scores[category] = hits

        if not scores:
            return {"issue_category": "unknown", "score": 0.0, "matched_example": None, "method": "keyword_baseline"}

        # Disambiguate preference vs functional defect deterministically for keyword baseline
        if "not working" in q_lower or "no sound" in q_lower or "రావడం లేదు" in q_lower or "आवाज़ नहीं" in q_lower:
            best_cat = "functional_defect"
        elif "do not like" in q_lower or "don't like" in q_lower or "నచ్చలేదు" in q_lower or "पसंद नहीं" in q_lower:
            best_cat = "preference_dissatisfaction"
        else:
            best_cat = max(scores, key=lambda k: scores[k])

        return {
            "issue_category": best_cat,
            "score": round(min(1.0, scores[best_cat] / 4.0), 4),
            "matched_example": None,
            "method": "keyword_baseline",
        }

    def match_issue_param2(self, query_vector: np.ndarray) -> dict[str, Any]:
        exemplars, matrix = self.repo.load_issue_exemplar_vectors()
        if not exemplars:
            return {"issue_category": "unknown", "score": 0.0, "matched_example": None, "method": "param2_unindexed"}

        scores = cosine_similarity_scores(query_vector, matrix)
        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])
        best_ex: IssueExemplar = exemplars[best_idx]
        if best_score < self.settings.issue_match_threshold:
            return {
                "issue_category": "unrelated_or_unknown",
                "score": round(best_score, 4),
                "matched_example": None,
                "method": "param2_embedding",
            }
        return {
            "issue_category": best_ex.issue_category,
            "score": round(best_score, 4),
            "matched_example": best_ex.example_text,
            "remedy_hint": best_ex.remedy_hint,
            "method": "param2_embedding",
        }


class PolicyRetrievalService:
    """Retrieves general, condition, and alternative clauses with metadata filtering."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.repo = EmbeddingRepository(db)

    def _filter_clauses(
        self,
        category: str | None = None,
        seller_name: str | None = None,
        channels: set[str] | None = None,
    ) -> list[PolicyClause]:
        query = self.db.query(PolicyClause)
        clauses = query.order_by(PolicyClause.id.asc()).all()
        filtered: list[PolicyClause] = []
        for c in clauses:
            if seller_name and c.seller_name.lower() not in {seller_name.lower(), "all sellers", "manufacturer standard"}:
                continue
            if category and c.category.lower() not in {category.lower(), "all", "general"}:
                continue
            if channels is not None:
                from app.repositories.embedding_repository import clause_channel

                if clause_channel(c) not in channels:
                    continue
            filtered.append(c)
        return filtered

    def retrieve_channel_keyword(
        self,
        query: str,
        channel: str,
        category: str | None = None,
        seller_name: str | None = None,
        top_k: int = 3,
    ) -> list[dict[str, Any]]:
        q_tokens = tokenize_keywords(query)
        candidates = self._filter_clauses(category=category, seller_name=seller_name, channels={channel})
        scored: list[tuple[PolicyClause, float]] = []
        for c in candidates:
            text = build_clause_embedding_text(c)
            c_tokens = tokenize_keywords(text)
            overlap = len(q_tokens & c_tokens)
            score = round(overlap / max(1.0, len(q_tokens) ** 0.5), 4) if overlap else 0.0
            if score > 0.0:
                scored.append((c, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [
            {"clause": c, "score": s, "channel": channel, "method": "keyword_baseline"}
            for c, s in scored[:top_k]
        ]

    def retrieve_channel_param2(
        self,
        query_vector: np.ndarray,
        channel: str,
        category: str | None = None,
        seller_name: str | None = None,
        top_k: int = 3,
    ) -> list[dict[str, Any]]:
        candidates = self._filter_clauses(category=category, seller_name=seller_name, channels={channel})
        if not candidates:
            return []
        clause_map = {c.id: c for c in candidates}
        emb_rows, matrix = self.repo.load_policy_vectors(channel=channel, clause_ids=list(clause_map.keys()))
        if not emb_rows:
            return []

        scores = cosine_similarity_scores(query_vector, matrix)
        scored: list[tuple[PolicyClause, float]] = []
        for idx, row in enumerate(emb_rows):
            sim = float(scores[idx])
            if sim >= self.settings.policy_match_threshold:
                scored.append((clause_map[row.clause_id], round(sim, 4)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [
            {"clause": c, "score": s, "channel": channel, "method": "param2_embedding"}
            for c, s in scored[:top_k]
        ]


class ExceptionRetrievalService:
    """Dedicated exception-aware retrieval channel.

    Combines Param 2 semantic exception matching with explicit structural
    links (parent_clause_code / related_clause_codes) and category/product
    scope filters so critical exclusions are never dropped by top-k cutoffs.
    """

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.policy_service = PolicyRetrievalService(db, settings=self.settings)

    def retrieve_exceptions(
        self,
        query: str,
        general_clauses: list[PolicyClause],
        category: str | None = None,
        seller_name: str | None = None,
        product_name: str | None = None,
        query_vector: np.ndarray | None = None,
        top_k: int = 4,
    ) -> list[dict[str, Any]]:
        collected: dict[int, dict[str, Any]] = {}

        # 1. Explicit structural linkage from retrieved general clauses
        linked_codes: set[str] = set()
        general_codes = {c.clause_code for c in general_clauses}
        for c in general_clauses:
            if c.related_clause_codes:
                for code in c.related_clause_codes.split(","):
                    if code.strip():
                        linked_codes.add(code.strip())

        all_exceptions = (
            self.db.query(PolicyClause)
            .filter((PolicyClause.clause_type == "exception") | (PolicyClause.is_mandatory_exception.is_(True)))
            .all()
        )

        for ex in all_exceptions:
            seller_ok = (not seller_name) or (ex.seller_name.lower() in {seller_name.lower(), "all sellers", "manufacturer standard"})
            cat_ok = (not category) or (ex.category.lower() in {category.lower(), "all", "general"})
            if not (seller_ok and cat_ok):
                continue

            if ex.clause_code in linked_codes or (ex.parent_clause_code and ex.parent_clause_code in general_codes):
                collected[ex.id] = {
                    "clause": ex,
                    "score": 1.0,
                    "channel": "exception",
                    "method": "explicit_policy_link",
                }
            elif product_name and ex.product_scope:
                scope_words = [w.strip().lower() for w in ex.product_scope.split(",") if w.strip()]
                pname_lower = product_name.lower()
                if any(w in pname_lower for w in scope_words):
                    collected[ex.id] = {
                        "clause": ex,
                        "score": 0.95,
                        "channel": "exception",
                        "method": "product_scope_mandatory_rule",
                    }

        # 2. Semantic exception retrieval via Param 2 (when query_vector is provided)
        if query_vector is not None:
            sem_hits = self.policy_service.retrieve_channel_param2(
                query_vector=query_vector,
                channel="exception",
                category=category,
                seller_name=seller_name,
                top_k=top_k,
            )
            for hit in sem_hits:
                cid = hit["clause"].id
                if cid not in collected:
                    collected[cid] = hit
        else:
            kw_hits = self.policy_service.retrieve_channel_keyword(
                query=query,
                channel="exception",
                category=category,
                seller_name=seller_name,
                top_k=top_k,
            )
            for hit in kw_hits:
                cid = hit["clause"].id
                if cid not in collected:
                    collected[cid] = hit

        ordered = sorted(collected.values(), key=lambda x: x["score"], reverse=True)
        return ordered[:top_k]


class SearchOrchestrator:
    """Coordinates query sanitization, Param 2 embedding, multi-channel retrieval, and rules."""

    def __init__(
        self,
        db: Session,
        client: Param2EmbeddingClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.client = client or Param2EmbeddingClient(settings=self.settings)
        self.product_service = ProductRetrievalService(db, self.settings)
        self.issue_service = IssueMatchingService(db, self.settings)
        self.policy_service = PolicyRetrievalService(db, self.settings)
        self.exception_service = ExceptionRetrievalService(db, self.settings)

    def run_param2_search(
        self,
        raw_query: str,
        selected_purchase_id: int | None = None,
        exception_aware: bool = True,
        precomputed_query_vec: np.ndarray | None = None,
    ) -> dict[str, Any]:
        clean_query = redact_pii(raw_query)
        try:
            query_vec = precomputed_query_vec if precomputed_query_vec is not None else self.client.embed_query(clean_query)
        except Param2UnavailableError as exc:
            return {
                "status": "live_api_unavailable",
                "error_code": exc.code,
                "message": exc.message,
                "sanitized_query": clean_query,
                "selected_purchase": None,
                "candidate_purchases": [],
                "ambiguous_products": False,
                "issue_match": None,
                "channels": {"general": [], "conditions": [], "exceptions": [], "alternatives": []},
            }
        except Param2Error as exc:
            return {
                "status": "param2_error",
                "error_code": exc.code,
                "message": exc.message,
                "sanitized_query": clean_query,
                "selected_purchase": None,
                "candidate_purchases": [],
                "ambiguous_products": False,
                "issue_match": None,
                "channels": {"general": [], "conditions": [], "exceptions": [], "alternatives": []},
            }

        issue_match = self.issue_service.match_issue_param2(query_vec)

        if selected_purchase_id is not None:
            selected = self.db.query(Purchase).filter(Purchase.id == selected_purchase_id).first()
            candidates = [{"purchase": selected, "score": 1.0, "match_method": "user_selected"}] if selected else []
            ambiguous = False
        else:
            candidates = self.product_service.search_purchases_param2(query_vec, limit=5)
            ambiguous = self.product_service.is_ambiguous(candidates)
            selected = candidates[0]["purchase"] if candidates else None

        is_unrelated = issue_match.get("issue_category") == "unrelated_or_unknown"
        top_prod_score = candidates[0]["score"] if candidates else 0.0
        if selected is None or (is_unrelated and top_prod_score < 0.62):
            return {
                "status": "no_match",
                "error_code": None,
                "message": "No recorded purchase or policy clause matched your query with sufficient relevance.",
                "sanitized_query": clean_query,
                "selected_purchase": None,
                "candidate_purchases": [],
                "ambiguous_products": False,
                "issue_match": issue_match,
                "channels": {"general": [], "conditions": [], "exceptions": [], "alternatives": []},
            }

        cat = selected.category if selected else None
        seller = selected.seller_name if selected else None
        pname = selected.product_name if selected else None

        general_hits = self.policy_service.retrieve_channel_param2(
            query_vector=query_vec,
            channel="general",
            category=cat,
            seller_name=seller,
            top_k=3,
        )
        condition_hits = self.policy_service.retrieve_channel_param2(
            query_vector=query_vec,
            channel="condition",
            category=cat,
            seller_name=seller,
            top_k=3,
        )
        alternative_hits = self.policy_service.retrieve_channel_param2(
            query_vector=query_vec,
            channel="alternative",
            category=cat,
            seller_name=seller,
            top_k=3,
        )

        if exception_aware:
            exception_hits = self.exception_service.retrieve_exceptions(
                query=clean_query,
                general_clauses=[h["clause"] for h in general_hits],
                category=cat,
                seller_name=seller,
                product_name=pname,
                query_vector=query_vec,
                top_k=4,
            )
        else:
            exception_hits = self.policy_service.retrieve_channel_param2(
                query_vector=query_vec,
                channel="exception",
                category=cat,
                seller_name=seller,
                top_k=2,
            )

        return {
            "status": "ok",
            "error_code": None,
            "message": None,
            "sanitized_query": clean_query,
            "selected_purchase": selected,
            "candidate_purchases": candidates,
            "ambiguous_products": ambiguous,
            "issue_match": issue_match,
            "channels": {
                "general": general_hits,
                "conditions": condition_hits,
                "exceptions": exception_hits,
                "alternatives": alternative_hits,
            },
        }
