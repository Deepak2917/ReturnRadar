"""Deterministic policy condition & eligibility rule engine.

Separates general permissions, product-specific conditions, mandatory
exceptions, and alternative support/warranty paths. Never guesses unconfirmed
user facts from embedding similarity alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from app.models import PolicyClause, Purchase
from app.services.deadline_service import DeadlineService, WindowAssessment


CLARIFICATION_DEFINITIONS: dict[str, dict[str, Any]] = {
    "is_opened": {
        "key": "is_opened",
        "question_en": "Is the product packaging opened?",
        "question_te": "ఉత్పత్తి ప్యాకేజింగ్ తెరిచారా?",
        "question_hi": "क्या उत्पाद की पैकेजिंग खोली गई है?",
        "options": ["yes", "no"],
    },
    "physical_damage": {
        "key": "physical_damage",
        "question_en": "Was the product physically damaged after delivery?",
        "question_te": "డెలివరీ తర్వాత ఉత్పత్తికి భౌతిక నష్టం జరిగిందా?",
        "question_hi": "क्या डिलीवरी के बाद उत्पाद को भौतिक क्षति हुई है?",
        "options": ["yes", "no"],
    },
    "accidental_damage": {
        "key": "accidental_damage",
        "question_en": "Was accidental damage or liquid spill involved?",
        "question_te": "ప్రమాదవశాత్తు నష్టం లేదా నీటి/ద్రవ నష్టం జరిగిందా?",
        "question_hi": "क्या आकस्मिक क्षति या तरल गिरने की घटना हुई है?",
        "options": ["yes", "no"],
    },
    "wrong_item": {
        "key": "wrong_item",
        "question_en": "Did you receive the wrong item, colour, or size?",
        "question_te": "మీకు తప్పు వస్తువు, రంగు లేదా సైజు వచ్చిందా?",
        "question_hi": "क्या आपको गलत आइटम, रंग या आकार मिला है?",
        "options": ["yes", "no"],
    },
    "is_unused": {
        "key": "is_unused",
        "question_en": "Is the product unused with original tags and packaging?",
        "question_te": "వస్తువు అసలు ట్యాగ్‌లు మరియు ప్యాకేజింగ్‌తో ఉపయోగించకుండా ఉందా?",
        "question_hi": "क्या उत्पाद मूल टैग और पैकेजिंग के साथ बिना उपयोग किया हुआ है?",
        "options": ["yes", "no"],
    },
    "has_invoice_and_box": {
        "key": "has_invoice_and_box",
        "question_en": "Do you have the original invoice and retail box/accessories?",
        "question_te": "మీ వద్ద అసలు బిల్లు (ఇన్‌వాయిస్) మరియు బాక్స్/అనుబంధాలు ఉన్నాయా?",
        "question_hi": "क्या आपके पास मूल चालान (इनवॉइस) और बॉक्स/एक्सेसरीज़ हैं?",
        "options": ["yes", "no"],
    },
}


@dataclass
class EligibilityAssessment:
    """Structured transparent eligibility output backed by deterministic rules."""

    overall_status: str
    recommended_route: str
    summary_key: str
    windows: dict[str, dict[str, Any]]
    triggered_exclusions: list[dict[str, Any]]
    required_conditions_met: list[str]
    missing_conditions: list[dict[str, Any]]
    alternative_options: list[dict[str, Any]]
    conflicts_detected: list[dict[str, Any]]
    precautionary_deadline: str | None
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_status": self.overall_status,
            "recommended_route": self.recommended_route,
            "summary_key": self.summary_key,
            "windows": self.windows,
            "triggered_exclusions": self.triggered_exclusions,
            "required_conditions_met": self.required_conditions_met,
            "missing_conditions": self.missing_conditions,
            "alternative_options": self.alternative_options,
            "conflicts_detected": self.conflicts_detected,
            "precautionary_deadline": self.precautionary_deadline,
            "disclaimer": self.disclaimer,
        }


class EligibilityRuleEngine:
    """Evaluates deterministic eligibility across return, replacement, and warranty routes."""

    def __init__(self, deadline_service: DeadlineService | None = None) -> None:
        self.deadline_service = deadline_service or DeadlineService()

    def _determine_needed_clarifications(
        self,
        issue_category: str,
        category: str,
        confirmed: dict[str, bool],
    ) -> list[dict[str, Any]]:
        needed_keys: list[str] = []
        cat_lower = category.lower()

        if issue_category in {"preference_dissatisfaction", "opened_item_return"}:
            needed_keys.extend(["is_opened", "has_invoice_and_box"])
        elif issue_category == "functional_defect":
            needed_keys.extend(["accidental_damage", "physical_damage", "has_invoice_and_box"])
        elif issue_category in {"size_mismatch", "wrong_item"}:
            needed_keys.extend(["is_unused", "wrong_item", "has_invoice_and_box"])
        elif issue_category == "missing_accessories":
            needed_keys.extend(["has_invoice_and_box"])
        elif issue_category == "accidental_damage":
            needed_keys.extend(["accidental_damage", "physical_damage"])
        else:
            needed_keys.extend(["is_opened", "accidental_damage", "is_unused"])

        if "audio" in cat_lower or "electronics" in cat_lower:
            if "is_opened" not in needed_keys and issue_category == "preference_dissatisfaction":
                needed_keys.insert(0, "is_opened")

        missing: list[dict[str, Any]] = []
        for k in needed_keys:
            if k not in confirmed and k in CLARIFICATION_DEFINITIONS:
                missing.append(CLARIFICATION_DEFINITIONS[k])
        return missing

    def _evaluate_clause_exclusions(
        self,
        purchase: Purchase,
        issue_category: str,
        confirmed: dict[str, bool],
        exception_clauses: list[PolicyClause],
    ) -> tuple[list[dict[str, Any]], list[str]]:
        triggered: list[dict[str, Any]] = []
        met: list[str] = []
        prod_text = f"{purchase.product_name} {purchase.category}".lower()

        is_in_ear_audio = any(k in prod_text for k in ("earbud", "earphone", "headphone", "neckband", "tws", "audio"))

        for clause in exception_clauses:
            if clause.product_scope and clause.product_scope.lower().strip() != "all":
                scopes = [s.strip().lower() for s in clause.product_scope.split(",") if s.strip()]
                if not any(s in prod_text for s in scopes):
                    continue
            content_lower = clause.content.lower()

            # Check structured PolicyConditions attached to this clause
            clause_triggered = False
            for cond in clause.conditions:
                val = confirmed.get(cond.condition_key)
                expected = cond.expected_value.lower() == "true"
                if val is not None:
                    if cond.effect == "excludes" and val == expected:
                        clause_triggered = True
                    elif cond.effect == "required" and val == expected:
                        met.append(cond.condition_label)

            # Deterministic domain rules matching explicit policy exclusions
            if not clause_triggered:
                if (
                    issue_category in {"preference_dissatisfaction", "opened_item_return"}
                    and is_in_ear_audio
                    and ("opened" in content_lower or "hygiene" in content_lower or "preference" in content_lower)
                    and confirmed.get("is_opened") is True
                ):
                    clause_triggered = True
                elif (
                    confirmed.get("accidental_damage") is True
                    or confirmed.get("physical_damage") is True
                    or issue_category == "accidental_damage"
                ) and ("accidental" in content_lower or "liquid" in content_lower or "physical damage" in content_lower):
                    if confirmed.get("accidental_damage") is True or confirmed.get("physical_damage") is True:
                        clause_triggered = True
                elif (
                    issue_category == "size_mismatch"
                    and confirmed.get("is_unused") is False
                    and ("worn" in content_lower or "unused" in content_lower or "tags" in content_lower)
                ):
                    clause_triggered = True

            if clause_triggered:
                triggered.append(
                    {
                        "clause_id": clause.id,
                        "clause_code": clause.clause_code,
                        "section_title": clause.section_title,
                        "seller_name": clause.seller_name,
                        "source_page": clause.source_page,
                        "content": clause.content,
                        "reason": f"Confirmed conditions trigger exclusion {clause.clause_code}.",
                    }
                )

        return triggered, met

    def _build_alternatives(
        self,
        purchase: Purchase,
        windows: dict[str, WindowAssessment],
        alternative_clauses: list[PolicyClause],
        triggered_exclusions: list[dict[str, Any]],
        confirmed: dict[str, bool],
    ) -> list[dict[str, Any]]:
        options: list[dict[str, Any]] = []
        warranty = windows["warranty"]
        accidental_excluded = confirmed.get("accidental_damage") is True or confirmed.get("physical_damage") is True

        if warranty.status in {"window_open", "closing_today"} and not accidental_excluded:
            options.append(
                {
                    "route": "manufacturer_warranty",
                    "status": "potentially_applicable",
                    "title": f"{purchase.warranty_provider or purchase.brand} Manufacturer Warranty",
                    "deadline_date": warranty.deadline_date.isoformat() if warranty.deadline_date else None,
                    "days_remaining": warranty.days_remaining,
                    "details": (
                        f"Active warranty coverage ({warranty.duration_value} months) remains valid until "
                        f"{warranty.deadline_date.isoformat() if warranty.deadline_date else 'N/A'} for manufacturing defects."
                    ),
                }
            )
        elif warranty.status in {"window_open", "closing_today"} and accidental_excluded:
            options.append(
                {
                    "route": "paid_authorized_service",
                    "status": "requires_review",
                    "title": f"{purchase.warranty_provider or purchase.brand} Authorized Paid Repair / Out-of-Warranty Service",
                    "deadline_date": warranty.deadline_date.isoformat() if warranty.deadline_date else None,
                    "days_remaining": warranty.days_remaining,
                    "details": "Standard warranty excludes accidental/physical damage; contact authorized service center for paid repair estimate.",
                }
            )

        for clause in alternative_clauses[:3]:
            options.append(
                {
                    "route": clause.remedy_type,
                    "status": "requires_review" if triggered_exclusions else "potentially_applicable",
                    "title": clause.section_title,
                    "clause_code": clause.clause_code,
                    "source_page": clause.source_page,
                    "details": clause.content,
                }
            )

        return options

    def assess(
        self,
        purchase: Purchase,
        issue_category: str,
        confirmed_conditions: dict[str, bool] | None,
        exception_clauses: list[PolicyClause],
        alternative_clauses: list[PolicyClause],
        conflicts: list[dict[str, Any]] | None = None,
        reference_date: date | None = None,
    ) -> EligibilityAssessment:
        """Compute deterministic eligibility state without guessing uncertain facts."""
        confirmed = {k: bool(v) for k, v in (confirmed_conditions or {}).items() if v is not None}
        windows_obj = self.deadline_service.calculate_all_windows(purchase, reference_date=reference_date)
        windows_dict = {k: v.to_dict() for k, v in windows_obj.items()}

        missing_conditions = self._determine_needed_clarifications(
            issue_category=issue_category,
            category=purchase.category,
            confirmed=confirmed,
        )
        triggered_exclusions, met_conditions = self._evaluate_clause_exclusions(
            purchase=purchase,
            issue_category=issue_category,
            confirmed=confirmed,
            exception_clauses=exception_clauses,
        )
        alternatives = self._build_alternatives(
            purchase=purchase,
            windows=windows_obj,
            alternative_clauses=alternative_clauses,
            triggered_exclusions=triggered_exclusions,
            confirmed=confirmed,
        )

        conflicts_list = conflicts or []
        precautionary_date: str | None = None
        if conflicts_list:
            candidate_dates = []
            for key in ("return", "replacement"):
                d_str = windows_dict[key].get("deadline_date")
                if d_str:
                    candidate_dates.append(date.fromisoformat(d_str))
            earliest = self.deadline_service.precautionary_earlier_deadline(candidate_dates)
            if earliest:
                precautionary_date = earliest.isoformat()

        ret_win = windows_obj["return"]
        rep_win = windows_obj["replacement"]
        war_win = windows_obj["warranty"]

        # Determine primary route and overall deterministic status
        if issue_category in {"preference_dissatisfaction", "opened_item_return"}:
            primary_win = ret_win
            primary_route = "return_refund"
        elif issue_category in {"functional_defect", "wrong_item", "missing_accessories"}:
            primary_win = rep_win if rep_win.status not in {"unavailable", "missing_information"} else ret_win
            primary_route = "replacement"
        elif issue_category == "size_mismatch":
            primary_win = ret_win if ret_win.status not in {"unavailable"} else rep_win
            primary_route = "size_exchange_or_return"
        else:
            primary_win = rep_win
            primary_route = "support_review"

        if triggered_exclusions:
            # Check if an alternative route like warranty still exists when return/replacement is excluded
            if issue_category in {"preference_dissatisfaction", "opened_item_return"}:
                overall_status = "excluded_by_confirmed_condition"
                summary_key = "status_excluded_preference"
            elif confirmed.get("accidental_damage") is True or confirmed.get("physical_damage") is True:
                overall_status = "excluded_by_confirmed_condition"
                summary_key = "status_excluded_accidental"
            else:
                overall_status = "excluded_by_confirmed_condition"
                summary_key = "status_excluded_condition"
        elif primary_win.status == "missing_information":
            if war_win.status in {"window_open", "closing_today"}:
                overall_status = "missing_information"
                summary_key = "status_missing_policy_info"
            else:
                overall_status = "missing_information"
                summary_key = "status_missing_policy_info"
        elif conflicts_list and primary_win.status in {"window_open", "closing_today"}:
            overall_status = "conflicting_information"
            summary_key = "status_conflicting_clauses"
        elif missing_conditions:
            overall_status = "missing_information"
            summary_key = "status_needs_confirmation"
        elif primary_win.status in {"window_open", "closing_today"}:
            overall_status = "potentially_applicable"
            summary_key = "status_potentially_applicable"
        elif primary_win.status in {"expired", "unavailable"}:
            if war_win.status in {"window_open", "closing_today"} and issue_category == "functional_defect":
                overall_status = "potentially_applicable"
                primary_route = "manufacturer_warranty"
                summary_key = "status_warranty_fallback"
            else:
                overall_status = primary_win.status
                summary_key = "status_window_expired"
        else:
            overall_status = "requires_review"
            summary_key = "status_requires_review"

        return EligibilityAssessment(
            overall_status=overall_status,
            recommended_route=primary_route,
            summary_key=summary_key,
            windows=windows_dict,
            triggered_exclusions=triggered_exclusions,
            required_conditions_met=met_conditions,
            missing_conditions=missing_conditions,
            alternative_options=alternatives,
            conflicts_detected=conflicts_list,
            precautionary_deadline=precautionary_date,
            disclaimer=(
                "Policy assessment is deterministic and evidence-backed based on recorded clauses and your "
                "confirmed facts. Final claim approval rests with the seller or manufacturer."
            ),
        )
