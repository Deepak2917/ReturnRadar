"""ReturnRadar — Streamlit Entrypoint for One-Click Cloud Deployment.

Reuses the existing FastAPI/SQLAlchemy backend services directly without
duplicating business logic or introducing any unauthorized AI models.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Bridge Streamlit Cloud Secrets into server-side environment variables
# before importing app.config. Never print or expose secret values.
try:
    for _k in ("PARAM_API_KEY", "PARAM_API_URL", "PARAM_MODEL_ID", "APP_TIMEZONE", "APP_ENV", "DEMO_REFERENCE_DATE"):
        if _k in st.secrets and not os.environ.get(_k):
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models import PolicyClause, Product, Purchase, Reminder, Seller
from app.repositories.embedding_repository import EmbeddingRepository, clause_channel, cosine_similarity_scores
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

SOURCE_LANG_BADGES = {"en": "English", "hi": "हिन्दी (Hindi)", "te": "తెలుగు (Telugu)"}
STATUS_ICONS = {
    "window_open": "🟢",
    "potentially_applicable": "🟢",
    "closing_today": "🟡",
    "conflicting_information": "🟠",
    "missing_information": "⚪",
    "requires_review": "🟠",
    "expired": "🔴",
    "excluded_by_confirmed_condition": "🔴",
    "unavailable": "⚫",
}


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


def render_clause_card(clause_dict: dict, variant: str = "default") -> None:
    lang_badge = SOURCE_LANG_BADGES.get(clause_dict.get("language", "en"), "English")
    header = f"**{clause_dict['section_title']}** (`{clause_dict['clause_code']}`)"
    with st.container(border=True):
        st.markdown(header)
        if clause_dict.get("localized_summary") and clause_dict["localized_summary"] != clause_dict["content"]:
            st.write(clause_dict["localized_summary"])
            st.caption(f"Original ({lang_badge}): {clause_dict['content']}")
        else:
            st.write(clause_dict["content"])
        st.caption(
            f"Source Language: {lang_badge} • {clause_dict.get('document_title', '')} "
            f"({clause_dict.get('policy_version', '')}) • Page {clause_dict.get('source_page', 1)} • "
            f"Seller: {clause_dict.get('seller_name', '')}"
        )


def serialize_clause(clause: PolicyClause, score: float, channel: str, method: str, resp_gen: ResponseGeneratorService, lang: str) -> dict:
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


def main() -> None:
    bootstrap_app()
    settings = get_settings()
    client = Param2EmbeddingClient(settings=settings)
    health = client.health_check()

    with SessionLocal() as db:
        repo = EmbeddingRepository(db)
        emb_counts = repo.embedding_counts()
        pref = ensure_preferences(db)
        default_lang = pref.preferred_language if pref.preferred_language in {"auto", "en", "hi", "te"} else "auto"

    # Sidebar Navigation & Controls
    st.sidebar.title("🛡️ ReturnRadar")
    st.sidebar.caption("Know your options. Protect every purchase.")

    if health["status"] == "ready":
        st.sidebar.success(f"Param 2 Live Ready ({emb_counts['products']}P / {emb_counts['policies']}C indexed)")
        if emb_counts["products"] == 0 or emb_counts["policies"] < 191:
            if st.sidebar.button("Sync Param 2 Embeddings", use_container_width=True):
                with st.spinner("Indexing products, policies, and issue exemplars with Param 2..."):
                    with SessionLocal() as db:
                        r = EmbeddingRepository(db)
                        r.sync_product_embeddings(client, settings.param_model_id)
                        r.sync_policy_embeddings(client, settings.param_model_id)
                        r.sync_issue_exemplars(client, settings.param_model_id)
                st.rerun()
    else:
        st.sidebar.warning(f"Param 2: {health['status']}")

    lang_choice = st.sidebar.selectbox(
        "Response Language",
        options=["auto", "en", "te", "hi"],
        index=["auto", "en", "te", "hi"].index(default_lang),
        format_func=lambda x: {
            "auto": "Auto-detect (Query Language)",
            "en": "English",
            "te": "తెలుగు (Telugu)",
            "hi": "हिन्दी (Hindi)",
        }[x],
    )
    show_demo = st.sidebar.checkbox("Show Demo Data", value=True)
    use_demo_date = st.sidebar.checkbox("Use 16 Dec 2026 Demo Date", value=True)

    page = st.sidebar.radio(
        "Navigation",
        [
            "Ask ReturnRadar",
            "Dashboard",
            "My Purchases",
            "Add Purchase",
            "Policy Explorer & Conflicts",
            "Compare Before Buying",
            "Warranty Vault",
            "Reminders",
            "Evaluation",
        ],
    )

    # =========================================================
    # 1. ASK RETURNRADAR
    # =========================================================
    if page == "Ask ReturnRadar":
        st.title("Ask ReturnRadar in Any Indian Language")
        st.caption(
            "Powered exclusively by BharatGen Param 2 Embedding + deterministic eligibility & deadline rules."
        )

        samples = {
            "Hindi (Defect)": "मेरे ईयरबड्स की बाईं तरफ से आवाज़ नहीं आ रही है। क्या मैं इन्हें बदल सकता हूँ?",
            "Telugu (Defect)": "నా ఇయర్‌బడ్స్‌లో ఒక వైపు పనిచేయడం లేదు. రీప్లేస్‌మెంట్ వస్తుందా?",
            "English (Preference)": "I opened my earbuds but I do not like the sound quality.",
            "Mixed (Hinglish)": "Mera EchoBuds S left side kaam nahi kar raha, replacement milega kya?",
            "Washing Machine (Warranty)": "My washing machine stopped working after three months.",
        }

        if "ask_query" not in st.session_state:
            st.session_state["ask_query"] = ""
        if "confirmed_conds" not in st.session_state:
            st.session_state["confirmed_conds"] = {}
        if "selected_pid" not in st.session_state:
            st.session_state["selected_pid"] = None

        cols = st.columns(len(samples))
        for col, (lbl, txt) in zip(cols, samples.items()):
            if col.button(lbl, use_container_width=True):
                st.session_state["ask_query"] = txt
                st.session_state["confirmed_conds"] = {}
                st.session_state["selected_pid"] = None

        mode = st.selectbox(
            "Retrieval Mode",
            ["param2_exception_aware", "param2_semantic", "keyword_baseline"],
            format_func=lambda m: {
                "param2_exception_aware": "Param 2 + Exception-Aware (Primary)",
                "param2_semantic": "Param 2 Semantic Only",
                "keyword_baseline": "Deterministic Keyword Baseline",
            }[m],
        )

        with st.form("ask_form"):
            q_input = st.text_input(
                "Describe your product issue",
                value=st.session_state["ask_query"],
                placeholder="e.g., నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు or मेरे ईयरबड्स...",
            )
            submitted = st.form_submit_button("Check Protection & Policies", type="primary")
            if submitted:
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

                st.caption(
                    f"Response language: **{SOURCE_LANG_BADGES[r_lang]}** ({lang_info.language_source.replace('_', ' ')})"
                )

                if raw_res["status"] != "ok":
                    st.warning(raw_res.get("message") or resp_gen.get_localized_system_message("no_match", r_lang))
                else:
                    cands = raw_res["candidate_purchases"]
                    if len(cands) > 1:
                        labels = {c["purchase"].id: f"{c['purchase'].product_name} ({c['purchase'].seller_name} • ₹{float(c['purchase'].purchase_amount):,.0f})" for c in cands}
                        chosen_id = st.selectbox(
                            "Matching purchases found — switch if needed:",
                            options=list(labels.keys()),
                            format_func=lambda pid: labels[pid],
                            index=0,
                        )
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

                    icon = STATUS_ICONS.get(loc["overall_status"], "")
                    st.subheader(f"{sel_p.product_name} — {icon} {loc['localized_overall_status']}")
                    st.caption(f"{sel_p.seller_name} • Delivered: {sel_p.delivery_date or 'N/A'} • ₹{float(sel_p.purchase_amount):,.2f}")

                    st.info(f"**{loc['answer_summary']}**\n\n{loc['recommendation_text']}")

                    w_cols = st.columns(3)
                    for col, wk in zip(w_cols, ("return", "replacement", "warranty")):
                        w = loc["windows"][wk]
                        with col:
                            with st.container(border=True):
                                st.markdown(f"**{w['localized_window_name']}** — {STATUS_ICONS.get(w['status'], '')} {w['localized_status']}")
                                st.write(w["deadline_date"] or "—")
                                st.caption(w["localized_explanation"])

                    if loc["missing_conditions"]:
                        st.markdown("#### Follow-Up Questions")
                        for mc in loc["missing_conditions"]:
                            qcol1, qcol2, qcol3 = st.columns([4, 1, 1])
                            qcol1.write(mc["question"])
                            if qcol2.button(mc["yes_label"], key=f"yes_{mc['key']}", use_container_width=True):
                                st.session_state["confirmed_conds"][mc["key"]] = True
                                st.rerun()
                            if qcol3.button(mc["no_label"], key=f"no_{mc['key']}", use_container_width=True):
                                st.session_state["confirmed_conds"][mc["key"]] = False
                                st.rerun()

                    if loc["triggered_exclusions"]:
                        for ex in loc["triggered_exclusions"]:
                            st.error(f"**{ex['clause_code']}**: {ex['localized_explanation']}\n\n*Original:* {ex['content']}")

                    if loc["conflicts_detected"]:
                        for cf in loc["conflicts_detected"]:
                            st.warning(cf["localized_explanation"])

                    st.markdown("#### Original Policy Evidence (4 Retrieval Channels)")
                    ev1, ev2 = st.columns(2)
                    with ev1:
                        st.markdown("**General Permissions & Conditions**")
                        for h in raw_res["channels"]["general"] + raw_res["channels"]["conditions"]:
                            render_clause_card(serialize_clause(h["clause"], h["score"], h["channel"], h["method"], resp_gen, r_lang))
                    with ev2:
                        st.markdown("**Mandatory Exceptions & Alternative Support**")
                        for h in raw_res["channels"]["exceptions"] + raw_res["channels"]["alternatives"]:
                            render_clause_card(serialize_clause(h["clause"], h["score"], h["channel"], h["method"], resp_gen, r_lang))

    # =========================================================
    # 2. DASHBOARD
    # =========================================================
    elif page == "Dashboard":
        st.title("Purchase Protection Dashboard")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            q = db.query(Purchase)
            if not show_demo:
                q = q.filter(Purchase.is_demo.is_(False))
            purchases = q.order_by(Purchase.purchase_date.desc()).all()

            total_val = sum(float(p.purchase_amount) for p in purchases)
            act_ret = act_rep = act_war = exp_cnt = 0
            upcoming = []
            cat_vals: dict[str, float] = {}
            for p in purchases:
                cat_vals[p.category] = cat_vals.get(p.category, 0.0) + float(p.purchase_amount)
                wins = deadline_svc.calculate_all_windows(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                if wins["return"].status in {"window_open", "closing_today"}:
                    act_ret += 1
                if wins["replacement"].status in {"window_open", "closing_today"}:
                    act_rep += 1
                if wins["warranty"].status in {"window_open", "closing_today"}:
                    act_war += 1
                for wn, w in wins.items():
                    if w.status in {"window_open", "closing_today"} and w.days_remaining is not None and w.days_remaining <= 15:
                        exp_cnt += 1
                        upcoming.append({"Product": p.product_name, "Seller": p.seller_name, "Window": wn, "Due Date": w.deadline_date.isoformat() if w.deadline_date else "", "Days Left": w.days_remaining})

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Purchases", len(purchases))
            c2.metric("Recorded Value", f"₹{total_val:,.0f}")
            c3.metric("Active Return / Replace", f"{act_ret} / {act_rep}")
            c4.metric("Active Warranties", act_war)

            st.subheader("Upcoming Deadlines")
            if upcoming:
                upcoming.sort(key=lambda r: r["Days Left"])
                st.dataframe(upcoming[:12], use_container_width=True, hide_index=True)
            if cat_vals:
                st.subheader("Recorded Value by Category (INR)")
                st.bar_chart(cat_vals)

    # =========================================================
    # 3. MY PURCHASES
    # =========================================================
    elif page == "My Purchases":
        st.title("My Purchases")
        search_txt = st.text_input("Search product, brand, seller, or invoice")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            q = db.query(Purchase)
            if not show_demo:
                q = q.filter(Purchase.is_demo.is_(False))
            rows = q.order_by(Purchase.id.desc()).all()
            table_rows = []
            for p in rows:
                if search_txt and search_txt.lower() not in f"{p.product_name} {p.brand} {p.seller_name} {p.invoice_reference or ''}".lower():
                    continue
                wins = deadline_svc.calculate_all_windows(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                table_rows.append(
                    {
                        "ID": p.id,
                        "Product": p.product_name,
                        "Category": p.category,
                        "Seller": p.seller_name,
                        "Amount (INR)": float(p.purchase_amount),
                        "Delivered": p.delivery_date.isoformat() if p.delivery_date else "—",
                        "Replacement": wins["replacement"].status,
                        "Warranty": wins["warranty"].status,
                    }
                )
            st.dataframe(table_rows, use_container_width=True, hide_index=True)

    # =========================================================
    # 4. ADD PURCHASE
    # =========================================================
    elif page == "Add Purchase":
        st.title("Add Purchase & Digital Invoice Extraction")
        parser = InvoiceParserService()
        tab_pdf, tab_text, tab_manual = st.tabs(["Digital PDF / TXT Upload", "Paste Receipt Text", "Manual Entry"])
        extracted = st.session_state.get("extracted_invoice", {})

        with tab_pdf:
            up = st.file_uploader("Upload digital .pdf or .txt invoice (no OCR AI used)", type=["pdf", "txt"])
            if up is not None:
                res = parser.parse_uploaded_file(up.name, up.read(), max_bytes=settings.max_upload_bytes)
                if res["status"] == "parsed":
                    st.success(res["message"])
                    extracted = res["extracted"]
                    st.session_state["extracted_invoice"] = extracted
                else:
                    st.warning(res["message"])

        with tab_text:
            raw_txt = st.text_area("Paste receipt text")
            if st.button("Extract Fields"):
                extracted = parser.extract_fields_from_text(raw_txt)
                st.session_state["extracted_invoice"] = extracted
                st.success("Fields extracted into preview below.")

        with st.form("add_purchase_form"):
            p_name = st.text_input("Product Name *", value=extracted.get("product_name") or "")
            brand = st.text_input("Brand *", value="Generic")
            cat = st.selectbox("Category", ["Electronics", "Footwear", "Clothing", "Home appliances", "Furniture", "Accessories"])
            seller_name = st.text_input("Seller Name *", value=extracted.get("seller_name") or "BazaarCart")
            amount = st.number_input("Purchase Amount (INR) *", min_value=1.0, value=float(extracted.get("purchase_amount") or 1000.0))
            p_date = st.date_input("Purchase Date", value=date.fromisoformat(extracted["purchase_date"]) if extracted.get("purchase_date") else date.today())
            d_date = st.date_input("Delivery Date", value=date.today())
            inv_ref = st.text_input("Invoice Reference", value=extracted.get("invoice_reference") or "")
            rep_days = st.number_input("Replacement Days", min_value=0, max_value=365, value=7)
            war_months = st.number_input("Warranty Months", min_value=0, max_value=120, value=12)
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
                st.success(f"Saved {p_name} to persistent SQLite database!")

    # =========================================================
    # 5. POLICY EXPLORER & CONFLICTS
    # =========================================================
    elif page == "Policy Explorer & Conflicts":
        st.title("Policy Explorer & Conflict Detection")
        with SessionLocal() as db:
            comp_svc = PolicyComparisonService(db)
            conflicts = comp_svc.detect_conflicts()
            if conflicts:
                with st.expander(f"Detected Policy Conflicts ({len(conflicts)})", expanded=True):
                    for cf in conflicts:
                        st.warning(f"**{cf['seller_name']} ({cf['category']}):** {cf['detected_difference']} — `{cf['source_a']['clause_code']}` vs `{cf['source_b']['clause_code']}` (Precautionary: {cf['precautionary_shorter_window_days']}d)")

            st.subheader("Cross-Lingual Param 2 Policy Search")
            cl_q = st.text_input("Query policies in English, Hindi, or Telugu")
            target_l = st.selectbox("Target Policy Language", ["All", "en", "hi", "te"])
            if cl_q.strip():
                if health["status"] != "ready":
                    st.warning(health["reason"])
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
    # 6. COMPARE BEFORE BUYING
    # =========================================================
    elif page == "Compare Before Buying":
        st.title("Compare Purchase Protection Across Sellers")
        pq = st.selectbox("Select Product", ["EchoBuds S", "StridePro Cushion Running Shoes", "SuryaWash Front-Load Washing Machine 7kg", "VoltMax 65W GaN Charger"])
        with SessionLocal() as db:
            res = PolicyComparisonService(db).compare_sellers_for_product(pq)
            st.dataframe(res["offers"], use_container_width=True, hide_index=True)

    # =========================================================
    # 7. WARRANTY VAULT
    # =========================================================
    elif page == "Warranty Vault":
        st.title("Warranty Vault")
        deadline_svc = DeadlineService(settings.app_timezone)
        with SessionLocal() as db:
            rows = db.query(Purchase).order_by(Purchase.id.asc()).all()
            w_list = []
            for p in rows:
                w = deadline_svc.calculate_warranty_window(p, effective_ref_date(settings, p.is_demo, use_demo_date))
                w_list.append({"Product": p.product_name, "Seller": p.seller_name, "Provider": p.warranty_provider, "Start": w.start_date.isoformat() if w.start_date else "—", "Expiry": w.deadline_date.isoformat() if w.deadline_date else "—", "Days Left": w.days_remaining, "Status": w.status})
            st.dataframe(w_list, use_container_width=True, hide_index=True)

    # =========================================================
    # 8. REMINDERS
    # =========================================================
    elif page == "Reminders":
        st.title("Protection Reminders & ICS Export")
        with SessionLocal() as db:
            rems = db.query(Reminder).order_by(Reminder.due_date.asc()).all()
            for r in rems[:15]:
                c1, c2 = st.columns([4, 1])
                c1.write(f"**{r.title}** ({r.reminder_type}) — Due `{r.due_date}`")
                ics = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "BEGIN:VEVENT", f"UID:rr-{r.id}@returnradar", f"DTSTART;VALUE=DATE:{r.due_date.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{(r.due_date + timedelta(days=1)).strftime('%Y%m%d')}", f"SUMMARY:{r.title}", "END:VEVENT", "END:VCALENDAR"])
                c2.download_button("Export .ICS", data=ics, file_name=f"reminder-{r.id}.ics", mime="text/calendar", key=f"ics_{r.id}")

    # =========================================================
    # 9. EVALUATION
    # =========================================================
    elif page == "Evaluation":
        st.title("Measured Benchmark Evaluation (BharatGen Param 2)")
        eval_file = ROOT_DIR / "evaluation_results.json"
        if eval_file.exists():
            payload = json.loads(eval_file.read_text(encoding="utf-8"))
            st.subheader(f"End-to-End Multilingual Benchmark ({payload.get('total_queries_in_split', 0)} Test Queries)")
            rows = [{"Mode": b["mode"], "Status": b["status"], **b["metrics"]} for b in payload.get("benchmarks", [])]
            st.dataframe(rows, use_container_width=True, hide_index=True)
            cl = payload.get("cross_lingual_retrieval", {})
            p2cl = cl.get("param2_cross_lingual", {})
            if p2cl.get("status") == "completed":
                st.subheader("5-Direction Cross-Lingual Policy Retrieval (40 Queries)")
                dir_rows = [{"Direction": "OVERALL", **p2cl["overall"]}] + [{"Direction": d, **v} for d, v in p2cl.get("by_direction", {}).items()]
                st.dataframe(dir_rows, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
