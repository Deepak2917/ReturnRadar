"""Pydantic request and response schemas for ReturnRadar API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class PreferenceUpdate(BaseModel):
    preferred_language: str | None = Field(default=None, pattern="^(auto|en|te|hi)$")
    show_demo_data: bool | None = None
    use_demo_reference_date: bool | None = None


class PurchaseCreate(BaseModel):
    product_id: int | None = None
    product_name: str = Field(..., min_length=2, max_length=200)
    brand: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=2, max_length=80)
    model_number: str | None = Field(default=None, max_length=80)
    seller_name: str = Field(..., min_length=2, max_length=120)
    purchase_amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", max_length=10)
    purchase_date: date | None = None
    delivery_date: date | None = None
    invoice_reference: str | None = Field(default=None, max_length=120)
    order_reference: str | None = Field(default=None, max_length=120)
    return_duration_days: int | None = Field(default=None, ge=0, le=365)
    return_counting_basis: str = Field(default="delivery", pattern="^(delivery|purchase|delivery_or_purchase)$")
    replacement_duration_days: int | None = Field(default=None, ge=0, le=365)
    replacement_counting_basis: str = Field(default="delivery", pattern="^(delivery|purchase|delivery_or_purchase)$")
    warranty_duration_months: int | None = Field(default=None, ge=0, le=120)
    warranty_start_date: date | None = None
    warranty_provider: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)
    invoice_filename: str | None = Field(default=None, max_length=255)
    invoice_excerpt_redacted: str | None = Field(default=None, max_length=1000)


class PurchaseUpdate(BaseModel):
    product_name: str | None = Field(default=None, min_length=2, max_length=200)
    brand: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    model_number: str | None = Field(default=None, max_length=80)
    seller_name: str | None = Field(default=None, min_length=2, max_length=120)
    purchase_amount: float | None = Field(default=None, gt=0)
    purchase_date: date | None = None
    delivery_date: date | None = None
    invoice_reference: str | None = Field(default=None, max_length=120)
    order_reference: str | None = Field(default=None, max_length=120)
    return_duration_days: int | None = Field(default=None, ge=0, le=365)
    return_counting_basis: str | None = Field(default=None, pattern="^(delivery|purchase|delivery_or_purchase)$")
    replacement_duration_days: int | None = Field(default=None, ge=0, le=365)
    replacement_counting_basis: str | None = Field(default=None, pattern="^(delivery|purchase|delivery_or_purchase)$")
    warranty_duration_months: int | None = Field(default=None, ge=0, le=120)
    warranty_start_date: date | None = None
    warranty_provider: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)


class TextReceiptPreviewRequest(BaseModel):
    receipt_text: str = Field(..., min_length=5, max_length=15000)


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    selected_purchase_id: int | None = None
    confirmed_conditions: dict[str, bool] = Field(default_factory=dict)
    mode: str = Field(default="param2_exception_aware", pattern="^(param2_exception_aware|param2_semantic|keyword_baseline)$")
    language: str = Field(default="auto", pattern="^(auto|en|te|hi)$")


class AssessRequest(BaseModel):
    purchase_id: int
    issue_category: str = Field(..., min_length=2, max_length=80)
    confirmed_conditions: dict[str, bool] = Field(default_factory=dict)
    query: str | None = Field(default=None, max_length=1000)
    language: str = Field(default="auto", pattern="^(auto|en|te|hi)$")


class PolicyCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    seller_name: str = Field(..., min_length=2, max_length=120)
    document_type: str = Field(default="seller_policy", max_length=60)
    policy_version: str = Field(default="v1.0", max_length=40)
    effective_date: date | None = None
    source_name: str = Field(default="user_added_policy.txt", max_length=160)
    clause_code: str = Field(..., min_length=3, max_length=60)
    section_title: str = Field(..., min_length=3, max_length=180)
    clause_type: str = Field(default="general_return", max_length=50)
    category: str = Field(default="Electronics", max_length=80)
    product_scope: str | None = Field(default=None, max_length=140)
    remedy_type: str = Field(default="return_refund", max_length=50)
    content: str = Field(..., min_length=10, max_length=3000)
    source_page: int = Field(default=1, ge=1, le=500)
    duration_value: int | None = Field(default=None, ge=0, le=365)
    duration_unit: str | None = Field(default=None, max_length=20)
    counting_basis: str | None = Field(default=None, max_length=30)
    is_mandatory_exception: bool = False


class CompareRequest(BaseModel):
    product_query: str = Field(..., min_length=2, max_length=200)


class ConflictRequest(BaseModel):
    seller_name: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=80)
    product_name: str | None = Field(default=None, max_length=200)


class PolicySearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    target_language: str | None = Field(default=None, pattern="^(en|hi|te)$")
    top_k: int = Field(default=5, ge=1, le=20)


class ReminderCreate(BaseModel):
    purchase_id: int | None = None
    title: str = Field(..., min_length=2, max_length=200)
    reminder_type: str = Field(default="custom", pattern="^(return|replacement|warranty|custom)$")
    due_date: date
    notes: str | None = Field(default=None, max_length=1000)


class ReminderUpdate(BaseModel):
    is_completed: bool | None = None
    due_date: date | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
