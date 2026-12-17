"""Deterministic deadline calculation service (Asia/Kolkata).

Never treats missing dates or missing policy durations as zero days.
Handles delivery-based vs purchase-based counting, calendar days,
calendar months (including leap years), and precautionary conflicts.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.models import Purchase

IST = ZoneInfo("Asia/Kolkata")


def add_calendar_months(start: date, months: int) -> date:
    """Add calendar months accurately, handling leap years and short months."""
    total_months = (start.month - 1) + months
    year = start.year + (total_months // 12)
    month = (total_months % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(start.day, last_day)
    return date(year, month, day)


@dataclass
class WindowAssessment:
    """Deterministic calculation for a single protection window."""

    window_type: str  # return | replacement | warranty
    status: str       # window_open | closing_today | expired | unavailable | missing_information
    start_date: date | None
    deadline_date: date | None
    days_remaining: int | None
    duration_value: int | None
    duration_unit: str | None
    counting_basis: str | None
    missing_fields: list[str]
    notes: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "window_type": self.window_type,
            "status": self.status,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "deadline_date": self.deadline_date.isoformat() if self.deadline_date else None,
            "days_remaining": self.days_remaining,
            "duration_value": self.duration_value,
            "duration_unit": self.duration_unit,
            "counting_basis": self.counting_basis,
            "missing_fields": self.missing_fields,
            "notes": self.notes,
        }


class DeadlineService:
    """Pure deterministic date and deadline calculator."""

    def __init__(self, timezone_name: str = "Asia/Kolkata") -> None:
        self.tz = ZoneInfo(timezone_name)

    def current_date(self, reference_date: date | None = None) -> date:
        if reference_date is not None:
            return reference_date
        return datetime.now(self.tz).date()

    def _resolve_start_date(
        self,
        purchase: Purchase,
        counting_basis: str | None,
        explicit_start: date | None = None,
    ) -> tuple[date | None, list[str]]:
        if explicit_start is not None:
            return explicit_start, []

        basis = (counting_basis or "delivery").lower()
        if basis == "purchase":
            if purchase.purchase_date is None:
                return None, ["purchase_date"]
            return purchase.purchase_date, []
        if basis == "delivery":
            if purchase.delivery_date is None:
                return None, ["delivery_date"]
            return purchase.delivery_date, []
        if basis == "delivery_or_purchase":
            if purchase.delivery_date is not None:
                return purchase.delivery_date, []
            if purchase.purchase_date is not None:
                return purchase.purchase_date, []
            return None, ["delivery_date", "purchase_date"]
        return None, ["counting_basis"]

    def _classify_days(self, deadline: date, today: date) -> tuple[str, int]:
        remaining = (deadline - today).days
        if remaining > 0:
            return "window_open", remaining
        if remaining == 0:
            return "closing_today", 0
        return "expired", remaining

    def calculate_day_window(
        self,
        window_type: str,
        purchase: Purchase,
        duration_days: int | None,
        counting_basis: str | None,
        reference_date: date | None = None,
    ) -> WindowAssessment:
        today = self.current_date(reference_date)
        missing: list[str] = []

        if duration_days is None:
            missing.append(f"{window_type}_duration_days")
            return WindowAssessment(
                window_type=window_type,
                status="missing_information",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=None,
                duration_unit="days",
                counting_basis=counting_basis,
                missing_fields=missing,
                notes=f"Missing {window_type} duration policy information; cannot assume 0 days.",
            )

        if duration_days == 0:
            return WindowAssessment(
                window_type=window_type,
                status="unavailable",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=0,
                duration_unit="days",
                counting_basis=counting_basis,
                missing_fields=[],
                notes=f"Seller policy does not offer a {window_type} window for this item.",
            )

        start_dt, missing_dates = self._resolve_start_date(purchase, counting_basis)
        if start_dt is None:
            return WindowAssessment(
                window_type=window_type,
                status="missing_information",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=duration_days,
                duration_unit="days",
                counting_basis=counting_basis,
                missing_fields=missing_dates,
                notes=f"Cannot compute {window_type} deadline without {', '.join(missing_dates)}.",
            )

        deadline = start_dt + timedelta(days=duration_days)
        status, remaining = self._classify_days(deadline, today)
        return WindowAssessment(
            window_type=window_type,
            status=status,
            start_date=start_dt,
            deadline_date=deadline,
            days_remaining=remaining,
            duration_value=duration_days,
            duration_unit="days",
            counting_basis=counting_basis or "delivery",
            missing_fields=[],
        )

    def calculate_warranty_window(
        self,
        purchase: Purchase,
        reference_date: date | None = None,
    ) -> WindowAssessment:
        today = self.current_date(reference_date)
        months = purchase.warranty_duration_months
        if months is None:
            return WindowAssessment(
                window_type="warranty",
                status="missing_information",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=None,
                duration_unit="months",
                counting_basis="delivery_or_purchase",
                missing_fields=["warranty_duration_months"],
                notes="Warranty coverage duration is not recorded.",
            )

        if months == 0:
            return WindowAssessment(
                window_type="warranty",
                status="unavailable",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=0,
                duration_unit="months",
                counting_basis="delivery_or_purchase",
                missing_fields=[],
                notes="No manufacturer warranty applies to this item.",
            )

        start_dt, missing_dates = self._resolve_start_date(
            purchase,
            "delivery_or_purchase",
            explicit_start=purchase.warranty_start_date,
        )
        if start_dt is None:
            return WindowAssessment(
                window_type="warranty",
                status="missing_information",
                start_date=None,
                deadline_date=None,
                days_remaining=None,
                duration_value=months,
                duration_unit="months",
                counting_basis="delivery_or_purchase",
                missing_fields=missing_dates,
                notes="Warranty start date (delivery or purchase date) is missing.",
            )

        deadline = add_calendar_months(start_dt, months)
        status, remaining = self._classify_days(deadline, today)
        return WindowAssessment(
            window_type="warranty",
            status=status,
            start_date=start_dt,
            deadline_date=deadline,
            days_remaining=remaining,
            duration_value=months,
            duration_unit="months",
            counting_basis="delivery_or_purchase",
            missing_fields=[],
        )

    def calculate_all_windows(
        self,
        purchase: Purchase,
        reference_date: date | None = None,
    ) -> dict[str, WindowAssessment]:
        """Compute return, replacement, and warranty windows independently."""
        return {
            "return": self.calculate_day_window(
                window_type="return",
                purchase=purchase,
                duration_days=purchase.return_duration_days,
                counting_basis=purchase.return_counting_basis,
                reference_date=reference_date,
            ),
            "replacement": self.calculate_day_window(
                window_type="replacement",
                purchase=purchase,
                duration_days=purchase.replacement_duration_days,
                counting_basis=purchase.replacement_counting_basis,
                reference_date=reference_date,
            ),
            "warranty": self.calculate_warranty_window(
                purchase=purchase,
                reference_date=reference_date,
            ),
        }

    def precautionary_earlier_deadline(self, deadlines: list[date]) -> date | None:
        """Return the earliest date as a precautionary reminder when policies conflict."""
        if not deadlines:
            return None
        return min(deadlines)
