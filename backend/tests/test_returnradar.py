"""Comprehensive automated tests for ReturnRadar backend."""

from __future__ import annotations

import io
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings
from app.database import Base, get_db
from app.main import create_app
from app.models import PolicyClause, PolicyDocument, Product, Purchase, Seller
from app.repositories.embedding_repository import EmbeddingRepository
from app.services.deadline_service import DeadlineService, add_calendar_months
from app.services.eligibility_engine import EligibilityRuleEngine
from app.services.invoice_service import InvoiceParserService
from app.services.param2_client import (
    Param2AuthError,
    Param2EmbeddingClient,
    Param2RateLimitError,
    Param2SpecConfig,
    Param2UnavailableError,
    Param2ValidationError,
)
from app.services.policy_comparison_service import PolicyComparisonService
from app.services.retrieval_services import ExceptionRetrievalService, SearchOrchestrator
from app.services.seed_service import seed_demo_data


@pytest.fixture()
def db_session(tmp_path: Path):
    db_file = tmp_path / "test_returnradar.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSession()
    seed_demo_data(db)
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "api_test.db"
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
        yield tc
    engine.dispose()


# =========================================================
# 1. Deadline Engine Tests
# =========================================================

def test_deadline_calculations_and_leap_years(db_session):
    svc = DeadlineService("Asia/Kolkata")
    ref = date(2026, 12, 16)

    # EchoBuds S: delivered 2026-12-11, 7 days -> 2026-12-18 (2 days left)
    echobuds = db_session.query(Purchase).filter(Purchase.invoice_reference == "INV-BC-2026-8841").first()
    windows = svc.calculate_all_windows(echobuds, reference_date=ref)
    assert windows["replacement"].status == "window_open"
    assert windows["replacement"].deadline_date == date(2026, 12, 18)
    assert windows["replacement"].days_remaining == 2
    assert windows["return"].status == "missing_information"  # Not treated as 0 days!
    assert windows["warranty"].status == "window_open"
    assert windows["warranty"].deadline_date == date(2027, 12, 11)

    # Closing today: VoltMax 65W delivered 2026-12-09 + 7 days = 2026-12-16
    charger = db_session.query(Purchase).filter(Purchase.invoice_reference == "INV-BC-2026-8750").first()
    c_win = svc.calculate_all_windows(charger, reference_date=ref)
    assert c_win["return"].status == "closing_today"
    assert c_win["return"].days_remaining == 0

    # Expired replacement with active warranty: SuryaWash Washing Machine
    washer = db_session.query(Purchase).filter(Purchase.invoice_reference == "INV-DE-2026-1904").first()
    w_win = svc.calculate_all_windows(washer, reference_date=ref)
    assert w_win["replacement"].status == "expired"
    assert w_win["warranty"].status == "window_open"

    # Leap year calendar month arithmetic
    assert add_calendar_months(date(2024, 2, 29), 12) == date(2025, 2, 28)
    assert add_calendar_months(date(2024, 2, 29), 48) == date(2028, 2, 29)

    # Missing dates/durations never treated as zero days
    kurta = db_session.query(Purchase).filter(Purchase.invoice_reference == "BILL-ML-2026-102").first()
    k_win = svc.calculate_all_windows(kurta, reference_date=ref)
    assert k_win["return"].status == "missing_information"
    assert k_win["replacement"].status == "missing_information"
    assert k_win["warranty"].status == "missing_information"


# =========================================================
# 2. Exception-Aware Rule Engine Tests
# =========================================================

def test_exception_distinguishes_preference_vs_defect(db_session):
    echobuds = db_session.query(Purchase).filter(Purchase.invoice_reference == "INV-BC-2026-8841").first()
    exc_service = ExceptionRetrievalService(db_session)
    engine = EligibilityRuleEngine(DeadlineService("Asia/Kolkata"))
    ref = date(2026, 12, 16)

    gen_clauses = db_session.query(PolicyClause).filter(PolicyClause.clause_code.in_(["BC-EL-GEN-01", "BC-EL-REP-01"])).all()
    exc_hits = exc_service.retrieve_exceptions(
        query="opened earbuds",
        general_clauses=gen_clauses,
        category=echobuds.category,
        seller_name=echobuds.seller_name,
        product_name=echobuds.product_name,
    )
    exc_clauses = [h["clause"] for h in exc_hits]
    alt_clauses = db_session.query(PolicyClause).filter(PolicyClause.clause_code == "BC-EL-WAR-01").all()

    # Customer A: opened earbuds, dislikes sound -> Excluded!
    pref_assess = engine.assess(
        purchase=echobuds,
        issue_category="preference_dissatisfaction",
        confirmed_conditions={"is_opened": True, "has_invoice_and_box": True},
        exception_clauses=exc_clauses,
        alternative_clauses=alt_clauses,
        reference_date=ref,
    )
    assert pref_assess.overall_status == "excluded_by_confirmed_condition"
    assert any(e["clause_code"] == "BC-EL-EXC-01" for e in pref_assess.triggered_exclusions)

    # Customer B: opened earbuds, left side defect, no accidental damage -> Potentially applicable!
    defect_assess = engine.assess(
        purchase=echobuds,
        issue_category="functional_defect",
        confirmed_conditions={"accidental_damage": False, "physical_damage": False, "has_invoice_and_box": True},
        exception_clauses=exc_clauses,
        alternative_clauses=alt_clauses,
        reference_date=ref,
    )
    assert defect_assess.overall_status == "potentially_applicable"
    assert defect_assess.recommended_route == "replacement"
    assert len(defect_assess.triggered_exclusions) == 0

    # Missing facts -> asks clarification instead of guessing
    missing_assess = engine.assess(
        purchase=echobuds,
        issue_category="preference_dissatisfaction",
        confirmed_conditions={},
        exception_clauses=exc_clauses,
        alternative_clauses=alt_clauses,
        reference_date=ref,
    )
    assert missing_assess.overall_status == "missing_information"
    assert len(missing_assess.missing_conditions) >= 1


# =========================================================
# 3. Policy Conflict Detection & Seller Comparison
# =========================================================

def test_conflict_detection_and_seller_compare(db_session):
    comp = PolicyComparisonService(db_session)
    conflicts = comp.detect_conflicts()
    assert len(conflicts) >= 2

    # Verify warranty (12 months) vs replacement (7 days) is NEVER flagged as a conflict
    for c in conflicts:
        assert c["source_a"]["duration_unit"] == c["source_b"]["duration_unit"]
        assert c["source_a"]["remedy_type"] == c["source_b"]["remedy_type"]
        assert c["review_required"] is True

    # Verify EchoBuds S 10d listing vs 7d seller policy conflict is caught
    echobuds_conf = [c for c in conflicts if c["seller_name"] == "BazaarCart" and c["precautionary_shorter_window_days"] == 7]
    assert len(echobuds_conf) >= 1

    # Compare EchoBuds S across sellers
    comparison = comp.compare_sellers_for_product("EchoBuds S")
    sellers = {o["seller_name"] for o in comparison["offers"]}
    assert {"BazaarCart", "DeccanElectro", "KaveriTech Direct", "MetroLocal Retail"}.issubset(sellers)
    ml_offer = next(o for o in comparison["offers"] if o["seller_name"] == "MetroLocal Retail")
    assert "return_duration_days" in ml_offer["missing_information"]


# =========================================================
# 4. Param 2 Client Error Handling & Vector Validation
# =========================================================

def _make_ready_settings(url: str = "https://param2.example.invalid/embed") -> Settings:
    s = Settings()
    s._param_api_key = "test-secret-key"
    s.param_api_url = url
    s.param_model_id = "param2-embed-test"
    return s


def test_param2_client_auth_rate_limit_malformed_and_normalization():
    # 1. Missing spec blocks cleanly
    s = _make_ready_settings()
    no_spec = Param2EmbeddingClient(settings=s, spec=Param2SpecConfig(spec_loaded=False))
    with pytest.raises(Param2UnavailableError):
        no_spec.embed_query("test")

    spec = Param2SpecConfig(spec_loaded=True, request_format="json", response_format="json", max_batch_size=2)

    # 2. Auth error 401 -> Param2AuthError, never retried
    auth_calls = {"n": 0}
    def auth_handler(req: httpx.Request) -> httpx.Response:
        auth_calls["n"] += 1
        return httpx.Response(401, json={"error": "unauthorized"})

    auth_client = Param2EmbeddingClient(
        settings=s,
        spec=spec,
        http_client=httpx.Client(transport=httpx.MockTransport(auth_handler)),
        max_retries=2,
    )
    with pytest.raises(Param2AuthError):
        auth_client.embed_query("hello")
    assert auth_calls["n"] == 1

    # 3. Rate limit 429 -> retries then raises Param2RateLimitError
    rate_calls = {"n": 0}
    def rate_handler(req: httpx.Request) -> httpx.Response:
        rate_calls["n"] += 1
        return httpx.Response(429, headers={"Retry-After": "0"}, json={"error": "rate_limit"})

    rate_client = Param2EmbeddingClient(
        settings=s,
        spec=spec,
        http_client=httpx.Client(transport=httpx.MockTransport(rate_handler)),
        max_retries=1,
    )
    with pytest.raises(Param2RateLimitError):
        rate_client.embed_query("hello")
    assert rate_calls["n"] == 2

    # 4. Malformed NaN vector -> Param2ValidationError
    def nan_handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"embeddings": [[0.1, float("nan"), 0.3]]})

    nan_client = Param2EmbeddingClient(
        settings=s,
        spec=spec,
        http_client=httpx.Client(transport=httpx.MockTransport(nan_handler)),
    )
    with pytest.raises(Param2ValidationError):
        nan_client.validate_response({"embeddings": [[0.1, float("nan"), 0.3]]}, expected_count=1)

    # 5. Valid dynamic dimension detection & L2 normalization
    def ok_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        inp = body["input"]
        count = 1 if isinstance(inp, str) else len(inp)
        vecs = [[3.0, 4.0, 0.0, 0.0] for _ in range(count)]
        return httpx.Response(200, json={"embeddings": vecs})

    ok_client = Param2EmbeddingClient(
        settings=s,
        spec=spec,
        http_client=httpx.Client(transport=httpx.MockTransport(ok_handler)),
    )
    out = ok_client.embed_documents(["doc1", "doc2", "doc3"])
    assert out.shape == (3, 4)
    assert ok_client.usage.detected_dimension == 4
    assert np.allclose(np.linalg.norm(out, axis=1), 1.0, atol=1e-5)

    # 6. Expiration check
    expired_client = Param2EmbeddingClient(settings=s, spec=spec)
    with pytest.raises(Param2UnavailableError) as exc_info:
        expired_client._ensure_ready(now=datetime(2026, 12, 18, 0, 0, tzinfo=s.tz))
    assert exc_info.value.code == "api_expired"


# =========================================================
# 5. Invoice Extraction Tests
# =========================================================

def test_invoice_parser_text_and_scanned_pdf():
    parser = InvoiceParserService()
    sample = (
        "Tax Invoice\n"
        "Seller: BazaarCart\n"
        "Invoice No: INV-TEST-9910\n"
        "Order ID: ORD-TEST-4455\n"
        "Date: 2026-12-14\n"
        "Product: EchoBuds S Wireless Earbuds\n"
        "Grand Total: INR 3,499.00\n"
    )
    res = parser.parse_uploaded_file("receipt.txt", sample.encode("utf-8"))
    assert res["status"] == "parsed"
    ext = res["extracted"]
    assert ext["seller_name"] == "BazaarCart"
    assert ext["purchase_amount"] == 3499.0
    assert ext["purchase_date"] == "2026-12-14"
    assert ext["invoice_reference"] == "INV-TEST-9910"
    assert ext["order_reference"] == "ORD-TEST-4455"

    # Invalid extension rejected
    bad = parser.parse_uploaded_file("image.png", b"PNGDATA")
    assert bad["status"] == "unsupported_file_type"

    # Fake invalid PDF header rejected
    bad_pdf = parser.parse_uploaded_file("scan.pdf", b"NOT_A_PDF")
    assert bad_pdf["status"] == "invalid_pdf"


# =========================================================
# 6. End-to-End FastAPI Integration & Persistence
# =========================================================

def test_api_crud_persistence_search_and_ics(client: TestClient):
    # Health & Dashboard
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["database"]["purchases"] >= 30

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    assert dash.json()["total_purchases"] >= 30

    # Create real user purchase & confirm it survives demo reset
    create_resp = client.post(
        "/api/purchases",
        json={
            "product_name": "Test Audio Speaker",
            "brand": "KaveriTech",
            "category": "Electronics",
            "seller_name": "BazaarCart",
            "purchase_amount": 4999,
            "purchase_date": "2026-12-15",
            "delivery_date": "2026-12-16",
            "invoice_reference": "INV-USER-001",
            "return_duration_days": 7,
            "replacement_duration_days": 7,
            "warranty_duration_months": 12,
        },
    )
    assert create_resp.status_code == 201
    created_id = create_resp.json()["id"]
    assert create_resp.json()["is_demo"] is False

    # Update purchase
    upd = client.put(f"/api/purchases/{created_id}", json={"notes": "Updated note"})
    assert upd.status_code == 200
    assert upd.json()["notes"] == "Updated note"

    # Demo reset keeps real user purchase intact
    rst = client.post("/api/demo/reset")
    assert rst.status_code == 200
    still_there = client.get(f"/api/purchases/{created_id}")
    assert still_there.status_code == 200

    # Delete user purchase
    dlt = client.delete(f"/api/purchases/{created_id}")
    assert dlt.status_code == 200
    assert client.get(f"/api/purchases/{created_id}").status_code == 404

    # Search keyword baseline + unrelated no-match
    kw_res = client.post("/api/search", json={"query": "EchoBuds S left side not working", "mode": "keyword_baseline"})
    assert kw_res.status_code == 200
    assert kw_res.json()["status"] == "ok"

    no_match = client.post("/api/search", json={"query": "today cricket score weather mumbai", "mode": "keyword_baseline"})
    assert no_match.status_code == 200
    assert no_match.json()["status"] == "no_match"

    # Param 2 search runs cleanly (returns no_match when temp test DB has no indexed vectors, or live_api_unavailable when unconfigured)
    p2_res = client.post("/api/search", json={"query": "నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు", "mode": "param2_exception_aware"})
    assert p2_res.status_code == 200
    assert p2_res.json()["status"] in {"no_match", "ok", "live_api_unavailable"}

    # Explicitly test unconfigured Param 2 reports live_api_unavailable without faking embeddings
    from app.config import get_settings
    unconf = Settings()
    unconf._param_api_key = ""
    client.app.dependency_overrides[get_settings] = lambda: unconf
    try:
        unconf_res = client.post("/api/search", json={"query": "నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు", "mode": "param2_exception_aware"})
        assert unconf_res.status_code == 200
        assert unconf_res.json()["status"] == "live_api_unavailable"
    finally:
        client.app.dependency_overrides.pop(get_settings, None)

    # Compare & Conflicts
    cmp_res = client.post("/api/policies/compare", json={"product_query": "EchoBuds S"})
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["offers"]) >= 3

    conf_res = client.post("/api/policies/conflicts", json={})
    assert conf_res.status_code == 200
    assert conf_res.json()["total_conflicts"] >= 2

    # Create reminder & download ICS
    rem_res = client.post(
        "/api/reminders",
        json={"title": "Check EchoBuds S deadline", "reminder_type": "replacement", "due_date": "2026-12-18"},
    )
    assert rem_res.status_code == 201
    rem_id = rem_res.json()["id"]
    ics = client.get(f"/api/reminders/{rem_id}/ics")
    assert ics.status_code == 200
    assert "BEGIN:VCALENDAR" in ics.text
