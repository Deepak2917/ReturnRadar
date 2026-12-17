"""Deterministic multilingual response and explanation generator for ReturnRadar.

Generates natural consumer-facing answers, follow-up questions, recommendations,
policy conflict explanations, exclusion alerts, and window summaries in the
resolved user language ('en', 'hi', or 'te') while keeping underlying policy
evaluation deterministic and preserving dates, prices, product names, seller
names, and verbatim policy evidence.
"""

from __future__ import annotations

from typing import Any

from app.models import Purchase
from app.services.eligibility_engine import EligibilityAssessment
from app.services.language_service import LanguageCode

_STATUS_LABELS: dict[LanguageCode, dict[str, str]] = {
    "en": {
        "window_open": "Window Open",
        "closing_today": "Closing Today",
        "expired": "Expired",
        "unavailable": "Unavailable",
        "missing_information": "Missing Information",
        "potentially_applicable": "Potentially Applicable",
        "excluded_by_confirmed_condition": "Excluded by Confirmed Condition",
        "conflicting_information": "Conflicting Policies Found",
        "requires_review": "Requires Review",
    },
    "hi": {
        "window_open": "समय सीमा खुली है",
        "closing_today": "आज अंतिम दिन है",
        "expired": "समय सीमा समाप्त",
        "unavailable": "उपलब्ध नहीं",
        "missing_information": "जानकारी अधूरी है",
        "potentially_applicable": "लागू हो सकता है",
        "excluded_by_confirmed_condition": "पुष्ट स्थिति के कारण अपवर्जित",
        "conflicting_information": "नीतियों में अंतर मिला",
        "requires_review": "समीक्षा आवश्यक",
    },
    "te": {
        "window_open": "గడువు అందుబాటులో ఉంది",
        "closing_today": "ఈ రోజే చివరి తేదీ",
        "expired": "గడువు ముగిసింది",
        "unavailable": "అందుబాటులో లేదు",
        "missing_information": "సమాచారం అసంపూర్తిగా ఉంది",
        "potentially_applicable": "వర్తించే అవకాశం ఉంది",
        "excluded_by_confirmed_condition": "నిర్ధారిత నిబంధన ప్రకారం మినహాయించబడింది",
        "conflicting_information": "పాలసీలలో తేడాలు ఉన్నాయి",
        "requires_review": "సమీక్ష అవసరం",
    },
}

_ISSUE_LABELS: dict[LanguageCode, dict[str, str]] = {
    "en": {
        "functional_defect": "Functional / hardware defect",
        "preference_dissatisfaction": "Preference / sound or style dissatisfaction",
        "opened_item_return": "Opened item return",
        "size_mismatch": "Size or fit mismatch",
        "wrong_item": "Wrong item, colour, or variant delivered",
        "missing_accessories": "Missing accessories or box contents",
        "accidental_damage": "Accidental or liquid damage",
        "unknown": "General support inquiry",
        "unrelated_or_unknown": "Unrelated or unrecognized query",
    },
    "hi": {
        "functional_defect": "उत्पाद में खराबी (फंक्शनल डिफेक्ट)",
        "preference_dissatisfaction": "पसंद या गुणवत्ता से असंतोष",
        "opened_item_return": "खोले गए उत्पाद की वापसी",
        "size_mismatch": "साइज या फिटिंग की समस्या",
        "wrong_item": "गलत सामान, रंग या मॉडल की डिलीवरी",
        "missing_accessories": "बॉक्स में एक्सेसरीज़ या पार्ट्स गायब",
        "accidental_damage": "आकस्मिक या तरल क्षति",
        "unknown": "सामान्य सहायता पूछताछ",
        "unrelated_or_unknown": "असंबंधित या अस्पष्ट प्रश्न",
    },
    "te": {
        "functional_defect": "ఉత్పత్తి పనిచేయకపోవడం (ఫంక్షనల్ లోపం)",
        "preference_dissatisfaction": "నాణ్యత లేదా అభిరుచి అసంతృప్తి",
        "opened_item_return": "తెరిచిన వస్తువు వాపసు",
        "size_mismatch": "సైజు లేదా ఫిటింగ్ సరిపోకపోవడం",
        "wrong_item": "తప్పు వస్తువు, రంగు లేదా మోడల్ రావడం",
        "missing_accessories": "బాక్స్‌లో కేబుల్ లేదా అనుబంధాలు లేకపోవడం",
        "accidental_damage": "ప్రమాదవశాత్తు లేదా నీటి నష్టం",
        "unknown": "సాధారణ సహాయ విచారణ",
        "unrelated_or_unknown": "సంబంధం లేని లేదా అస్పష్టమైన ప్రశ్న",
    },
}

_ROUTE_LABELS: dict[LanguageCode, dict[str, str]] = {
    "en": {
        "replacement": "replacement",
        "return_refund": "return / refund",
        "size_exchange_or_return": "size exchange / return",
        "manufacturer_warranty": "manufacturer warranty service",
        "paid_authorized_service": "authorized paid repair",
        "support_review": "seller support review",
    },
    "hi": {
        "replacement": "रिप्लेसमेंट",
        "return_refund": "रिटर्न और रिफंड",
        "size_exchange_or_return": "साइज एक्सचेंज या रिटर्न",
        "manufacturer_warranty": "निर्माता वारंटी सेवा",
        "paid_authorized_service": "अधिकृत पेड रिपेयर",
        "support_review": "विक्रेता सहायता समीक्षा",
    },
    "te": {
        "replacement": "రీప్లేస్‌మెంట్",
        "return_refund": "రిటర్న్ / రీఫండ్",
        "size_exchange_or_return": "సైజు మార్పు లేదా రిటర్న్",
        "manufacturer_warranty": "తయారీదారు వారంటీ సేవ",
        "paid_authorized_service": "అధికారిక పెయిడ్ రిపేర్",
        "support_review": "విక్రేత సహాయ సమీక్ష",
    },
}

_WINDOW_NAMES: dict[LanguageCode, dict[str, str]] = {
    "en": {"return": "Return", "replacement": "Replacement", "warranty": "Warranty"},
    "hi": {"return": "रिटर्न", "replacement": "रिप्लेसमेंट", "warranty": "वारंटी"},
    "te": {"return": "రిటర్న్", "replacement": "రీప్లేస్‌మెంట్", "warranty": "వారంటీ"},
}

_YES_NO: dict[LanguageCode, tuple[str, str]] = {
    "en": ("Yes", "No"),
    "hi": ("हाँ", "नहीं"),
    "te": ("అవును", "కాదు"),
}

_DISCLAIMERS: dict[LanguageCode, str] = {
    "en": "Policy assessment is deterministic and evidence-backed based on recorded clauses and your confirmed facts. Final claim approval rests with the seller or manufacturer.",
    "hi": "यह मूल्यांकन दर्ज नीति नियमों और आपके द्वारा पुष्ट तथ्यों पर आधारित है। अंतिम क्लेम की स्वीकृति विक्रेता या निर्माता के अधीन होती है।",
    "te": "ఈ అంచనా నమోదైన పాలసీ నిబంధనలు మరియు మీరు నిర్ధారించిన వాస్తవాలపై ఆధారపడి ఉంటుంది. తుది క్లెయిమ్ ఆమోదం విక్రేత లేదా తయారీదారుపై ఆధారపడి ఉంటుంది.",
}


def _primary_window_for_route(windows: dict[str, dict[str, Any]], route: str) -> dict[str, Any]:
    if route == "return_refund":
        return windows["return"]
    if route == "size_exchange_or_return":
        return windows["return"] if windows["return"]["status"] != "unavailable" else windows["replacement"]
    if route == "manufacturer_warranty":
        return windows["warranty"]
    return windows["replacement"] if windows["replacement"]["status"] not in {"unavailable", "missing_information"} else windows["return"]


class ResponseGeneratorService:
    """Generates localized consumer responses, follow-ups, and policy explanations."""

    def get_localized_system_message(self, key: str, lang: LanguageCode, detail: str | None = None) -> str:
        messages: dict[str, dict[LanguageCode, str]] = {
            "no_match": {
                "en": "No recorded purchase or policy clause matched your query with sufficient relevance.",
                "hi": "आपके प्रश्न से संबंधित कोई दर्ज खरीदारी या पॉलिसी नियम पर्याप्त रूप से मेल नहीं खाया।",
                "te": "మీ ప్రశ్నకు సరిపోయే కొనుగోలు లేదా పాలసీ నిబంధన ఏదీ కనుగొనబడలేదు.",
            },
            "live_api_unavailable": {
                "en": f"Live BharatGen Param 2 Embedding API is unavailable ({detail or 'check credentials/spec'}).",
                "hi": f"लाइव भारतजेन परम 2 एम्बेडिंग API उपलब्ध नहीं है ({detail or 'क्रेडेंशियल/स्पेक जांचें'})।",
                "te": f"లైవ్ భారత్‌జెన్ పరమ్ 2 ఎంబెడింగ్ API అందుబాటులో లేదు ({detail or 'క్రెడెన్షియల్స్ తనిఖీ చేయండి'}).",
            },
            "ambiguous_products": {
                "en": "Multiple similar purchases matched your query. Please select the exact item below.",
                "hi": "आपके प्रश्न से मिलते-जुलते कई उत्पाद मिले हैं। कृपया नीचे सही उत्पाद चुनें।",
                "te": "మీ ప్రశ్నకు సరిపోయే అనేక ఉత్పత్తులు ఉన్నాయి. దయచేసి క్రింద సరైన వస్తువును ఎంచుకోండి.",
            },
            "candidate_matches": {
                "en": "Matching purchases found — switch item if needed",
                "hi": "मिलते-जुलते उत्पाद — आवश्यकतानुसार चुनें",
                "te": "సరిపోలిన కొనుగోళ్లు — అవసరమైతే మార్చుకోండి",
            },
        }
        return messages.get(key, {}).get(lang, messages.get(key, {}).get("en", ""))

    def localize_missing_conditions(
        self,
        missing_conditions: list[dict[str, Any]],
        lang: LanguageCode,
    ) -> list[dict[str, Any]]:
        yes_label, no_label = _YES_NO[lang]
        localized: list[dict[str, Any]] = []
        for mc in missing_conditions:
            q_text = mc.get(f"question_{lang}") or mc.get("question_en", "")
            localized.append(
                {
                    **mc,
                    "question": q_text,
                    "yes_label": yes_label,
                    "no_label": no_label,
                }
            )
        return localized

    def localize_windows(
        self,
        windows: dict[str, dict[str, Any]],
        lang: LanguageCode,
    ) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for w_key, w in windows.items():
            w_name = _WINDOW_NAMES[lang][w_key]
            st = w["status"]
            st_label = _STATUS_LABELS[lang].get(st, st)
            deadline = w.get("deadline_date")
            rem = w.get("days_remaining")

            if st == "window_open" and deadline is not None and rem is not None:
                if lang == "hi":
                    exp = f"{w_name} विंडो {deadline} तक खुली है ({rem} दिन शेष)।"
                elif lang == "te":
                    exp = f"{w_name} గడువు {deadline} వరకు తెరిచి ఉంది ({rem} రోజులు మిగిలి ఉన్నాయి)."
                else:
                    exp = f"{w_name} window is open until {deadline} ({rem} days remaining)."
            elif st == "closing_today" and deadline is not None:
                if lang == "hi":
                    exp = f"{w_name} विंडो आज ({deadline}) समाप्त हो रही है।"
                elif lang == "te":
                    exp = f"{w_name} గడువు ఈ రోజే ({deadline}) ముగుస్తుంది."
                else:
                    exp = f"{w_name} window closes today ({deadline})."
            elif st == "expired" and deadline is not None and rem is not None:
                ago = abs(rem)
                if lang == "hi":
                    exp = f"{w_name} विंडो {deadline} को समाप्त हो चुकी है ({ago} दिन पहले)।"
                elif lang == "te":
                    exp = f"{w_name} గడువు {deadline} నాడే ముగిసింది ({ago} రోజుల క్రితం)."
                else:
                    exp = f"{w_name} window expired on {deadline} ({ago} days ago)."
            elif st == "unavailable":
                if lang == "hi":
                    exp = f"विक्रेता नीति के अनुसार इस उत्पाद के लिए {w_name} उपलब्ध नहीं है।"
                elif lang == "te":
                    exp = f"విక్రేత పాలసీ ప్రకారం ఈ ఉత్పత్తికి {w_name} అందుబాటులో లేదు."
                else:
                    exp = f"Seller policy does not offer a {w_name.lower()} window for this item."
            else:
                missing_fields = ", ".join(w.get("missing_fields") or [])
                if lang == "hi":
                    exp = f"{w_name} की समय सीमा गणना के लिए आवश्यक जानकारी दर्ज नहीं है ({missing_fields or 'अवधि/तिथि'})।"
                elif lang == "te":
                    exp = f"{w_name} గడువు లెక్కించడానికి అవసరమైన వివరాలు లేవు ({missing_fields or 'వ్యవధి/తేదీ'})."
                else:
                    exp = w.get("notes") or f"Missing policy duration or dates for {w_name.lower()} calculation."

            out[w_key] = {
                **w,
                "localized_window_name": w_name,
                "localized_status": st_label,
                "localized_explanation": exp,
            }
        return out

    def localize_conflicts(
        self,
        conflicts: list[dict[str, Any]],
        precautionary_deadline: str | None,
        lang: LanguageCode,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for cf in conflicts:
            sa = cf["source_a"]
            sb = cf["source_b"]
            a_val = f"{sa.get('duration_value')} {sa.get('duration_unit') or ''}".strip()
            b_val = f"{sb.get('duration_value')} {sb.get('duration_unit') or ''}".strip()
            prec_days = cf.get("precautionary_shorter_window_days")

            if lang == "hi":
                msg = (
                    f"{cf['seller_name']} की {cf['category']} नीतियों में अंतर मिला: "
                    f"{sa['clause_code']} ({a_val}) बनाम {sb['clause_code']} ({b_val})। "
                    f"सावधानी के लिए छोटी अवधि ({prec_days} दिन"
                    + (f", अंतिम तिथि {precautionary_deadline}" if precautionary_deadline else "")
                    + ") के भीतर दावा करना सुरक्षित रहेगा।"
                )
            elif lang == "te":
                msg = (
                    f"{cf['seller_name']} ({cf['category']}) పాలసీ పత్రాలలో తేడా కనిపించింది: "
                    f"{sa['clause_code']} ({a_val}) మరియు {sb['clause_code']} ({b_val}) మధ్య వ్యత్యాసం ఉంది. "
                    f"ముందుజాగ్రత్తగా తక్కువ గడువు ({prec_days} రోజులు"
                    + (f", చివరి తేదీ {precautionary_deadline}" if precautionary_deadline else "")
                    + ") లోపు దరఖాస్తు చేయడం మంచిది."
                )
            else:
                msg = (
                    f"Policy discrepancy found for {cf['seller_name']} ({cf['category']}): "
                    f"{sa['clause_code']} states {a_val} while {sb['clause_code']} states {b_val}. "
                    f"As a precaution, consider acting within the shorter {prec_days}-day window"
                    + (f" (by {precautionary_deadline})" if precautionary_deadline else "")
                    + "."
                )

            out.append({**cf, "localized_explanation": msg})
        return out

    def localize_exclusions(
        self,
        exclusions: list[dict[str, Any]],
        lang: LanguageCode,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for ex in exclusions:
            code = ex["clause_code"]
            title = ex.get("section_title", "")
            content_lower = ex.get("content", "").lower()

            if lang == "hi":
                if "hygiene" in content_lower or "opened" in content_lower or "preference" in content_lower:
                    reason = f"नियम {code} ({title}): खोले गए इन-ईयर ऑडियो उत्पाद केवल पसंद या साउंड क्वालिटी न पसंद आने पर वापस नहीं किए जा सकते।"
                elif "accidental" in content_lower or "liquid" in content_lower or "physical" in content_lower:
                    reason = f"नियम {code} ({title}): डिलीवरी के बाद शारीरिक टूट-फूट या पानी/तरल से हुए नुकसान पर मुफ्त रिप्लेसमेंट या मानक वारंटी लागू नहीं होती।"
                elif "worn" in content_lower or "unused" in content_lower or "washed" in content_lower:
                    reason = f"नियम {code} ({title}): बाहर पहने गए, धुले हुए या बिना टैग/बॉक्स वाले उत्पाद वापस या बदले नहीं जा सकते।"
                else:
                    reason = f"पुष्ट स्थिति के कारण अपवाद नियम {code} ({title}) लागू होता है।"
            elif lang == "te":
                if "hygiene" in content_lower or "opened" in content_lower or "preference" in content_lower:
                    reason = f"నిబంధన {code} ({title}): ప్యాక్ తెరిచిన ఇన్-ఇయర్ ఆడియో ఉత్పత్తులను కేవలం సౌండ్ నచ్చలేదనే కారణంతో రిటర్న్ చేయలేరు."
                elif "accidental" in content_lower or "liquid" in content_lower or "physical" in content_lower:
                    reason = f"నిబంధన {code} ({title}): డెలివరీ తర్వాత జరిగిన భౌతిక నష్టం లేదా నీటి నష్టానికి ఉచిత రీప్లేస్‌మెంట్ / సాధారణ వారంటీ వర్తించదు."
                elif "worn" in content_lower or "unused" in content_lower or "washed" in content_lower:
                    reason = f"నిబంధన {code} ({title}): బయట వాడిన, ఉతికిన లేదా అసలు ట్యాగ్‌లు/బాక్స్ లేని వస్తువులకు రిటర్న్ వర్తించదు."
                else:
                    reason = f"మీరు నిర్ధారించిన పరిస్థితుల ప్రకారం మినహాయింపు నిబంధన {code} ({title}) వర్తిస్తుంది."
            else:
                reason = ex.get("reason") or f"Confirmed conditions trigger exclusion {code} ({title})."

            out.append({**ex, "localized_explanation": reason})
        return out

    def localize_alternatives(
        self,
        alternatives: list[dict[str, Any]],
        purchase: Purchase,
        lang: LanguageCode,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        provider = purchase.warranty_provider or purchase.brand
        for alt in alternatives:
            route = alt.get("route", "")
            deadline = alt.get("deadline_date")
            rem = alt.get("days_remaining")
            if route == "manufacturer_warranty":
                if lang == "hi":
                    title = f"{provider} निर्माता वारंटी"
                    details = (
                        f"सक्रिय वारंटी कवरेज {deadline or ''} तक वैध है"
                        + (f" ({rem} दिन शेष)" if rem is not None else "")
                        + " — निर्माण दोष के लिए अधिकृत सेवा केंद्र पर क्लेम करें।"
                    )
                elif lang == "te":
                    title = f"{provider} తయారీదారు వారంటీ"
                    details = (
                        f"వారంటీ {deadline or ''} వరకు చెల్లుబాటు అవుతుంది"
                        + (f" ({rem} రోజులు మిగిలి ఉన్నాయి)" if rem is not None else "")
                        + " — తయారీ లోపాలకు అధీకృత సర్వీస్ సెంటర్‌ను సంప్రదించండి."
                    )
                else:
                    title = alt["title"]
                    details = alt["details"]
            elif route == "paid_authorized_service":
                if lang == "hi":
                    title = f"{provider} अधिकृत पेड रिपेयर सेवा"
                    details = "मानक वारंटी में आकस्मिक/शारीरिक क्षति शामिल नहीं है; सशुल्क मरम्मत अनुमान के लिए अधिकृत सेवा केंद्र से संपर्क करें।"
                elif lang == "te":
                    title = f"{provider} అధికారిక పెయిడ్ రిపేర్ సేవ"
                    details = "ప్రమాదవశాత్తు/భౌతిక నష్టానికి సాధారణ వారంటీ వర్తించదు; చెల్లింపు రిపేర్ కోసం అధీకృత సర్వీస్ సెంటర్‌ను సంప్రదించండి."
                else:
                    title = alt["title"]
                    details = alt["details"]
            else:
                if lang == "hi":
                    title = f"वैकल्पिक सहायता ({alt.get('clause_code') or route})"
                    details = f"{alt.get('title', '')}: मूल नीति प्रमाण नीचे देखें ({alt.get('clause_code') or 'Policy'})।"
                elif lang == "te":
                    title = f"ప్రత్యామ్నాయ సహాయం ({alt.get('clause_code') or route})"
                    details = f"{alt.get('title', '')}: అసలు పాలసీ వివరాలు క్రింద చూడండి ({alt.get('clause_code') or 'Policy'})."
                else:
                    title = alt["title"]
                    details = alt["details"]

            out.append({**alt, "localized_title": title, "localized_details": details})
        return out

    def build_summary_and_recommendation(
        self,
        purchase: Purchase,
        issue_category: str,
        assessment: EligibilityAssessment,
        localized_missing: list[dict[str, Any]],
        lang: LanguageCode,
    ) -> tuple[str, str]:
        pname = purchase.product_name
        sname = purchase.seller_name
        route = assessment.recommended_route
        status = assessment.overall_status
        windows = assessment.windows
        primary_win = _primary_window_for_route(windows, route)
        war_win = windows["warranty"]
        deadline = primary_win.get("deadline_date")
        rem = primary_win.get("days_remaining")
        route_label = _ROUTE_LABELS[lang].get(route, route)
        first_question = localized_missing[0]["question"] if localized_missing else None

        # 1. Excluded by confirmed condition
        if status == "excluded_by_confirmed_condition":
            if issue_category in {"preference_dissatisfaction", "opened_item_return"}:
                if lang == "hi":
                    summary = f"{pname} ({sname}) को खोलने के बाद केवल पसंद न आने पर रिटर्न या रिफंड की अनुमति नहीं है, क्योंकि स्वच्छता/पैकेजिंग अपवाद नियम लागू होता है।"
                    rec = "यदि उत्पाद में कोई कार्यात्मक खराबी नहीं है, तो मानक रिटर्न अस्वीकृत रहेगा। केवल तकनीकी खराबी होने पर ही रिप्लेसमेंट या वारंटी लागू होती है।"
                elif lang == "te":
                    summary = f"{pname} ({sname}) ప్యాక్ తెరిచిన తర్వాత కేవలం నాణ్యత లేదా అభిరుచి నచ్చలేదనే కారణంతో రిటర్న్ లేదా రీఫండ్ వర్తించదు; తప్పనిసరి మినహాయింపు నిబంధన వర్తిస్తుంది."
                    rec = "ఉత్పత్తిలో సాంకేతిక లోపం లేకపోతే సాధారణ రిటర్న్ అందుబాటులో ఉండదు. పనిచేయకపోవడం వంటి లోపం ఉంటేనే రీప్లేస్‌మెంట్ లేదా వారంటీ వర్తిస్తుంది."
                else:
                    summary = f"Opened {pname} from {sname} is excluded from return/refund solely for preference or sound-quality dissatisfaction under the mandatory hygiene/opened-item policy."
                    rec = "Standard return is not eligible for preference reasons once opened. Replacement or warranty applies only if there is a verified functional defect."
            else:
                if lang == "hi":
                    summary = f"पुष्ट की गई शारीरिक या आकस्मिक क्षति के कारण {pname} ({sname}) मुफ्त रिप्लेसमेंट और मानक वारंटी के दायरे से बाहर है।"
                    rec = "अधिकृत ब्रांड सेवा केंद्र से सशुल्क मरम्मत (पेड रिपेयर) का अनुमान प्राप्त करें।"
                elif lang == "te":
                    summary = f"నిర్ధారిత భౌతిక లేదా ప్రమాదవశాత్తు నష్టం కారణంగా {pname} ({sname}) ఉచిత రీప్లేస్‌మెంట్ మరియు సాధారణ వారంటీకి అర్హత కోల్పోయింది."
                    rec = "అధీకృత బ్రాండ్ సర్వీస్ సెంటర్‌లో చెల్లింపు రిపేర్ (పెయిడ్ సర్వీస్) ఎంపికను పరిశీలించండి."
                else:
                    summary = f"Because physical or accidental damage was confirmed, {pname} ({sname}) is excluded from free replacement and standard warranty."
                    rec = "Contact an authorized brand service center for a paid out-of-warranty repair estimate."
            return summary, rec

        # 2. Warranty fallback after expired replacement
        if route == "manufacturer_warranty" and status == "potentially_applicable":
            w_dead = war_win.get("deadline_date") or "N/A"
            w_rem = war_win.get("days_remaining")
            if lang == "hi":
                summary = (
                    f"{pname} की विक्रेता रिप्लेसमेंट अवधि समाप्त हो चुकी है, लेकिन {purchase.warranty_provider or purchase.brand} "
                    f"निर्माता वारंटी {w_dead} तक सक्रिय है"
                    + (f" ({w_rem} दिन शेष)।" if w_rem is not None else "।")
                )
                rec = f"वारंटी सेवा के लिए अपना टैक्स चालान ({purchase.invoice_reference or 'Invoice'}) और सीरियल नंबर लेकर निर्माता सेवा केंद्र से संपर्क करें।"
            elif lang == "te":
                summary = (
                    f"{pname} విక్రేత రీప్లేస్‌మెంట్ గడువు ముగిసినప్పటికీ, {purchase.warranty_provider or purchase.brand} "
                    f"తయారీదారు వారంటీ {w_dead} వరకు యాక్టివ్‌గా ఉంది"
                    + (f" ({w_rem} రోజులు మిగిలి ఉన్నాయి)." if w_rem is not None else ".")
                )
                rec = f"వారంటీ క్లెయిమ్ కోసం మీ ఇన్‌వాయిస్ ({purchase.invoice_reference or 'Invoice'}) మరియు సీరియల్ నంబర్‌తో అధీకృత సర్వీస్ సెంటర్‌ను సంప్రదించండి."
            else:
                summary = (
                    f"The seller replacement window for {pname} has expired, but {purchase.warranty_provider or purchase.brand} "
                    f"manufacturer warranty remains active until {w_dead}"
                    + (f" ({w_rem} days remaining)." if w_rem is not None else ".")
                )
                rec = f"File a warranty service request with your invoice ({purchase.invoice_reference or 'Invoice'}) directly with the manufacturer."
            return summary, rec

        # 3. Expired primary window & no active warranty
        if status in {"expired", "unavailable"}:
            if lang == "hi":
                summary = f"{pname} ({sname}) के लिए {route_label} की समय सीमा समाप्त हो चुकी है या उपलब्ध नहीं है।"
                rec = "यदि कोई सक्रिय निर्माता वारंटी उपलब्ध नहीं है, तो आप अधिकृत सेवा केंद्र से सशुल्क सहायता के विकल्प देख सकते हैं।"
            elif lang == "te":
                summary = f"{pname} ({sname}) కోసం {route_label} గడువు ముగిసింది లేదా అందుబాటులో లేదు."
                rec = "యాక్టివ్ వారంటీ లేనట్లయితే, మీరు అధీకృత సర్వీస్ సెంటర్ ద్వారా చెల్లింపు సేవా ఎంపికలను చూడవచ్చు."
            else:
                summary = f"The {route_label} window for {pname} ({sname}) has expired or is unavailable."
                rec = "Check authorized service center options or paid spare-part support if warranty is no longer active."
            return summary, rec

        # 4. Open / Closing Today / Conflicting / Missing Info (still potentially eligible)
        has_open_window = primary_win.get("status") in {"window_open", "closing_today"}
        if lang == "hi":
            if has_open_window and deadline:
                base = f"आपके {pname} ({sname}) में {route_label} उपलब्ध हो सकता है (अंतिम तिथि: {deadline}, {rem} दिन शेष)।"
            elif primary_win.get("status") == "missing_information":
                base = f"{pname} ({sname}) के लिए कुछ नीति तिथियां या अवधि जानकारी अधूरी है, इसलिए शून्य दिन नहीं माने गए हैं; स्टोर/विक्रेता समीक्षा आवश्यक है।"
            else:
                base = f"आपके {pname} ({sname}) के लिए {route_label} की पात्रता जांच जारी है।"

            if assessment.conflicts_detected and assessment.precautionary_deadline:
                base += f" विक्रेता की नीतियों में अंतर मिला है — सावधानी के लिए {assessment.precautionary_deadline} से पहले आवेदन करें।"
            if first_question:
                summary = f"{base} कृपया बताएं: {first_question}"
                rec = "सटीक पात्रता और अपवाद जांच पूरी करने के लिए नीचे दिए गए प्रश्नों में 'हाँ' या 'नहीं' चुनें।"
            else:
                summary = base
                rec = f"मूल चालान ({purchase.invoice_reference or 'Invoice'}) और बॉक्स/एक्सेसरीज़ के साथ {sname} पर {route_label} का अनुरोध दर्ज करें।"
        elif lang == "te":
            if has_open_window and deadline:
                base = f"మీ {pname} ({sname}) కోసం {route_label} అర్హత ఉండవచ్చు (చివరి తేదీ: {deadline}, {rem} రోజులు మిగిలి ఉన్నాయి)."
            elif primary_win.get("status") == "missing_information":
                base = f"{pname} ({sname}) కోసం పాలసీ వ్యవధి లేదా డెలివరీ తేదీ వివరాలు లేవు (0 రోజులుగా పరిగణించబడదు); విక్రేత సమీక్ష అవసరం."
            else:
                base = f"మీ {pname} ({sname}) కోసం {route_label} అర్హత పరిశీలనలో ఉంది."

            if assessment.conflicts_detected and assessment.precautionary_deadline:
                base += f" పాలసీ పత్రాలలో తేడాలు ఉన్నాయి — ముందుజాగ్రత్తగా {assessment.precautionary_deadline} లోపు క్లెయిమ్ చేయండి."
            if first_question:
                summary = f"{base} దయచేసి చెప్పండి: {first_question}"
                rec = "ఖచ్చితమైన అర్హత మరియు మినహాయింపుల తనిఖీ కోసం క్రింది ప్రశ్నలకు 'అవును' లేదా 'కాదు' ఎంచుకోండి."
            else:
                summary = base
                rec = f"అసలు ఇన్‌వాయిస్ ({purchase.invoice_reference or 'Invoice'}) మరియు బాక్స్‌తో {sname} వద్ద {route_label} అభ్యర్థన నమోదు చేయండి."
        else:
            if has_open_window and deadline:
                base = f"Your {pname} ({sname}) may qualify for {route_label} (deadline: {deadline}, {rem} days remaining)."
            elif primary_win.get("status") == "missing_information":
                base = f"Policy duration or date details for {pname} ({sname}) are missing and are not assumed to be zero days; seller review is required."
            else:
                base = f"Checking {route_label} eligibility for {pname} ({sname})."

            if assessment.conflicts_detected and assessment.precautionary_deadline:
                base += f" Conflicting policy durations were detected — act before the precautionary deadline {assessment.precautionary_deadline}."
            if first_question:
                summary = f"{base} {first_question}"
                rec = "Please confirm the missing condition(s) below with Yes or No to finalize deterministic eligibility."
            else:
                summary = base
                rec = f"Keep your invoice ({purchase.invoice_reference or 'Invoice'}) and original packaging ready to submit a {route_label} request with {sname}."

        return summary, rec

    def localize_clause_summary(self, clause_dict: dict[str, Any], lang: LanguageCode) -> str:
        """Generate a concise explanation in user's language without altering verbatim clause text."""
        if lang == "en":
            return clause_dict["content"]

        ctype = clause_dict.get("clause_type", "")
        seller = clause_dict.get("seller_name", "")
        code = clause_dict.get("clause_code", "")
        dur = clause_dict.get("duration_value")
        unit = clause_dict.get("duration_unit") or "days"
        basis = clause_dict.get("counting_basis") or "delivery"

        if lang == "hi":
            basis_lbl = "डिलीवरी" if "delivery" in basis else "खरीद"
            unit_lbl = "दिन" if unit == "days" else "महीने"
            dur_phrase = f"{dur} {unit_lbl} ({basis_lbl} से)" if dur is not None else "लागू शर्तों के अनुसार"
            if ctype == "exception" or clause_dict.get("is_mandatory_exception"):
                return f"[{code}] {seller} अपवाद नियम: यह अपवाद विशेष परिस्थितियों में रिटर्न/रिप्लेसमेंट को रोकता है। मूल पाठ नीचे देखें।"
            if ctype == "warranty":
                return f"[{code}] {seller} वारंटी: {dur_phrase} निर्माण दोष कवर होते हैं। मूल पाठ नीचे देखें।"
            if ctype == "replacement":
                return f"[{code}] {seller} रिप्लेसमेंट: {dur_phrase} खराबी या गलत आइटम पर लागू। मूल पाठ नीचे देखें।"
            if ctype in {"general_return", "refund"}:
                return f"[{code}] {seller} रिटर्न/रिफंड: {dur_phrase} पात्र उत्पादों पर लागू। मूल पाठ नीचे देखें।"
            return f"[{code}] {seller} शर्त/सहायता नियम ({ctype}) — मूल नीति पाठ नीचे दिया गया है।"

        basis_lbl = "డెలివరీ" if "delivery" in basis else "కొనుగోలు"
        unit_lbl = "రోజులు" if unit == "days" else "నెలలు"
        dur_phrase = f"{dur} {unit_lbl} ({basis_lbl} నుండి)" if dur is not None else "నిబంధనల ప్రకారం"
        if ctype == "exception" or clause_dict.get("is_mandatory_exception"):
            return f"[{code}] {seller} మినహాయింపు నిబంధన: ప్రత్యేక పరిస్థితుల్లో రిటర్న్/రీప్లేస్‌మెంట్‌ను నిరోధిస్తుంది. అసలు పాఠ్యం క్రింద ఉంది."
        if ctype == "warranty":
            return f"[{code}] {seller} వారంటీ: {dur_phrase} తయారీ లోపాలకు వర్తిస్తుంది. అసలు పాఠ్యం క్రింద ఉంది."
        if ctype == "replacement":
            return f"[{code}] {seller} రీప్లేస్‌మెంట్: {dur_phrase} లోపాలు లేదా తప్పు వస్తువులకు వర్తిస్తుంది. అసలు పాఠ్యం క్రింద ఉంది."
        if ctype in {"general_return", "refund"}:
            return f"[{code}] {seller} రిటర్న్/రీఫండ్: {dur_phrase} అర్హత గల వస్తువులకు వర్తిస్తుంది. అసలు పాఠ్యం క్రింద ఉంది."
        return f"[{code}] {seller} షరతు/సహాయ నిబంధన ({ctype}) — అసలు పాలసీ పాఠ్యం క్రింద ఉంది."

    def build_localized_assessment(
        self,
        purchase: Purchase,
        issue_category: str,
        assessment: EligibilityAssessment,
        lang: LanguageCode,
    ) -> dict[str, Any]:
        """Return assessment dict enriched with full localized explanations and follow-ups."""
        base = assessment.to_dict()
        loc_missing = self.localize_missing_conditions(base["missing_conditions"], lang)
        loc_windows = self.localize_windows(base["windows"], lang)
        loc_conflicts = self.localize_conflicts(base["conflicts_detected"], base["precautionary_deadline"], lang)
        loc_exclusions = self.localize_exclusions(base["triggered_exclusions"], lang)
        loc_alternatives = self.localize_alternatives(base["alternative_options"], purchase, lang)
        summary_text, recommendation_text = self.build_summary_and_recommendation(
            purchase=purchase,
            issue_category=issue_category,
            assessment=assessment,
            localized_missing=loc_missing,
            lang=lang,
        )

        return {
            **base,
            "response_language": lang,
            "localized_overall_status": _STATUS_LABELS[lang].get(base["overall_status"], base["overall_status"]),
            "localized_issue_label": _ISSUE_LABELS[lang].get(issue_category, issue_category),
            "localized_route_label": _ROUTE_LABELS[lang].get(base["recommended_route"], base["recommended_route"]),
            "answer_summary": summary_text,
            "recommendation_text": recommendation_text,
            "windows": loc_windows,
            "missing_conditions": loc_missing,
            "conflicts_detected": loc_conflicts,
            "triggered_exclusions": loc_exclusions,
            "alternative_options": loc_alternatives,
            "disclaimer": _DISCLAIMERS[lang],
        }
