"""ReturnRadar — Streamlit App styled to match the local React + Tailwind UI.

Reuses all backend SQLAlchemy models, Param2EmbeddingClient, retrieval services,
deterministic DeadlineService, EligibilityRuleEngine, PolicyComparisonService,
InvoiceParserService, language_service, and ResponseGeneratorService.
"""

from __future__ import annotations

import html
import json
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _load_streamlit_secrets() -> None:
    """Bridge Streamlit Cloud Secrets (top-level or nested) into env vars safely."""
    target_keys = {
        "PARAM_API_KEY",
        "PARAM_API_URL",
        "PARAM_MODEL_ID",
        "APP_TIMEZONE",
        "APP_ENV",
        "DEMO_REFERENCE_DATE",
    }
    try:
        secrets_dict = st.secrets.to_dict() if hasattr(st.secrets, "to_dict") else dict(st.secrets)
        for k, v in secrets_dict.items():
            if k in target_keys and not os.environ.get(k):
                os.environ[k] = str(v)
            elif isinstance(v, dict):
                for sub_k, sub_v in v.items():
                    if sub_k in target_keys and not os.environ.get(sub_k):
                        os.environ[sub_k] = str(sub_v)
    except Exception:
        pass


_load_streamlit_secrets()

from app.config import get_settings

get_settings.cache_clear()

from app.database import SessionLocal, init_db
from app.models import PolicyClause, Product, Purchase, Reminder, Seller
from app.repositories.embedding_repository import (
    EmbeddingRepository,
    clause_channel,
    cosine_similarity_scores,
)
from app.services.deadline_service import DeadlineService
from app.services.eligibility_engine import EligibilityRuleEngine
from app.services.invoice_service import InvoiceParserService
from app.services.language_service import resolve_response_language
from app.services.param2_client import Param2EmbeddingClient
from app.services.policy_comparison_service import PolicyComparisonService
from app.services.response_generator import ResponseGeneratorService
from app.services.retrieval_services import (
    ExceptionRetrievalService,
    IssueMatchingService,
    PolicyRetrievalService,
    ProductRetrievalService,
    SearchOrchestrator,
)
from app.services.seed_service import ensure_preferences, seed_demo_data
from app.utils.text_utils import redact_pii

st.set_page_config(
    page_title="ReturnRadar — Know your options. Protect every purchase.",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject CSS matching the local React + Tailwind aesthetic
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600;700&family=Noto+Sans+Telugu:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: "Plus Jakarta Sans", "Noto Sans Telugu", "Noto Sans Devanagari", system-ui, sans-serif;
    color: #0F172A;
}

.stApp {
    background-color: #FAF9F6;
}

section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

section[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start;
    text-align: left;
    border-radius: 12px;
    font-weight: 500;
    font-size: 0.875rem;
    padding: 0.55rem 0.85rem;
    border: 1px solid transparent;
    background-color: transparent;
    color: #475569;
    transition: all 0.15s ease;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #F8FAFC;
    color: #0F172A;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background-color: #F0FDFA;
    color: #115E59;
    border: 1px solid #99F6E4;
    font-weight: 600;
}

.rr-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 0 14px 0;
    border-bottom: 1px solid #F1F5F9;
    margin-bottom: 12px;
}

.rr-logo {
    width: 36px;
    height: 36px;
    border-radius: 11px;
    background: #0D9488;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 1px 2px rgba(0,0,0,0.08);
    flex-shrink: 0;
}

.rr-card {
    background: #FFFFFF;
    border: 1px solid rgba(226,232,240,0.9);
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    margin-bottom: 12px;
}

.rr-kpi-label {
    font-size: 12px;
    font-weight: 500;
    color: #64748B;
}

.rr-kpi-value {
    font-size: 24px;
    font-weight: 800;
    color: #0F172A;
    margin-top: 4px;
}

.rr-banner-amber {
    background: rgba(255, 251, 235, 0.75);
    border: 1px solid #FDE68A;
    border-radius: 16px;
    padding: 16px 20px;
    margin: 8px 0 18px 0;
}

.rr-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 11px;
    font-weight: 600;
    border: 1px solid;
}

.rr-pill-open { background: #ECFDF5; color: #065F46; border-color: #A7F3D0; }
.rr-pill-warn { background: #FFFBEB; color: #92400E; border-color: #FCD34D; }
.rr-pill-err  { background: #FFF1F2; color: #9F1239; border-color: #FECDD3; }
.rr-pill-mute { background: #F1F5F9; color: #475569; border-color: #CBD5E1; }

.rr-topbar {
    background: rgba(255,255,255,0.95);
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 12px 18px;
    margin-bottom: 18px;
}
</style>
""",
    unsafe_allow_html=True,
)

SOURCE_LANG_BADGES = {"en": "English", "hi": "हिन्दी (Hindi)", "te": "తెలుగు (Telugu)"}
NAV_ITEMS = [
    ("Dashboard", "📊 Dashboard"),
    ("Ask ReturnRadar", "💬 Ask ReturnRadar"),
    ("My Purchases", "🛍️ My Purchases"),
    ("Add Purchase", "➕ Add Purchase"),
    ("Policy Explorer", "📖 Policy Explorer"),
    ("Compare", "⚖️ Compare"),
    ("Warranty Vault", "🛡️ Warranty Vault"),
    ("Reminders", "🔔 Reminders"),
    ("Evaluation", "📈 Evaluation"),
]

UI_STRINGS = {
    "en": {
        "Dashboard": "Dashboard",
        "Ask ReturnRadar": "Ask ReturnRadar",
        "My Purchases": "My Purchases",
        "Add Purchase": "Add Purchase",
        "Policy Explorer": "Policy Explorer",
        "Compare": "Compare",
        "Warranty Vault": "Warranty Vault",
        "Reminders": "Reminders",
        "Evaluation": "Evaluation",
        "total_purchases": "Total Purchases",
        "recorded_value": "Recorded Purchase Value",
        "active_ret_rep": "Active Returns / Replacements",
        "active_war": "Active Warranties",
        "upcoming": "Upcoming Deadlines",
        "recent": "Recent Purchases",
        "ask_title": "Ask ReturnRadar in Any Indian Language",
        "ask_sub": "Describe your product problem in English, Telugu, Hindi, or mixed phrasing. Param 2 retrieves matching purchases, general policies, mandatory exceptions, and warranty alternatives.",
        "check_btn": "Check Protection & Policies",
    },
    "te": {
        "Dashboard": "డ్యాష్‌బోర్డ్",
        "Ask ReturnRadar": "రిటర్న్‌రాడార్‌ను అడగండి",
        "My Purchases": "నా కొనుగోళ్లు",
        "Add Purchase": "కొనుగోలు జోడించండి",
        "Policy Explorer": "పాలసీ ఎక్స్‌ప్లోరర్",
        "Compare": "సెల్లర్ల పోలిక",
        "Warranty Vault": "వారంటీ వాల్ట్",
        "Reminders": "రిమైండర్లు",
        "Evaluation": "మూల్యాంకనం",
        "total_purchases": "మొత్తం కొనుగోళ్లు",
        "recorded_value": "నమోదైన కొనుగోలు విలువ",
        "active_ret_rep": "యాక్టివ్ రిటర్న్ / రీప్లేస్‌మెంట్",
        "active_war": "యాక్టివ్ వారంటీలు",
        "upcoming": "రాబోయే గడువులు",
        "recent": "ఇటీవలి కొనుగోళ్లు",
        "ask_title": "మీ సమస్యను మీ భాషలో అడగండి",
        "ask_sub": "తెలుగు, హిందీ లేదా ఇంగ్లీష్‌లో సమస్యను వివరించండి. పరమ్ 2 సంబంధిత కొనుగోలు, పాలసీ నియమాలు, మినహాయింపులు మరియు వారంటీ మార్గాలను చూపుతుంది.",
        "check_btn": "హక్కులు & పాలసీలు తనిఖీ చేయండి",
    },
    "hi": {
        "Dashboard": "डैशबोर्ड",
        "Ask ReturnRadar": "ReturnRadar से पूछें",
        "My Purchases": "मेरी खरीदारी",
        "Add Purchase": "खरीदारी जोड़ें",
        "Policy Explorer": "पॉलिसी एक्सप्लोरर",
        "Compare": "विक्रेता तुलना",
        "Warranty Vault": "वारंटी वॉल्ट",
        "Reminders": "रिमाइंडर",
        "Evaluation": "मूल्यांकन",
        "total_purchases": "कुल खरीदारी",
        "recorded_value": "कुल दर्ज मूल्य",
        "active_ret_rep": "सक्रिय रिटर्न / रिप्लेसमेंट",
        "active_war": "सक्रिय वारंटी",
        "upcoming": "आगामी अंतिम तिथियां",
        "recent": "हाल की खरीदारी",
        "ask_title": "अपनी भाषा में ReturnRadar से पूछें",
        "ask_sub": "अपनी समस्या हिंदी, तेलुगु या अंग्रेज़ी में लिखें। परम 2 संबंधित उत्पाद, सामान्य नीतियां, अनिवार्य अपवाद और वारंटी विकल्प ढूंढता है।",
        "check_btn": "सुरक्षा और नीतियां जांचें",
    },
}


def status_pill_html(status: str, label: str | None = None) -> str:
    txt = html.escape(label or status.replace("_", " ").title())
    if status in {"window_open", "potentially_applicable"}:
        cls = "rr-pill-open"
    elif status in {"closing_today", "conflicting_information", "requires_review"}:
        cls = "rr-pill-warn"
    elif status in {"expired", "excluded_by_confirmed_condition"}:
        cls = "rr-pill-err"
    else:
        cls = "rr-pill-mute"
    return f'<span class="rr-pill {cls}">{txt}</span>'


@st.cache_resource
def bootstrap_app() -> dict[str, int]:
    """Initialize SQLite schema and seed demonstration records once per process."""
    init_db()
    with SessionLocal() as db:
        ensure_preferences(db)
        return seed_demo_data(db, reset_existing_demo=False)


def effective_ref_date(settings, is_demo: bool, use_demo_date: bool) -> date:
    if is_demo and use_demo_date:
        return settings.demo_reference_date
    return datetime.now(settings.tz).date()


def serialize_clause(
    clause: PolicyClause,
    score: float,
    channel: str,
    method: str,
    resp_gen: ResponseGeneratorService,
    lang: str,
) -> dict:
    doc = clause.document
    out = {
        "clause_id": clause.id,
        "clause_code": clause.clause_code,
        "section_title": clause.section_title,
        "clause_type": clause.clause_type,
        "seller_name": clause.seller_name,
        "remedy_type": clause.remedy_type,
        "source_page": clause.source_page,
        "document_title": doc.title if doc else "",
        "policy_version": doc.policy_version if doc else "",
        "source_name": doc.source_name if doc else "",
        "language": clause.language,
        "content": clause.content,
        "duration_value": clause.duration_value,
        "duration_unit": clause.duration_unit,
        "counting_basis": clause.counting_basis,
        "is_mandatory_exception": clause.is_mandatory_exception,
        "similarity_score": score,
        "retrieval_channel": channel,
        "retrieval_method": method,
    }
    out["localized_summary"] = resp_gen.localize_clause_summary(out, lang)  # type: ignore[arg-type]
    return out


def render_clause_card(c: dict, variant: str = "default") -> None:
    lang_badge = SOURCE_LANG_BADGES.get(c.get("language", "en"), "English")
    border_col = "#FECDD3" if variant == "exception" else "#99F6E4" if variant == "alternative" else "#E2E8F0"
    bg_col = "rgba(255,241,242,0.45)" if variant == "exception" else "rgba(240,253,250,0.45)" if variant == "alternative" else "#FFFFFF"
    summary_html = ""
    if c.get("localized_summary") and c["localized_summary"].strip() != c["content"].strip():
        summary_html = f'<p style="font-size:14px;font-weight:500;color:#0F172A;margin:6px 0;">{html.escape(c["localized_summary"])}</p>'
        content_style = "font-size:12px;color:#475569;border-left:2px solid #CBD5E1;padding-left:10px;margin:4px 0;"
    else:
        content_style = "font-size:13.5px;color:#334155;margin:6px 0;line-height:1.5;"

    st.markdown(
        f"""
        <div style="background:{bg_col};border:1px solid {border_col};border-radius:14px;padding:14px 16px;margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
            <strong style="font-size:14px;color:#0F172A;">{html.escape(c["section_title"])}</strong>
            <code style="font-size:11px;background:#F1F5F9;padding:2px 7px;border-radius:6px;color:#334155;">{html.escape(c["clause_code"])}</code>
          </div>
          {summary_html}
          <p style="{content_style}">{html.escape(c["content"])}</p>
          <div style="display:flex;flex-wrap:wrap;gap:8px;font-size:11px;color:#64748B;margin-top:8px;">
            <span class="rr-pill rr-pill-open">Source Language: {html.escape(lang_badge)}</span>
            <span>{html.escape(c.get("document_title", ""))}</span>
            <span>{html.escape(c.get("policy_version", ""))}</span>
            <span>Page {c.get("source_page", 1)}</span>
            <span>Seller: {html.escape(c.get("seller_name", ""))}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    bootstrap_app()
    _load_streamlit_secrets()
    get_settings.cache_clear()
    settings = get_settings()
    client = Param2EmbeddingClient(settings=settings)
    health = client.health_check()

    if "page" not in st.session_state:
        st.session_state["page"] = "Dashboard"
    if "ask_query" not in st.session_state:
        st.session_state["ask_query"] = ""
    if "confirmed_conds" not in st.session_state:
        st.session_state["confirmed_conds"] = {}
    if "selected_pid" not in st.session_state:
        st.session_state["selected_pid"] = None

    # Auto-sync Param 2 embeddings on fresh cloud container if Secrets are present
    with SessionLocal() as db:
        repo = EmbeddingRepository(db)
        emb_counts = repo.embedding_counts()
        if health["status"] == "ready" and (emb_counts["products"] == 0 or emb_counts["policies"] == 0):
            with st.spinner("Initializing BharatGen Param 2 vector index..."):
                repo.sync_product_embeddings(client, settings.param_model_id)
                repo.sync_policy_embeddings(client, settings.param_model_id)
                repo.sync_issue_exemplars(client, settings.param_model_id)
                emb_counts = repo.embedding_counts()

    # =========================================================
    # SIDEBAR (matches local React left navigation sidebar)
    # =========================================================
    with st.sidebar:
        st.markdown(
            """
            <div class="rr-brand">
              <div class="rr-logo">R</div>
              <div>
                <div style="font-weight:700;font-size:15px;color:#0F172A;line-height:1.2;">ReturnRadar</div>
                <div style="font-size:11px;color:#64748B;line-height:1.25;">Know your options. Protect every purchase.</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for key, label in NAV_ITEMS:
            btn_type = "primary" if st.session_state["page"] == key else "secondary"
            if st.button(label, key=f"nav_{key}", type=btn_type, use_container_width=True):
                st.session_state["page"] = key
                st.rerun()

        st.divider()
        show_demo = st.checkbox("Show Demo Data", value=True)
        use_demo_date = st.checkbox("Use 16 Dec 2026 Demo Date", value=True)
        if st.button("🔄 Reset Demo Data", use_container_width=True):
            with SessionLocal() as db:
                seed_demo_data(db, reset_existing_demo=True)
            st.success("Demo data restored (user records preserved).")
            st.rerun()

    # =========================================================
    # TOP HEADER BAR (Quick Search + Param 2 Pill + Language)
    # =========================================================
    top_col1, top_col2, top_col3 = st.columns([3.2, 1.5, 1.5])
    with top_col1:
        with st.form("topbar_search", clear_on_submit=True):
            q_col, b_col = st.columns([5, 1])
            top_q = q_col.text_input(
                "Quick Search",
                label_visibility="collapsed",
                placeholder="Ask in తెలుగు, हिन्दी, or English (e.g., నా హెడ్‌ఫోన్స్‌లో సౌండ్ రావడం లేదు)",
            )
            if b_col.form_submit_button("Ask", use_container_width=True) and top_q.strip():
                st.session_state["ask_query"] = top_q.strip()
                st.session_state["confirmed_conds"] = {}
                st.session_state["selected_pid"] = None
                st.session_state["page"] = "Ask ReturnRadar"
                st.rerun()

    with top_col2:
        if health["status"] == "ready":
            st.markdown(
                '<div style="padding-top:6px;">' + status_pill_html("window_open", "● Param 2 Live Ready") + "</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="padding-top:6px;">' + status_pill_html("closing_today", "● Param 2 Pending Secrets") + "</div>",
                unsafe_allow_html=True,
            )

    with top_col3:
        lang_choice = st.selectbox(
            "Language",
            options=["auto", "en", "te", "hi"],
            index=0,
            label_visibility="collapsed",
            format_func=lambda x: {
                "auto": "Auto-detect (Query Language)",
                "en": "English",
                "te": "తెలుగు (Telugu)",
                "hi": "हिन्दी (Hindi)",
            }[x],
        )

    ui_lang = "en" if lang_choice == "auto" else lang_choice
    ui = UI_STRINGS[ui_lang]

    st.caption("Demonstration Mode (Ref Date: 16 Dec 2026) • Powered exclusively by BharatGen Param 2 Embedding")

    if health["status"] != "ready":
        with st.expander("Connect BharatGen Param 2 API in Streamlit Cloud Secrets", expanded=False):
            st.markdown(
                "In Streamlit Community Cloud (**Manage app → Settings → Secrets**), paste:\n"
                "```toml\n"
                'PARAM_API_KEY = "your_key"\n'
                'PARAM_API_URL = "https://api-3cf4b59f.bharatgen.com/v1/embeddings"\n'
                'PARAM_MODEL_ID = "param2-embedding"\n'
                "```\n"
                "Until Secrets are added, deterministic features and Keyword Baseline search work normally."
            )

    page = st.session_state["page"]

    # =========================================================
    # 1. DASHBOARD (Default landing view matching local React /)
    # =========================================================
    if page == "Dashboard":
        st.markdown(f"## {ui['Dashboard']}")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            q = db.query(Purchase)
            if not show_demo:
                q = q.filter(Purchase.is_demo.is_(False))
            purchases = q.order_by(Purchase.purchase_date.desc(), Purchase.id.desc()).all()

            all_cats = sorted({p.category for p in purchases})
            all_sellers = sorted({p.seller_name for p in purchases})
            f1, f2, _ = st.columns([1.2, 1.2, 3])
            cat_filter = f1.selectbox("Category", ["All Categories", *all_cats], label_visibility="collapsed")
            seller_filter = f2.selectbox("Seller", ["All Sellers", *all_sellers], label_visibility="collapsed")

            filtered = [
                p for p in purchases
                if (cat_filter == "All Categories" or p.category == cat_filter)
                and (seller_filter == "All Sellers" or p.seller_name == seller_filter)
            ]

            total_val = sum(float(p.purchase_amount) for p in filtered)
            act_ret = act_rep = act_war = exp_cnt = 0
            app_val = 0.0
            upcoming = []
            cat_vals: dict[str, float] = {}

            for p in filtered:
                amt = float(p.purchase_amount)
                cat_vals[p.category] = cat_vals.get(p.category, 0.0) + amt
                wins = deadline_svc.calculate_all_windows(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                if wins["return"].status in {"window_open", "closing_today"}:
                    act_ret += 1
                if wins["replacement"].status in {"window_open", "closing_today"}:
                    act_rep += 1
                if wins["warranty"].status in {"window_open", "closing_today"}:
                    act_war += 1

                has_app = False
                for wn, w in wins.items():
                    if w.status in {"window_open", "closing_today"} and w.days_remaining is not None:
                        lim = 15 if wn == "warranty" else 14
                        if w.days_remaining <= lim:
                            has_app = True
                            upcoming.append(
                                {
                                    "product_name": p.product_name,
                                    "seller_name": p.seller_name,
                                    "window": wn.upper(),
                                    "due": w.deadline_date.isoformat() if w.deadline_date else "",
                                    "days": w.days_remaining,
                                    "amount": amt,
                                    "status": w.status,
                                }
                            )
                if has_app:
                    exp_cnt += 1
                    app_val += amt

            k1, k2, k3, k4 = st.columns(4)
            for col, lbl, val in [
                (k1, ui["total_purchases"], str(len(filtered))),
                (k2, ui["recorded_value"], f"₹{total_val:,.0f}"),
                (k3, ui["active_ret_rep"], f"{act_ret} / {act_rep}"),
                (k4, ui["active_war"], str(act_war)),
            ]:
                col.markdown(
                    f'<div class="rr-card"><div class="rr-kpi-label">{html.escape(lbl)}</div>'
                    f'<div class="rr-kpi-value">{html.escape(val)}</div></div>',
                    unsafe_allow_html=True,
                )

            b_left, b_right = st.columns([4, 1.2])
            b_left.markdown(
                f"""
                <div class="rr-banner-amber">
                  <div style="font-weight:700;font-size:15px;color:#0F172A;">⚠️ Expiring Protection: {exp_cnt} purchases</div>
                  <div style="font-size:13px;color:#475569;margin-top:2px;">Value at approaching deadlines: <strong>₹{app_val:,.0f}</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with b_right:
                st.write("")
                if st.button("Ask ReturnRadar →", type="primary", use_container_width=True):
                    st.session_state["page"] = "Ask ReturnRadar"
                    st.rerun()

            col_up, col_chart = st.columns([1.8, 1.1])
            with col_up:
                st.markdown(f"#### {ui['upcoming']}")
                upcoming.sort(key=lambda r: r["days"])
                for d in upcoming[:8]:
                    d_lbl = "Today" if d["days"] == 0 else f"{d['days']}d left"
                    st.markdown(
                        f"""
                        <div class="rr-card" style="padding:12px 16px;display:flex;justify-content:space-between;align-items:center;">
                          <div>
                            <div style="font-weight:600;font-size:14px;">{html.escape(d["product_name"])}</div>
                            <div style="font-size:12px;color:#64748B;">{html.escape(d["seller_name"])} • {d["window"]} • Due {d["due"]} (₹{d["amount"]:,.0f})</div>
                          </div>
                          <div style="display:flex;align-items:center;gap:8px;">
                            <span style="font-size:12px;font-weight:600;color:#334155;">{d_lbl}</span>
                            {status_pill_html(d["status"])}
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with col_chart:
                st.markdown("#### Value by Category (INR)")
                if cat_vals:
                    df_cat = pd.DataFrame(
                        [{"Category": k, "Value (INR)": v} for k, v in sorted(cat_vals.items(), key=lambda x: x[1], reverse=True)]
                    ).set_index("Category")
                    st.bar_chart(df_cat, color="#0D9488")

            st.markdown(f"#### {ui['recent']}")
            r_cols = st.columns(3)
            for idx, p in enumerate(filtered[:6]):
                wins = deadline_svc.calculate_all_windows(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                with r_cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="rr-card">
                          <div style="display:flex;justify-content:space-between;gap:8px;">
                            <div>
                              <div style="font-weight:700;font-size:14px;">{html.escape(p.product_name)}</div>
                              <div style="font-size:12px;color:#64748B;">{html.escape(p.seller_name)} • {html.escape(p.category)}</div>
                            </div>
                            <div style="font-weight:800;font-size:14px;">₹{float(p.purchase_amount):,.0f}</div>
                          </div>
                          <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;">
                            {status_pill_html(wins["replacement"].status)}
                            {status_pill_html(wins["warranty"].status)}
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # =========================================================
    # 2. ASK RETURNRADAR
    # =========================================================
    elif page == "Ask ReturnRadar":
        st.markdown(f"## {ui['ask_title']}")
        st.caption(ui["ask_sub"])

        samples = {
            "Hindi (Defect)": "मेरे ईयरबड्स की बाईं तरफ से आवाज़ नहीं आ रही है। क्या मैं इन्हें बदल सकता हूँ?",
            "Telugu (Defect)": "నా ఇయర్‌బడ్స్‌లో ఒక వైపు పనిచేయడం లేదు. రీప్లేస్‌మెంట్ వస్తుందా?",
            "English (Preference)": "I opened my earbuds but I do not like the sound quality.",
            "Mixed (Hinglish)": "Mera EchoBuds S left side kaam nahi kar raha, replacement milega kya?",
            "Washing Machine": "My washing machine stopped working after three months.",
        }
        scols = st.columns(len(samples))
        for col, (lbl, txt) in zip(scols, samples.items()):
            if col.button(lbl, use_container_width=True):
                st.session_state["ask_query"] = txt
                st.session_state["confirmed_conds"] = {}
                st.session_state["selected_pid"] = None

        default_mode = 0 if health["status"] == "ready" else 2
        mode = st.selectbox(
            "Retrieval Mode",
            ["param2_exception_aware", "param2_semantic", "keyword_baseline"],
            index=default_mode,
            format_func=lambda m: {
                "param2_exception_aware": "Param 2 + Exception-Aware (Primary)",
                "param2_semantic": "Param 2 Semantic Only",
                "keyword_baseline": "Deterministic Keyword Baseline",
            }[m],
        )

        with st.form("ask_form"):
            q_input = st.text_input(
                "Describe your product problem",
                value=st.session_state["ask_query"],
                placeholder="e.g., నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు or I opened my earbuds...",
            )
            if st.form_submit_button(ui["check_btn"], type="primary"):
                st.session_state["ask_query"] = q_input
                st.session_state["confirmed_conds"] = {}
                st.session_state["selected_pid"] = None

        active_q = st.session_state["ask_query"].strip()
        if len(active_q) >= 2:
            clean_q = redact_pii(active_q)
            lang_info = resolve_response_language(clean_q, lang_choice)
            r_lang = lang_info.response_language
            resp_gen = ResponseGeneratorService()
            deadline_svc = DeadlineService(settings.app_timezone)
            rule_engine = EligibilityRuleEngine(deadline_svc)

            with SessionLocal() as db:
                comp_svc = PolicyComparisonService(db)
                if mode == "keyword_baseline":
                    prod_svc = ProductRetrievalService(db, settings)
                    issue_svc = IssueMatchingService(db, settings)
                    pol_svc = PolicyRetrievalService(db, settings)
                    exc_svc = ExceptionRetrievalService(db, settings)
                    issue_match = issue_svc.match_issue_keyword(clean_q)
                    if st.session_state["selected_pid"]:
                        sel = db.query(Purchase).filter(Purchase.id == st.session_state["selected_pid"]).first()
                        cands = [{"purchase": sel, "score": 1.0}] if sel else []
                    else:
                        cands = prod_svc.search_purchases_keyword(clean_q, limit=5)
                        sel = cands[0]["purchase"] if cands else None
                    if sel:
                        gen_hits = pol_svc.retrieve_channel_keyword(clean_q, "general", sel.category, sel.seller_name, 3)
                        cond_hits = pol_svc.retrieve_channel_keyword(clean_q, "condition", sel.category, sel.seller_name, 3)
                        alt_hits = pol_svc.retrieve_channel_keyword(clean_q, "alternative", sel.category, sel.seller_name, 3)
                        exc_hits = exc_svc.retrieve_exceptions(clean_q, [h["clause"] for h in gen_hits], sel.category, sel.seller_name, sel.product_name, None, 4)
                        raw_res = {"status": "ok", "selected_purchase": sel, "candidate_purchases": cands, "issue_match": issue_match, "channels": {"general": gen_hits, "conditions": cond_hits, "exceptions": exc_hits, "alternatives": alt_hits}}
                    else:
                        raw_res = {"status": "no_match", "message": resp_gen.get_localized_system_message("no_match", r_lang)}
                else:
                    orch = SearchOrchestrator(db, client=client, settings=settings)
                    raw_res = orch.run_param2_search(
                        raw_query=clean_q,
                        selected_purchase_id=st.session_state["selected_pid"],
                        exception_aware=(mode == "param2_exception_aware"),
                    )

                st.caption(f"🌐 Response Language: **{SOURCE_LANG_BADGES[r_lang]}** ({lang_info.language_source.replace('_', ' ')})")

                if raw_res["status"] != "ok":
                    st.warning(raw_res.get("message") or resp_gen.get_localized_system_message("no_match", r_lang))
                else:
                    cands = raw_res["candidate_purchases"]
                    if len(cands) > 1:
                        labels = {c["purchase"].id: f"{c['purchase'].product_name} ({c['purchase'].seller_name} • ₹{float(c['purchase'].purchase_amount):,.0f})" for c in cands}
                        chosen_id = st.selectbox("Select exact purchase if multiple match:", options=list(labels.keys()), format_func=lambda pid: labels[pid], index=0)
                        if chosen_id != raw_res["selected_purchase"].id:
                            st.session_state["selected_pid"] = chosen_id
                            st.rerun()

                    sel_p: Purchase = raw_res["selected_purchase"]
                    ref_dt = effective_ref_date(settings, sel_p.is_demo, use_demo_date)
                    conflicts = comp_svc.detect_conflicts(sel_p.seller_name, sel_p.category, sel_p.product_name)
                    assessment = rule_engine.assess(
                        purchase=sel_p,
                        issue_category=raw_res["issue_match"]["issue_category"],
                        confirmed_conditions=st.session_state["confirmed_conds"],
                        exception_clauses=[h["clause"] for h in raw_res["channels"]["exceptions"]],
                        alternative_clauses=[h["clause"] for h in raw_res["channels"]["alternatives"]],
                        conflicts=conflicts,
                        reference_date=ref_dt,
                    )
                    loc = resp_gen.build_localized_assessment(sel_p, raw_res["issue_match"]["issue_category"], assessment, r_lang)

                    st.markdown(
                        f"""
                        <div class="rr-card">
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;">
                            <div>
                              <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:#0F766E;">{html.escape(loc['localized_issue_label'])}</div>
                              <div style="font-size:20px;font-weight:800;color:#0F172A;">{html.escape(sel_p.product_name)}</div>
                              <div style="font-size:13px;color:#64748B;">{html.escape(sel_p.seller_name)} • Delivered {sel_p.delivery_date or 'N/A'} • ₹{float(sel_p.purchase_amount):,.0f}</div>
                            </div>
                            <div>{status_pill_html(loc['overall_status'], loc['localized_overall_status'])}</div>
                          </div>
                          <div style="margin-top:14px;background:#F0FDFA;border:1px solid #99F6E4;border-radius:12px;padding:12px 14px;">
                            <div style="font-weight:600;font-size:14px;color:#0F172A;">{html.escape(loc['answer_summary'])}</div>
                            <div style="font-size:12.5px;color:#334155;margin-top:6px;"><strong>Next Step:</strong> {html.escape(loc['recommendation_text'])}</div>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    wcols = st.columns(3)
                    for col, wk in zip(wcols, ("return", "replacement", "warranty")):
                        w = loc["windows"][wk]
                        col.markdown(
                            f"""
                            <div class="rr-card" style="padding:14px;">
                              <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;flex-wrap:wrap;">
                                <span style="font-size:11px;font-weight:700;text-transform:uppercase;color:#475569;">{html.escape(w['localized_window_name'])}</span>
                                {status_pill_html(w['status'], w['localized_status'])}
                              </div>
                              <div style="font-weight:700;font-size:14px;margin-top:6px;">{html.escape(w['deadline_date'] or w['localized_status'])}</div>
                              <div style="font-size:12px;color:#64748B;margin-top:2px;">{html.escape(w['localized_explanation'])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    if loc["missing_conditions"]:
                        st.markdown("#### Follow-Up Questions")
                        for mc in loc["missing_conditions"]:
                            qc1, qc2, qc3 = st.columns([4, 1, 1])
                            qc1.write(mc["question"])
                            if qc2.button(mc["yes_label"], key=f"y_{mc['key']}", use_container_width=True):
                                st.session_state["confirmed_conds"][mc["key"]] = True
                                st.rerun()
                            if qc3.button(mc["no_label"], key=f"n_{mc['key']}", use_container_width=True):
                                st.session_state["confirmed_conds"][mc["key"]] = False
                                st.rerun()

                    for ex in loc["triggered_exclusions"]:
                        st.error(f"**{ex['clause_code']}**: {ex['localized_explanation']}\n\n*Original:* {ex['content']}")
                    for cf in loc["conflicts_detected"]:
                        st.warning(cf["localized_explanation"])

                    st.markdown("#### Source-Backed Policy Evidence")
                    ev1, ev2 = st.columns(2)
                    with ev1:
                        st.markdown("**General Permissions & Conditions**")
                        for h in raw_res["channels"]["general"] + raw_res["channels"]["conditions"]:
                            render_clause_card(serialize_clause(h["clause"], h["score"], h["channel"], h["method"], resp_gen, r_lang))
                    with ev2:
                        st.markdown("**Mandatory Exclusions & Alternatives**")
                        for h in raw_res["channels"]["exceptions"] + raw_res["channels"]["alternatives"]:
                            v = "exception" if h["channel"] == "exception" else "alternative"
                            render_clause_card(serialize_clause(h["clause"], h["score"], h["channel"], h["method"], resp_gen, r_lang), variant=v)

    # =========================================================
    # 3. MY PURCHASES
    # =========================================================
    elif page == "My Purchases":
        st.markdown(f"## {ui['My Purchases']}")
        search_txt = st.text_input("Search product, brand, seller, or invoice")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            q = db.query(Purchase)
            if not show_demo:
                q = q.filter(Purchase.is_demo.is_(False))
            rows = [
                p for p in q.order_by(Purchase.id.desc()).all()
                if not search_txt or search_txt.lower() in f"{p.product_name} {p.brand} {p.seller_name} {p.invoice_reference or ''}".lower()
            ]
            cols = st.columns(3)
            for idx, p in enumerate(rows):
                wins = deadline_svc.calculate_all_windows(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                with cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="rr-card">
                          <div style="font-size:11px;font-weight:700;color:#0F766E;text-transform:uppercase;">{html.escape(p.category)} • {'Demo' if p.is_demo else 'User'}</div>
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-top:4px;">
                            <div style="font-weight:700;font-size:15px;">{html.escape(p.product_name)}</div>
                            <div style="font-weight:800;font-size:15px;">₹{float(p.purchase_amount):,.0f}</div>
                          </div>
                          <div style="font-size:12px;color:#64748B;">{html.escape(p.brand)} • {html.escape(p.seller_name)}</div>
                          <div style="font-size:12px;color:#475569;margin-top:6px;">Delivered: {p.delivery_date or 'Not recorded'}<br/>Invoice: {html.escape(p.invoice_reference or '—')}</div>
                          <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;">
                            {status_pill_html(wins["replacement"].status)}
                            {status_pill_html(wins["warranty"].status)}
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # =========================================================
    # 4. ADD PURCHASE
    # =========================================================
    elif page == "Add Purchase":
        st.markdown(f"## {ui['Add Purchase']}")
        parser = InvoiceParserService()
        t_pdf, t_txt, t_man = st.tabs(["Digital PDF / TXT Invoice", "Paste Receipt Text", "Manual Entry"])
        extracted = st.session_state.get("extracted_invoice", {})

        with t_pdf:
            up = st.file_uploader("Upload digital .pdf or .txt invoice (no OCR AI used)", type=["pdf", "txt"])
            if up is not None:
                res = parser.parse_uploaded_file(up.name, up.read(), max_bytes=settings.max_upload_bytes)
                if res["status"] == "parsed":
                    st.success(res["message"])
                    extracted = res["extracted"]
                    st.session_state["extracted_invoice"] = extracted
                else:
                    st.warning(res["message"])
        with t_txt:
            raw_txt = st.text_area("Paste digital receipt text")
            if st.button("Extract to Preview"):
                extracted = parser.extract_fields_from_text(raw_txt)
                st.session_state["extracted_invoice"] = extracted
                st.success("Fields extracted below.")

        with st.form("add_purchase_form"):
            c1, c2 = st.columns(2)
            p_name = c1.text_input("Product Name *", value=extracted.get("product_name") or "")
            brand = c2.text_input("Brand *", value="Generic")
            cat = c1.selectbox("Category", ["Electronics", "Footwear", "Clothing", "Home appliances", "Furniture", "Accessories"])
            seller_name = c2.text_input("Seller Name *", value=extracted.get("seller_name") or "BazaarCart")
            amount = c1.number_input("Purchase Amount (INR) *", min_value=1.0, value=float(extracted.get("purchase_amount") or 1000.0))
            inv_ref = c2.text_input("Invoice Number", value=extracted.get("invoice_reference") or "")
            p_date = c1.date_input("Purchase Date", value=date.fromisoformat(extracted["purchase_date"]) if extracted.get("purchase_date") else date.today())
            d_date = c2.date_input("Delivery Date", value=date.today())
            rep_days = c1.number_input("Replacement Days", min_value=0, max_value=365, value=7)
            war_months = c2.number_input("Warranty Months", min_value=0, max_value=120, value=12)
            if st.form_submit_button("Confirm & Save Purchase", type="primary") and p_name.strip():
                with SessionLocal() as db:
                    s_obj = db.query(Seller).filter(Seller.name == seller_name).first()
                    if not s_obj:
                        s_obj = Seller(name=seller_name, seller_type="custom", pickup_available=True, is_demo=False)
                        db.add(s_obj)
                        db.flush()
                    prod = Product(name=p_name, brand=brand, category=cat, description=f"{brand} {p_name}", seller_id=s_obj.id, default_price=Decimal(str(amount)), replacement_duration_days=int(rep_days), warranty_duration_months=int(war_months), is_demo=False)
                    db.add(prod)
                    db.flush()
                    db.add(Purchase(product_id=prod.id, product_name=p_name, brand=brand, category=cat, seller_id=s_obj.id, seller_name=seller_name, purchase_amount=Decimal(str(amount)), purchase_date=p_date, delivery_date=d_date, invoice_reference=inv_ref or None, replacement_duration_days=int(rep_days), warranty_duration_months=int(war_months), warranty_start_date=d_date, is_demo=False))
                    db.commit()
                st.success(f"Saved {p_name} to SQLite!")

    # =========================================================
    # 5. POLICY EXPLORER
    # =========================================================
    elif page == "Policy Explorer":
        st.markdown(f"## {ui['Policy Explorer']}")
        with SessionLocal() as db:
            conflicts = PolicyComparisonService(db).detect_conflicts()
            if conflicts:
                with st.expander(f"⚠️ Detected Policy Conflicts ({len(conflicts)})", expanded=True):
                    for cf in conflicts:
                        st.warning(f"**{cf['seller_name']} ({cf['category']}):** {cf['detected_difference']} — `{cf['source_a']['clause_code']}` vs `{cf['source_b']['clause_code']}` (Precautionary: {cf['precautionary_shorter_window_days']}d)")

            st.subheader("Cross-Lingual Semantic Policy Search (Param 2)")
            sc1, sc2 = st.columns([3, 1])
            cl_q = sc1.text_input("Search policies in Hindi, Telugu, or English")
            target_l = sc2.selectbox("Target Language", ["All", "en", "hi", "te"])
            if cl_q.strip():
                if health["status"] != "ready":
                    st.warning("Add Param 2 Secrets in Streamlit Settings to enable live semantic policy search.")
                else:
                    qv = client.embed_query(redact_pii(cl_q))
                    cq = db.query(PolicyClause)
                    if target_l != "All":
                        cq = cq.filter(PolicyClause.language == target_l)
                    cmap = {c.id: c for c in cq.all()}
                    erows, mat = EmbeddingRepository(db).load_policy_vectors(clause_ids=list(cmap.keys()))
                    if erows:
                        sims = cosine_similarity_scores(qv, mat)
                        top = sorted(range(len(erows)), key=lambda i: float(sims[i]), reverse=True)[:6]
                        resp_gen = ResponseGeneratorService()
                        det_l = resolve_response_language(cl_q, lang_choice).response_language
                        for idx in top:
                            cl = cmap[erows[idx].clause_id]
                            render_clause_card(serialize_clause(cl, float(sims[idx]), clause_channel(cl), "param2_cross_lingual", resp_gen, det_l))

    # =========================================================
    # 6. COMPARE
    # =========================================================
    elif page == "Compare":
        st.markdown(f"## {ui['Compare']} — Compare Before Buying")
        pq = st.selectbox("Select Product", ["EchoBuds S", "StridePro Cushion Running Shoes", "SuryaWash Front-Load Washing Machine 7kg", "VoltMax 65W GaN Charger"])
        with SessionLocal() as db:
            offers = PolicyComparisonService(db).compare_sellers_for_product(pq)["offers"]
            cols = st.columns(max(1, len(offers)))
            for col, o in zip(cols, offers):
                with col:
                    st.markdown(
                        f"""
                        <div class="rr-card">
                          <div style="font-size:11px;font-weight:700;color:#0F766E;text-transform:uppercase;">{html.escape(o["seller_type"])}</div>
                          <div style="font-weight:700;font-size:16px;">{html.escape(o["seller_name"])}</div>
                          <div style="font-weight:800;font-size:20px;margin:6px 0;">₹{o["price_inr"]:,.0f}</div>
                          <div style="font-size:12px;color:#475569;line-height:1.7;">
                            Return: <strong>{'Missing' if o['return_duration_days'] is None else str(o['return_duration_days']) + 'd'}</strong><br/>
                            Replace: <strong>{'Missing' if o['replacement_duration_days'] is None else str(o['replacement_duration_days']) + 'd'}</strong><br/>
                            Warranty: <strong>{'Missing' if o['warranty_duration_months'] is None else str(o['warranty_duration_months']) + 'm'}</strong><br/>
                            Pickup: <strong>{'Available' if o['pickup_available'] else 'Drop-off / Tech'}</strong>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # =========================================================
    # 7. WARRANTY VAULT
    # =========================================================
    elif page == "Warranty Vault":
        st.markdown(f"## {ui['Warranty Vault']}")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            w_list = []
            for p in db.query(Purchase).order_by(Purchase.id.asc()).all():
                w = deadline_svc.calculate_warranty_window(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                w_list.append({"Product": p.product_name, "Seller": p.seller_name, "Provider": p.warranty_provider, "Start": w.start_date.isoformat() if w.start_date else "—", "Expiry": w.deadline_date.isoformat() if w.deadline_date else "—", "Days Left": w.days_remaining, "Status": w.status})
            st.dataframe(w_list, use_container_width=True, hide_index=True)

    # =========================================================
    # 8. REMINDERS
    # =========================================================
    elif page == "Reminders":
        st.markdown(f"## {ui['Reminders']}")
        with SessionLocal() as db:
            for r in db.query(Reminder).order_by(Reminder.due_date.asc()).limit(15).all():
                c1, c2 = st.columns([4, 1])
                c1.write(f"**{r.title}** (`{r.reminder_type}`) — Due `{r.due_date}`")
                ics = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "BEGIN:VEVENT", f"UID:rr-{r.id}@returnradar", f"DTSTART;VALUE=DATE:{r.due_date.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{(r.due_date + timedelta(days=1)).strftime('%Y%m%d')}", f"SUMMARY:{r.title}", "END:VEVENT", "END:VCALENDAR"])
                c2.download_button("Export .ICS", data=ics, file_name=f"reminder-{r.id}.ics", mime="text/calendar", key=f"ics_{r.id}")

    # =========================================================
    # 9. EVALUATION
    # =========================================================
    elif page == "Evaluation":
        st.markdown(f"## {ui['Evaluation']}")
        eval_file = ROOT_DIR / "evaluation_results.json"
        if eval_file.exists():
            payload = json.loads(eval_file.read_text(encoding="utf-8"))
            st.subheader(f"End-to-End Multilingual Benchmark ({payload.get('total_queries_in_split', 0)} Test Queries)")
            st.dataframe([{"Mode": b["mode"], "Status": b["status"], **b["metrics"]} for b in payload.get("benchmarks", [])], use_container_width=True, hide_index=True)
            p2cl = (payload.get("cross_lingual_retrieval") or {}).get("param2_cross_lingual", {})
            if p2cl.get("status") == "completed":
                st.subheader("5-Direction Cross-Lingual Policy Retrieval (40 Queries)")
                st.dataframe([{"Direction": "OVERALL", **p2cl["overall"]}] + [{"Direction": d, **v} for d, v in p2cl.get("by_direction", {}).items()], use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
