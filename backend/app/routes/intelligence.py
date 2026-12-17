"""Intelligence routes: Ask ReturnRadar search, assessment, policies, conflicts, compare, evaluation."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import EvaluationResult, PolicyClause, PolicyDocument, Purchase, SupportRecord
from app.repositories.embedding_repository import EmbeddingRepository
from app.routes.core import _effective_reference_date, _serialize_purchase
from app.schemas.api import (
    AssessRequest,
    CompareRequest,
    ConflictRequest,
    PolicyCreateRequest,
    PolicySearchRequest,
    SearchRequest,
)
from app.services.deadline_service import DeadlineService
from app.services.eligibility_engine import EligibilityRuleEngine
from app.services.evaluation_service import EvaluationService
from app.services.language_service import LanguageCode, resolve_response_language
from app.services.param2_client import Param2EmbeddingClient, Param2Error
from app.services.policy_comparison_service import PolicyComparisonService
from app.services.response_generator import ResponseGeneratorService
from app.services.retrieval_services import (
    ExceptionRetrievalService,
    IssueMatchingService,
    PolicyRetrievalService,
    ProductRetrievalService,
    SearchOrchestrator,
)
from app.utils.text_utils import redact_pii, sha256_text

router = APIRouter(prefix="/api", tags=["intelligence"])


def _serialize_clause_hit(
    hit: dict[str, Any],
    resp_gen: ResponseGeneratorService | None = None,
    lang: LanguageCode = "en",
) -> dict[str, Any]:
    clause: PolicyClause = hit["clause"]
    doc: PolicyDocument | None = clause.document
    out = {
        "clause_id": clause.id,
        "clause_code": clause.clause_code,
        "section_title": clause.section_title,
        "clause_type": clause.clause_type,
        "category": clause.category,
        "seller_name": clause.seller_name,
        "remedy_type": clause.remedy_type,
        "source_page": clause.source_page,
        "document_id": clause.document_id,
        "document_title": doc.title if doc else "",
        "policy_version": doc.policy_version if doc else "",
        "source_name": doc.source_name if doc else "",
        "language": clause.language,
        "content": clause.content,
        "duration_value": clause.duration_value,
        "duration_unit": clause.duration_unit,
        "counting_basis": clause.counting_basis,
        "is_mandatory_exception": clause.is_mandatory_exception,
        "similarity_score": hit.get("score"),
        "retrieval_channel": hit.get("channel"),
        "retrieval_method": hit.get("method"),
    }
    if resp_gen is not None:
        out["localized_summary"] = resp_gen.localize_clause_summary(out, lang)
    return out


@router.post("/search")
def ask_returnradar_search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    clean_query = redact_pii(payload.query)
    lang_info = resolve_response_language(clean_query, payload.language)
    resp_lang = lang_info.response_language
    resp_gen = ResponseGeneratorService()

    deadline_service = DeadlineService(settings.app_timezone)
    rule_engine = EligibilityRuleEngine(deadline_service=deadline_service)
    comp_service = PolicyComparisonService(db)

    if payload.mode == "keyword_baseline":
        prod_svc = ProductRetrievalService(db, settings)
        issue_svc = IssueMatchingService(db, settings)
        pol_svc = PolicyRetrievalService(db, settings)
        exc_svc = ExceptionRetrievalService(db, settings)

        issue_match = issue_svc.match_issue_keyword(clean_query)
        if payload.selected_purchase_id is not None:
            sel = db.query(Purchase).filter(Purchase.id == payload.selected_purchase_id).first()
            candidates = [{"purchase": sel, "score": 1.0, "match_method": "user_selected"}] if sel else []
            ambiguous = False
        else:
            candidates = prod_svc.search_purchases_keyword(clean_query, limit=5)
            ambiguous = prod_svc.is_ambiguous(candidates)
            sel = candidates[0]["purchase"] if candidates else None

        if sel is None:
            return {
                "status": "no_match",
                "mode": payload.mode,
                "error_code": None,
                "message": resp_gen.get_localized_system_message("no_match", resp_lang),
                "sanitized_query": clean_query,
                **lang_info.to_dict(),
                "ambiguous_products": False,
                "ambiguous_message": None,
                "candidate_purchases": [],
                "selected_purchase": None,
                "issue_match": issue_match,
                "channels": {"general": [], "conditions": [], "exceptions": [], "alternatives": []},
                "assessment": None,
            }

        gen_hits = pol_svc.retrieve_channel_keyword(clean_query, "general", sel.category, sel.seller_name, top_k=3)
        cond_hits = pol_svc.retrieve_channel_keyword(clean_query, "condition", sel.category, sel.seller_name, top_k=3)
        alt_hits = pol_svc.retrieve_channel_keyword(clean_query, "alternative", sel.category, sel.seller_name, top_k=3)
        exc_hits = exc_svc.retrieve_exceptions(
            clean_query,
            [h["clause"] for h in gen_hits],
            sel.category,
            sel.seller_name,
            sel.product_name,
            query_vector=None,
            top_k=4,
        )
        raw_res = {
            "status": "ok",
            "error_code": None,
            "message": None,
            "sanitized_query": clean_query,
            "selected_purchase": sel,
            "candidate_purchases": candidates,
            "ambiguous_products": ambiguous,
            "issue_match": issue_match,
            "channels": {
                "general": gen_hits,
                "conditions": cond_hits,
                "exceptions": exc_hits,
                "alternatives": alt_hits,
            },
        }
    else:
        orchestrator = SearchOrchestrator(db, settings=settings)
        raw_res = orchestrator.run_param2_search(
            raw_query=clean_query,
            selected_purchase_id=payload.selected_purchase_id,
            exception_aware=(payload.mode == "param2_exception_aware"),
        )

    if raw_res["status"] != "ok":
        msg_key = "live_api_unavailable" if raw_res["status"] == "live_api_unavailable" else "no_match"
        localized_msg = (
            resp_gen.get_localized_system_message(msg_key, resp_lang, detail=raw_res.get("message"))
            if raw_res["status"] in {"live_api_unavailable", "no_match"}
            else raw_res.get("message")
        )
        return {
            "status": raw_res["status"],
            "mode": payload.mode,
            "error_code": raw_res.get("error_code"),
            "message": localized_msg,
            "sanitized_query": raw_res["sanitized_query"],
            **lang_info.to_dict(),
            "ambiguous_products": False,
            "ambiguous_message": None,
            "candidate_purchases": [],
            "selected_purchase": None,
            "issue_match": raw_res.get("issue_match"),
            "channels": {"general": [], "conditions": [], "exceptions": [], "alternatives": []},
            "assessment": None,
        }

    sel_purchase: Purchase = raw_res["selected_purchase"]
    ref_date = _effective_reference_date(db, settings, is_demo_purchase=sel_purchase.is_demo)
    conflicts = comp_service.detect_conflicts(
        seller_name=sel_purchase.seller_name,
        category=sel_purchase.category,
        product_name=sel_purchase.product_name,
    )
    assessment = rule_engine.assess(
        purchase=sel_purchase,
        issue_category=raw_res["issue_match"]["issue_category"],
        confirmed_conditions=payload.confirmed_conditions,
        exception_clauses=[h["clause"] for h in raw_res["channels"]["exceptions"]],
        alternative_clauses=[h["clause"] for h in raw_res["channels"]["alternatives"]],
        conflicts=conflicts,
        reference_date=ref_date,
    )
    localized_assessment = resp_gen.build_localized_assessment(
        purchase=sel_purchase,
        issue_category=raw_res["issue_match"]["issue_category"],
        assessment=assessment,
        lang=resp_lang,
    )

    serialized_candidates = [
        {
            "score": c["score"],
            "match_method": c["match_method"],
            "purchase": _serialize_purchase(
                c["purchase"],
                deadline_service,
                _effective_reference_date(db, settings, is_demo_purchase=c["purchase"].is_demo),
            ),
        }
        for c in raw_res["candidate_purchases"]
    ]

    ambiguous_msg = (
        resp_gen.get_localized_system_message(
            "ambiguous_products" if raw_res["ambiguous_products"] else "candidate_matches",
            resp_lang,
        )
        if len(serialized_candidates) > 1
        else None
    )

    return {
        "status": "ok",
        "mode": payload.mode,
        "error_code": None,
        "message": None,
        "sanitized_query": raw_res["sanitized_query"],
        **lang_info.to_dict(),
        "ambiguous_products": raw_res["ambiguous_products"],
        "ambiguous_message": ambiguous_msg,
        "candidate_purchases": serialized_candidates,
        "selected_purchase": _serialize_purchase(sel_purchase, deadline_service, ref_date),
        "issue_match": raw_res["issue_match"],
        "channels": {
            "general": [_serialize_clause_hit(h, resp_gen, resp_lang) for h in raw_res["channels"]["general"]],
            "conditions": [_serialize_clause_hit(h, resp_gen, resp_lang) for h in raw_res["channels"]["conditions"]],
            "exceptions": [_serialize_clause_hit(h, resp_gen, resp_lang) for h in raw_res["channels"]["exceptions"]],
            "alternatives": [_serialize_clause_hit(h, resp_gen, resp_lang) for h in raw_res["channels"]["alternatives"]],
        },
        "assessment": localized_assessment,
    }


@router.post("/assess")
def assess_purchase_issue(
    payload: AssessRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    purchase = db.query(Purchase).filter(Purchase.id == payload.purchase_id).first()
    if purchase is None:
        raise HTTPException(status_code=404, detail="Purchase not found")

    lang_info = resolve_response_language(payload.query or "", payload.language)
    resp_lang = lang_info.response_language
    resp_gen = ResponseGeneratorService()

    deadline_service = DeadlineService(settings.app_timezone)
    rule_engine = EligibilityRuleEngine(deadline_service=deadline_service)
    exc_service = ExceptionRetrievalService(db, settings)
    comp_service = PolicyComparisonService(db)

    ref_date = _effective_reference_date(db, settings, is_demo_purchase=purchase.is_demo)

    general_clauses = (
        db.query(PolicyClause)
        .filter(
            PolicyClause.seller_name.in_([purchase.seller_name, "All Sellers"]),
            PolicyClause.category.in_([purchase.category, "All", "General"]),
            PolicyClause.clause_type.in_(["general_return", "replacement", "refund"]),
        )
        .all()
    )
    alternative_clauses = (
        db.query(PolicyClause)
        .filter(
            PolicyClause.seller_name.in_([purchase.seller_name, "All Sellers"]),
            PolicyClause.category.in_([purchase.category, "All", "General"]),
            PolicyClause.clause_type.in_(["warranty", "alternative_support"]),
        )
        .all()
    )
    exc_hits = exc_service.retrieve_exceptions(
        query=payload.query or payload.issue_category,
        general_clauses=general_clauses,
        category=purchase.category,
        seller_name=purchase.seller_name,
        product_name=purchase.product_name,
        query_vector=None,
        top_k=5,
    )
    conflicts = comp_service.detect_conflicts(
        seller_name=purchase.seller_name,
        category=purchase.category,
        product_name=purchase.product_name,
    )
    assessment = rule_engine.assess(
        purchase=purchase,
        issue_category=payload.issue_category,
        confirmed_conditions=payload.confirmed_conditions,
        exception_clauses=[h["clause"] for h in exc_hits],
        alternative_clauses=alternative_clauses,
        conflicts=conflicts,
        reference_date=ref_date,
    )

    localized_assessment = resp_gen.build_localized_assessment(
        purchase=purchase,
        issue_category=payload.issue_category,
        assessment=assessment,
        lang=resp_lang,
    )

    # Save support record deterministically
    db.add(
        SupportRecord(
            purchase_id=purchase.id,
            issue_category=payload.issue_category,
            user_query=redact_pii(payload.query or payload.issue_category),
            language=resp_lang,
            matched_product_id=purchase.product_id,
            assessment_status=assessment.overall_status,
            confirmed_conditions_json=json.dumps(payload.confirmed_conditions),
            resolution_notes=f"Route: {assessment.recommended_route}",
            is_demo=False,
        )
    )
    db.commit()

    return {
        "purchase": _serialize_purchase(purchase, deadline_service, ref_date),
        "issue_category": payload.issue_category,
        "confirmed_conditions": payload.confirmed_conditions,
        **lang_info.to_dict(),
        "exceptions": [_serialize_clause_hit(h, resp_gen, resp_lang) for h in exc_hits],
        "assessment": localized_assessment,
    }


@router.get("/policies")
def list_policies(
    clause_type: str | None = None,
    seller_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    docs = db.query(PolicyDocument).order_by(PolicyDocument.id.asc()).all()
    query = db.query(PolicyClause)
    if clause_type:
        query = query.filter(PolicyClause.clause_type == clause_type)
    if seller_name:
        query = query.filter(PolicyClause.seller_name == seller_name)
    if category:
        query = query.filter(PolicyClause.category == category)
    if language:
        query = query.filter(PolicyClause.language == language)

    clauses = query.order_by(PolicyClause.id.asc()).all()
    if search:
        q = search.lower()
        clauses = [
            c for c in clauses
            if q in c.section_title.lower() or q in c.content.lower() or q in c.clause_code.lower()
        ]

    return {
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "seller_name": d.seller_name,
                "document_type": d.document_type,
                "policy_version": d.policy_version,
                "language": d.language,
                "effective_date": d.effective_date.isoformat() if d.effective_date else None,
                "source_name": d.source_name,
                "clause_count": len(d.clauses),
            }
            for d in docs
        ],
        "total_clauses": len(clauses),
        "clauses": [
            {
                "id": c.id,
                "document_id": c.document_id,
                "document_title": c.document.title if c.document else "",
                "policy_version": c.document.policy_version if c.document else "",
                "source_name": c.document.source_name if c.document else "",
                "language": c.language,
                "clause_code": c.clause_code,
                "section_title": c.section_title,
                "clause_type": c.clause_type,
                "category": c.category,
                "product_scope": c.product_scope,
                "seller_name": c.seller_name,
                "remedy_type": c.remedy_type,
                "content": c.content,
                "source_page": c.source_page,
                "duration_value": c.duration_value,
                "duration_unit": c.duration_unit,
                "counting_basis": c.counting_basis,
                "is_mandatory_exception": c.is_mandatory_exception,
            }
            for c in clauses
        ],
    }


@router.post("/policies/search")
def cross_lingual_policy_search(
    payload: PolicySearchRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Direct cross-lingual semantic policy search using Param 2 Embedding."""
    from app.repositories.embedding_repository import clause_channel, cosine_similarity_scores

    clean_query = redact_pii(payload.query)
    lang_info = resolve_response_language(clean_query, "auto")
    client = Param2EmbeddingClient(settings=settings)
    try:
        query_vec = client.embed_query(clean_query)
    except Param2Error as exc:
        return {
            "status": "live_api_unavailable",
            "message": exc.message,
            **lang_info.to_dict(),
            "results": [],
        }

    repo = EmbeddingRepository(db)
    clause_query = db.query(PolicyClause)
    if payload.target_language:
        clause_query = clause_query.filter(PolicyClause.language == payload.target_language)
    allowed_clauses = clause_query.all()
    allowed_map = {c.id: c for c in allowed_clauses}

    emb_rows, matrix = repo.load_policy_vectors(clause_ids=list(allowed_map.keys()))
    if not emb_rows:
        return {"status": "ok", **lang_info.to_dict(), "results": []}

    scores = cosine_similarity_scores(query_vec, matrix)
    ranked = sorted(
        [(allowed_map[emb_rows[i].clause_id], float(scores[i])) for i in range(len(emb_rows))],
        key=lambda x: x[1],
        reverse=True,
    )[: payload.top_k]

    resp_gen = ResponseGeneratorService()
    results = [
        _serialize_clause_hit(
            {"clause": cl, "score": round(sc, 4), "channel": clause_channel(cl), "method": "param2_cross_lingual"},
            resp_gen=resp_gen,
            lang=lang_info.response_language,
        )
        for cl, sc in ranked
    ]
    return {
        "status": "ok",
        **lang_info.to_dict(),
        "results": results,
    }


@router.get("/policies/{document_id}")
def get_policy_document(document_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    doc = db.query(PolicyDocument).filter(PolicyDocument.id == document_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Policy document not found")
    return {
        "id": doc.id,
        "title": doc.title,
        "seller_name": doc.seller_name,
        "document_type": doc.document_type,
        "policy_version": doc.policy_version,
        "effective_date": doc.effective_date.isoformat() if doc.effective_date else None,
        "source_name": doc.source_name,
        "clauses": [
            {
                "id": c.id,
                "clause_code": c.clause_code,
                "section_title": c.section_title,
                "clause_type": c.clause_type,
                "category": c.category,
                "remedy_type": c.remedy_type,
                "content": c.content,
                "source_page": c.source_page,
                "is_mandatory_exception": c.is_mandatory_exception,
            }
            for c in doc.clauses
        ],
    }


@router.post("/policies", status_code=201)
def create_policy_clause(payload: PolicyCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    existing_code = db.query(PolicyClause).filter(PolicyClause.clause_code == payload.clause_code).first()
    if existing_code:
        raise HTTPException(status_code=409, detail=f"Clause code {payload.clause_code} already exists")

    doc = (
        db.query(PolicyDocument)
        .filter(PolicyDocument.title == payload.title, PolicyDocument.seller_name == payload.seller_name)
        .first()
    )
    if doc is None:
        doc = PolicyDocument(
            title=payload.title,
            seller_name=payload.seller_name,
            document_type=payload.document_type,
            policy_version=payload.policy_version,
            effective_date=payload.effective_date,
            source_name=payload.source_name,
            is_demo=False,
        )
        db.add(doc)
        db.flush()

    clause = PolicyClause(
        document_id=doc.id,
        clause_code=payload.clause_code,
        section_title=payload.section_title,
        clause_type=payload.clause_type,
        category=payload.category,
        product_scope=payload.product_scope,
        seller_name=payload.seller_name,
        remedy_type=payload.remedy_type,
        content=payload.content,
        source_page=payload.source_page,
        duration_value=payload.duration_value,
        duration_unit=payload.duration_unit,
        counting_basis=payload.counting_basis,
        is_mandatory_exception=payload.is_mandatory_exception,
        content_hash=sha256_text(payload.content),
        is_demo=False,
    )
    db.add(clause)
    db.commit()
    db.refresh(clause)
    return {
        "id": clause.id,
        "document_id": doc.id,
        "clause_code": clause.clause_code,
        "section_title": clause.section_title,
        "seller_name": clause.seller_name,
    }


@router.post("/policies/compare")
def compare_seller_policies(payload: CompareRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    service = PolicyComparisonService(db)
    return service.compare_sellers_for_product(payload.product_query)


@router.post("/policies/conflicts")
def detect_policy_conflicts(payload: ConflictRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    service = PolicyComparisonService(db)
    conflicts = service.detect_conflicts(
        seller_name=payload.seller_name,
        category=payload.category,
        product_name=payload.product_name,
    )
    return {"total_conflicts": len(conflicts), "conflicts": conflicts}


@router.post("/embeddings/sync")
def sync_embeddings(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    client = Param2EmbeddingClient(settings=settings)
    health = client.health_check()
    if health["status"] != "ready":
        return {"status": "unavailable", "health": health}
    try:
        repo = EmbeddingRepository(db)
        prod_stats = repo.sync_product_embeddings(client, settings.param_model_id)
        pol_stats = repo.sync_policy_embeddings(client, settings.param_model_id)
        ex_stats = repo.sync_issue_exemplars(client, settings.param_model_id)
        return {
            "status": "synced",
            "products": prod_stats,
            "policies": pol_stats,
            "issue_exemplars": ex_stats,
            "usage": client.usage.to_public_dict(),
        }
    except Param2Error as exc:
        raise HTTPException(status_code=502, detail={"code": exc.code, "message": exc.message}) from exc


@router.get("/evaluation/results")
def get_evaluation_results(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.query(EvaluationResult).order_by(EvaluationResult.id.desc()).limit(24).all()
    latest_by_mode: dict[str, dict[str, Any]] = {}
    cross_lingual_by_mode: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = {
            "run_id": r.run_id,
            "run_timestamp": r.run_timestamp.isoformat(),
            "mode": r.mode,
            "dataset_split": r.dataset_split,
            "total_queries": r.total_queries,
            "status": r.status,
            "metrics": json.loads(r.metrics_json),
            "per_language": json.loads(r.per_language_json),
        }
        if r.mode.startswith("cross_lingual_"):
            if r.mode not in cross_lingual_by_mode:
                cross_lingual_by_mode[r.mode] = item
        elif r.mode not in latest_by_mode:
            latest_by_mode[r.mode] = item
    return {
        "has_results": len(latest_by_mode) > 0 or len(cross_lingual_by_mode) > 0,
        "benchmarks": list(latest_by_mode.values()),
        "cross_lingual": list(cross_lingual_by_mode.values()),
    }


@router.post("/evaluation/run")
def run_evaluation_now(
    split: str = Query(default="test", pattern="^(dev|test|all)$"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    service = EvaluationService(db, settings=settings)
    return service.run_all_benchmarks(split=split)
