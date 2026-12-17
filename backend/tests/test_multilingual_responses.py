"""Automated tests for multilingual language detection and localized response generation."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, get_db
from app.main import create_app
from app.models import PolicyClause, Purchase
from app.services.language_service import detect_query_language, resolve_response_language
from app.services.seed_service import seed_demo_data


@pytest.fixture()
def api_client(tmp_path: Path):
    db_file = tmp_path / "ml_test.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with TestingSession() as s:
        seed_demo_data(s)

    app = create_app()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as tc:
        yield tc, TestingSession
    engine.dispose()


def test_language_detection_pure_and_mixed():
    assert detect_query_language("My earbuds stopped working. Can I get a replacement?")[0] == "en"
    assert detect_query_language("मेरे ईयरबड्स की बाईं तरफ से आवाज़ नहीं आ रही है। क्या मैं इन्हें बदल सकता हूँ?")[0] == "hi"
    assert detect_query_language("నా ఇయర్‌బడ్స్‌లో ఒక వైపు పనిచేయడం లేదు. రీప్లేస్‌మెంట్ వస్తుందా?")[0] == "te"

    # Mixed Hindi-English (Devanagari + English & Romanized Hinglish)
    lang_hi_mix, mixed1, _ = detect_query_language("मेरे EchoBuds S में left side sound नहीं आ रहा है")
    assert lang_hi_mix == "hi" and mixed1 is True

    lang_hinglish, mixed2, _ = detect_query_language("Mera EchoBuds S left side kaam nahi kar raha replacement milega kya")
    assert lang_hinglish == "hi" and mixed2 is True

    # Mixed Telugu-English
    lang_tenglish, mixed3, _ = detect_query_language("EchoBuds S left side work avvatam ledu replacement ostunda")
    assert lang_tenglish == "te" and mixed3 is True

    # Manual dropdown override overrides auto-detection; 'auto' uses detected language
    auto_res = resolve_response_language("मेरे ईयरबड्स खराब हैं", "auto")
    assert auto_res.detected_language == "hi"
    assert auto_res.response_language == "hi"
    assert auto_res.language_source == "auto_detected"

    manual_res = resolve_response_language("मेरे ईयरबड्स खराब हैं", "en")
    assert manual_res.detected_language == "hi"
    assert manual_res.response_language == "en"
    assert manual_res.language_source == "manual_override"


def test_all_seven_multilingual_response_cases(api_client):
    tc, SessionCls = api_client

    # Default preference must be auto-detect
    pref = tc.get("/api/preferences").json()
    assert pref["preferred_language"] == "auto"

    with SessionCls() as db:
        echobuds = db.query(Purchase).filter(Purchase.invoice_reference == "INV-BC-2026-8841").first()
        assert echobuds is not None
        eb_id = echobuds.id

    # 1. English query -> English response + follow-up + conflict explanation
    en_search = tc.post(
        "/api/search",
        json={
            "query": "My EchoBuds S stopped working. Can I get a replacement?",
            "selected_purchase_id": eb_id,
            "mode": "keyword_baseline",
            "language": "auto",
        },
    ).json()
    assert en_search["response_language"] == "en"
    assert "EchoBuds S" in en_search["assessment"]["answer_summary"]
    assert "2026-12-18" in en_search["assessment"]["answer_summary"]
    assert len(en_search["assessment"]["missing_conditions"]) >= 1
    assert "damage" in en_search["assessment"]["missing_conditions"][0]["question"].lower()

    # 2 & 5. Hindi query -> Hindi response + Hindi follow-ups + lifecycle preservation on /api/assess
    hi_query = "मेरे ईयरबड्स की बाईं तरफ से आवाज़ नहीं आ रही है। क्या मैं इन्हें बदल सकता हूँ?"
    hi_search = tc.post(
        "/api/search",
        json={
            "query": hi_query,
            "selected_purchase_id": eb_id,
            "mode": "keyword_baseline",
            "language": "auto",
        },
    ).json()
    assert hi_search["detected_language"] == "hi"
    assert hi_search["response_language"] == "hi"
    assert hi_search["language_source"] == "auto_detected"
    assert "EchoBuds S" in hi_search["assessment"]["answer_summary"]
    assert "2026-12-18" in hi_search["assessment"]["answer_summary"]
    assert any("\u0900" <= ch <= "\u097f" for ch in hi_search["assessment"]["answer_summary"])
    assert any("\u0900" <= ch <= "\u097f" for ch in hi_search["assessment"]["recommendation_text"])
    assert len(hi_search["assessment"]["missing_conditions"]) >= 1
    assert any("\u0900" <= ch <= "\u097f" for ch in hi_search["assessment"]["missing_conditions"][0]["question"])

    # 7 (Hindi). Policy conflict explanation is in Hindi without mutating underlying English policy clauses
    assert len(hi_search["assessment"]["conflicts_detected"]) >= 1
    hi_conflict = hi_search["assessment"]["conflicts_detected"][0]
    assert any("\u0900" <= ch <= "\u097f" for ch in hi_conflict["localized_explanation"])
    assert "10-day replacement" in hi_conflict["source_a"]["content"] or "7 calendar days" in hi_conflict["source_a"]["content"]

    # Preserves Hindi across follow-up /api/assess
    hi_assess = tc.post(
        "/api/assess",
        json={
            "purchase_id": eb_id,
            "issue_category": "functional_defect",
            "confirmed_conditions": {"accidental_damage": False, "physical_damage": False, "has_invoice_and_box": True},
            "query": hi_query,
            "language": "auto",
        },
    ).json()
    assert hi_assess["response_language"] == "hi"
    assert any("\u0900" <= ch <= "\u097f" for ch in hi_assess["assessment"]["answer_summary"])
    assert hi_assess["assessment"]["overall_status"] == "conflicting_information"
    assert hi_assess["assessment"]["recommended_route"] == "replacement"
    assert len(hi_assess["assessment"]["missing_conditions"]) == 0

    # 3 & 6. Telugu query -> Telugu response + Telugu follow-ups + lifecycle preservation on /api/assess
    te_query = "నా ఇయర్‌బడ్స్‌లో ఒక వైపు పనిచేయడం లేదు. రీప్లేస్‌మెంట్ వస్తుందా?"
    te_search = tc.post(
        "/api/search",
        json={
            "query": te_query,
            "selected_purchase_id": eb_id,
            "mode": "keyword_baseline",
            "language": "auto",
        },
    ).json()
    assert te_search["detected_language"] == "te"
    assert te_search["response_language"] == "te"
    assert "EchoBuds S" in te_search["assessment"]["answer_summary"]
    assert "2026-12-18" in te_search["assessment"]["answer_summary"]
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in te_search["assessment"]["answer_summary"])
    assert len(te_search["assessment"]["missing_conditions"]) >= 1
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in te_search["assessment"]["missing_conditions"][0]["question"])
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in te_search["assessment"]["conflicts_detected"][0]["localized_explanation"])

    # Telugu follow-up confirmation triggering exclusion stays in Telugu
    te_assess_exc = tc.post(
        "/api/assess",
        json={
            "purchase_id": eb_id,
            "issue_category": "preference_dissatisfaction",
            "confirmed_conditions": {"is_opened": True, "has_invoice_and_box": True},
            "query": "నేను ఇయర్‌బడ్స్ ఓపెన్ చేశాను కానీ సౌండ్ నచ్చలేదు",
            "language": "auto",
        },
    ).json()
    assert te_assess_exc["response_language"] == "te"
    assert te_assess_exc["assessment"]["overall_status"] == "excluded_by_confirmed_condition"
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in te_assess_exc["assessment"]["answer_summary"])
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in te_assess_exc["assessment"]["triggered_exclusions"][0]["localized_explanation"])

    # 4. Mixed Hindi-English query -> Hindi response
    mixed_res = tc.post(
        "/api/search",
        json={
            "query": "Mera EchoBuds S left side kaam nahi kar raha hai replacement milega kya?",
            "selected_purchase_id": eb_id,
            "mode": "keyword_baseline",
            "language": "auto",
        },
    ).json()
    assert mixed_res["detected_language"] == "hi"
    assert mixed_res["is_mixed"] is True
    assert mixed_res["response_language"] == "hi"
    assert any("\u0900" <= ch <= "\u097f" for ch in mixed_res["assessment"]["answer_summary"])

    # Explicit manual dropdown override overrides auto-detection
    override_res = tc.post(
        "/api/search",
        json={
            "query": hi_query,
            "selected_purchase_id": eb_id,
            "mode": "keyword_baseline",
            "language": "te",
        },
    ).json()
    assert override_res["detected_language"] == "hi"
    assert override_res["response_language"] == "te"
    assert override_res["language_source"] == "manual_override"
    assert any("\u0c00" <= ch <= "\u0c7f" for ch in override_res["assessment"]["answer_summary"])

    # Regional Hindi & Telugu policy clauses carry explicit language & source metadata
    hi_pols = tc.get("/api/policies?language=hi").json()
    te_pols = tc.get("/api/policies?language=te").json()
    assert hi_pols["total_clauses"] >= 12
    assert te_pols["total_clauses"] >= 12
    assert all(c["language"] == "hi" for c in hi_pols["clauses"])
    assert all(c["language"] == "te" for c in te_pols["clauses"])
