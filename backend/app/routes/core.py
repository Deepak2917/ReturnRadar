"""Core CRUD, dashboard, invoice preview, warranty, and reminder routes."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import Invoice, PolicyClause, PolicyDocument, Product, Purchase, Reminder, Seller, SupportRecord, UserPreference
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.api import (
    PreferenceUpdate,
    PurchaseCreate,
    PurchaseUpdate,
    ReminderCreate,
    ReminderUpdate,
    TextReceiptPreviewRequest,
)
from app.services.deadline_service import DeadlineService
from app.services.invoice_service import InvoiceParserService
from app.services.param2_client import Param2EmbeddingClient
from app.services.seed_service import ensure_preferences, seed_demo_data

router = APIRouter(prefix="/api", tags=["core"])


def _effective_reference_date(db: Session, settings: Settings, is_demo_purchase: bool = True) -> date:
    """Use 2026-12-16 for demo purchases when enabled, and actual IST date for real purchases."""
    pref = ensure_preferences(db)
    if is_demo_purchase and pref.use_demo_reference_date:
        return settings.demo_reference_date
    return datetime.now(settings.tz).date()


def _serialize_purchase(
    purchase: Purchase,
    deadline_service: DeadlineService,
    reference_date: date,
) -> dict[str, Any]:
    windows = deadline_service.calculate_all_windows(purchase, reference_date=reference_date)
    return {
        "id": purchase.id,
        "product_id": purchase.product_id,
        "product_name": purchase.product_name,
        "brand": purchase.brand,
        "category": purchase.category,
        "model_number": purchase.model_number,
        "seller_id": purchase.seller_id,
        "seller_name": purchase.seller_name,
        "purchase_amount": float(purchase.purchase_amount),
        "currency": purchase.currency,
        "purchase_date": purchase.purchase_date.isoformat() if purchase.purchase_date else None,
        "delivery_date": purchase.delivery_date.isoformat() if purchase.delivery_date else None,
        "invoice_reference": purchase.invoice_reference,
        "order_reference": purchase.order_reference,
        "return_duration_days": purchase.return_duration_days,
        "return_counting_basis": purchase.return_counting_basis,
        "replacement_duration_days": purchase.replacement_duration_days,
        "replacement_counting_basis": purchase.replacement_counting_basis,
        "warranty_duration_months": purchase.warranty_duration_months,
        "warranty_start_date": purchase.warranty_start_date.isoformat() if purchase.warranty_start_date else None,
        "warranty_provider": purchase.warranty_provider,
        "notes": purchase.notes,
        "is_demo": purchase.is_demo,
        "reference_date_used": reference_date.isoformat(),
        "windows": {k: v.to_dict() for k, v in windows.items()},
        "created_at": purchase.created_at.isoformat(),
    }


@router.get("/health")
def health_check(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    client = Param2EmbeddingClient(settings=settings)
    repo = EmbeddingRepository(db)
    return {
        "status": "ok",
        "config": settings.safe_public_status(),
        "param2": client.health_check(),
        "database": {
            "purchases": db.query(Purchase).count(),
            "policy_clauses": db.query(PolicyClause).count(),
            "embeddings": repo.embedding_counts(),
        },
    }


@router.get("/preferences")
def get_preferences(db: Session = Depends(get_db)) -> dict[str, Any]:
    pref = ensure_preferences(db)
    return {
        "preferred_language": pref.preferred_language,
        "timezone": pref.timezone,
        "currency": pref.currency,
        "show_demo_data": pref.show_demo_data,
        "use_demo_reference_date": pref.use_demo_reference_date,
    }


@router.put("/preferences")
def update_preferences(payload: PreferenceUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    pref = ensure_preferences(db)
    if payload.preferred_language is not None:
        pref.preferred_language = payload.preferred_language
    if payload.show_demo_data is not None:
        pref.show_demo_data = payload.show_demo_data
    if payload.use_demo_reference_date is not None:
        pref.use_demo_reference_date = payload.use_demo_reference_date
    db.commit()
    db.refresh(pref)
    return {
        "preferred_language": pref.preferred_language,
        "timezone": pref.timezone,
        "currency": pref.currency,
        "show_demo_data": pref.show_demo_data,
        "use_demo_reference_date": pref.use_demo_reference_date,
    }


@router.post("/demo/reset")
def reset_demo_endpoint(db: Session = Depends(get_db)) -> dict[str, Any]:
    counts = seed_demo_data(db, reset_existing_demo=True)
    return {"status": "demo_data_reset", "counts": counts}


@router.get("/dashboard")
def get_dashboard(
    category: str | None = None,
    seller: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    pref = ensure_preferences(db)
    query = db.query(Purchase)
    if not pref.show_demo_data:
        query = query.filter(Purchase.is_demo.is_(False))
    if category:
        query = query.filter(Purchase.category == category)
    if seller:
        query = query.filter(Purchase.seller_name == seller)

    purchases = query.order_by(Purchase.purchase_date.desc(), Purchase.id.desc()).all()
    deadline_service = DeadlineService(settings.app_timezone)

    total_value = 0.0
    active_returns = 0
    active_replacements = 0
    active_warranties = 0
    expiring_soon_count = 0
    approaching_value = 0.0
    upcoming_deadlines: list[dict[str, Any]] = []
    category_breakdown: dict[str, dict[str, Any]] = {}

    for p in purchases:
        ref_date = _effective_reference_date(db, settings, is_demo_purchase=p.is_demo)
        amt = float(p.purchase_amount)
        total_value += amt

        cat_entry = category_breakdown.setdefault(p.category, {"category": p.category, "count": 0, "value": 0.0})
        cat_entry["count"] += 1
        cat_entry["value"] = round(cat_entry["value"] + amt, 2)

        windows = deadline_service.calculate_all_windows(p, reference_date=ref_date)
        ret = windows["return"]
        rep = windows["replacement"]
        war = windows["warranty"]

        if ret.status in {"window_open", "closing_today"}:
            active_returns += 1
        if rep.status in {"window_open", "closing_today"}:
            active_replacements += 1
        if war.status in {"window_open", "closing_today"}:
            active_warranties += 1

        has_approaching = False
        for w_name, w in windows.items():
            if w.status in {"window_open", "closing_today"} and w.days_remaining is not None:
                limit_days = 15 if w_name == "warranty" else 14
                if w.days_remaining <= limit_days:
                    has_approaching = True
                    upcoming_deadlines.append(
                        {
                            "purchase_id": p.id,
                            "product_name": p.product_name,
                            "seller_name": p.seller_name,
                            "category": p.category,
                            "purchase_amount": amt,
                            "window_type": w_name,
                            "status": w.status,
                            "deadline_date": w.deadline_date.isoformat() if w.deadline_date else None,
                            "days_remaining": w.days_remaining,
                        }
                    )
        if has_approaching:
            expiring_soon_count += 1
            approaching_value += amt

    upcoming_deadlines.sort(key=lambda item: (item["days_remaining"] if item["days_remaining"] is not None else 9999))

    recent_serialized = [
        _serialize_purchase(
            p,
            deadline_service,
            _effective_reference_date(db, settings, is_demo_purchase=p.is_demo),
        )
        for p in purchases[:6]
    ]

    return {
        "reference_date": settings.demo_reference_date.isoformat() if pref.use_demo_reference_date else datetime.now(settings.tz).date().isoformat(),
        "total_purchases": len(purchases),
        "total_recorded_value": round(total_value, 2),
        "active_return_windows": active_returns,
        "active_replacement_windows": active_replacements,
        "active_warranties": active_warranties,
        "expiring_protection_windows": expiring_soon_count,
        "approaching_deadline_value": round(approaching_value, 2),
        "upcoming_deadlines": upcoming_deadlines[:12],
        "recent_purchases": recent_serialized,
        "category_breakdown": sorted(category_breakdown.values(), key=lambda x: x["value"], reverse=True),
        "available_categories": sorted({p.category for p in db.query(Purchase).all()}),
        "available_sellers": sorted({p.seller_name for p in db.query(Purchase).all()}),
    }


@router.get("/purchases")
def list_purchases(
    search: str | None = None,
    category: str | None = None,
    seller: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    warranty_status: str | None = None,
    return_status: str | None = None,
    sort_by: str = Query(default="recent", pattern="^(recent|deadline|amount_desc|amount_asc)$"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    pref = ensure_preferences(db)
    query = db.query(Purchase)
    if not pref.show_demo_data:
        query = query.filter(Purchase.is_demo.is_(False))
    if category:
        query = query.filter(Purchase.category == category)
    if seller:
        query = query.filter(Purchase.seller_name == seller)
    if date_from:
        query = query.filter(Purchase.purchase_date >= date_from)
    if date_to:
        query = query.filter(Purchase.purchase_date <= date_to)

    rows = query.order_by(Purchase.id.desc()).all()
    deadline_service = DeadlineService(settings.app_timezone)
    items: list[dict[str, Any]] = []

    for p in rows:
        if search:
            q = search.lower()
            hay = f"{p.product_name} {p.brand} {p.category} {p.model_number or ''} {p.seller_name} {p.invoice_reference or ''}".lower()
            if q not in hay:
                continue

        ref_date = _effective_reference_date(db, settings, is_demo_purchase=p.is_demo)
        serialized = _serialize_purchase(p, deadline_service, ref_date)

        if warranty_status and serialized["windows"]["warranty"]["status"] != warranty_status:
            continue
        if return_status:
            ret_st = serialized["windows"]["return"]["status"]
            rep_st = serialized["windows"]["replacement"]["status"]
            if return_status not in {ret_st, rep_st}:
                continue
        items.append(serialized)

    if sort_by == "deadline":
        def min_open_days(item: dict[str, Any]) -> int:
            vals = []
            for key in ("return", "replacement", "warranty"):
                w = item["windows"][key]
                if w["days_remaining"] is not None and w["days_remaining"] >= 0:
                    vals.append(w["days_remaining"])
            return min(vals) if vals else 999999
        items.sort(key=min_open_days)
    elif sort_by == "amount_desc":
        items.sort(key=lambda i: i["purchase_amount"], reverse=True)
    elif sort_by == "amount_asc":
        items.sort(key=lambda i: i["purchase_amount"])

    return {"total": len(items), "items": items}


@router.post("/purchases", status_code=201)
def create_purchase(
    payload: PurchaseCreate,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    seller_obj = db.query(Seller).filter(Seller.name == payload.seller_name).first()
    if seller_obj is None:
        seller_obj = Seller(name=payload.seller_name, seller_type="custom", pickup_available=True, is_demo=False)
        db.add(seller_obj)
        db.flush()

    actual_today = datetime.now(settings.tz).date()
    p_date = payload.purchase_date or actual_today
    d_date = payload.delivery_date

    # Link matching product or create a user-scoped product entry
    product_obj = None
    if payload.product_id:
        product_obj = db.query(Product).filter(Product.id == payload.product_id).first()
    if product_obj is None:
        product_obj = (
            db.query(Product)
            .filter(Product.name == payload.product_name, Product.seller_id == seller_obj.id)
            .first()
        )
    if product_obj is None:
        product_obj = Product(
            name=payload.product_name,
            brand=payload.brand,
            category=payload.category,
            model_number=payload.model_number,
            description=f"{payload.brand} {payload.product_name} ({payload.category})",
            seller_id=seller_obj.id,
            default_price=Decimal(str(round(payload.purchase_amount, 2))),
            return_duration_days=payload.return_duration_days,
            return_counting_basis=payload.return_counting_basis,
            replacement_duration_days=payload.replacement_duration_days,
            replacement_counting_basis=payload.replacement_counting_basis,
            warranty_duration_months=payload.warranty_duration_months,
            warranty_provider=payload.warranty_provider or payload.brand,
            is_demo=False,
        )
        db.add(product_obj)
        db.flush()

    purchase = Purchase(
        product_id=product_obj.id,
        product_name=payload.product_name,
        brand=payload.brand,
        category=payload.category,
        model_number=payload.model_number,
        seller_id=seller_obj.id,
        seller_name=payload.seller_name,
        purchase_amount=Decimal(str(round(payload.purchase_amount, 2))),
        currency=payload.currency,
        purchase_date=p_date,
        delivery_date=d_date,
        invoice_reference=payload.invoice_reference,
        order_reference=payload.order_reference,
        return_duration_days=payload.return_duration_days,
        return_counting_basis=payload.return_counting_basis,
        replacement_duration_days=payload.replacement_duration_days,
        replacement_counting_basis=payload.replacement_counting_basis,
        warranty_duration_months=payload.warranty_duration_months,
        warranty_start_date=payload.warranty_start_date or d_date or p_date,
        warranty_provider=payload.warranty_provider or payload.brand,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(purchase)
    db.flush()

    if payload.invoice_reference or payload.invoice_filename:
        db.add(
            Invoice(
                purchase_id=purchase.id,
                filename=payload.invoice_filename or f"{payload.invoice_reference or 'receipt'}.txt",
                file_type="pdf" if (payload.invoice_filename or "").endswith(".pdf") else "text",
                extracted_seller=payload.seller_name,
                extracted_product=payload.product_name,
                extracted_price=Decimal(str(round(payload.purchase_amount, 2))),
                extracted_date=p_date,
                extracted_invoice_number=payload.invoice_reference,
                extracted_order_number=payload.order_reference,
                extraction_status="user_confirmed",
                raw_excerpt_redacted=payload.invoice_excerpt_redacted,
                is_demo=False,
            )
        )

    db.commit()
    db.refresh(purchase)
    deadline_service = DeadlineService(settings.app_timezone)
    return _serialize_purchase(purchase, deadline_service, actual_today)


@router.get("/purchases/{purchase_id}")
def get_purchase_detail(
    purchase_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
    if purchase is None:
        raise HTTPException(status_code=404, detail="Purchase not found")

    deadline_service = DeadlineService(settings.app_timezone)
    ref_date = _effective_reference_date(db, settings, is_demo_purchase=purchase.is_demo)
    data = _serialize_purchase(purchase, deadline_service, ref_date)

    invoices = [
        {
            "id": inv.id,
            "filename": inv.filename,
            "file_type": inv.file_type,
            "extracted_seller": inv.extracted_seller,
            "extracted_product": inv.extracted_product,
            "extracted_price": float(inv.extracted_price) if inv.extracted_price is not None else None,
            "extracted_date": inv.extracted_date.isoformat() if inv.extracted_date else None,
            "extracted_invoice_number": inv.extracted_invoice_number,
            "extracted_order_number": inv.extracted_order_number,
            "extraction_status": inv.extraction_status,
            "raw_excerpt_redacted": inv.raw_excerpt_redacted,
        }
        for inv in purchase.invoices
    ]

    clauses = (
        db.query(PolicyClause)
        .filter(
            PolicyClause.seller_name.in_([purchase.seller_name, "All Sellers"]),
            PolicyClause.category.in_([purchase.category, "All", "General"]),
        )
        .order_by(PolicyClause.id.asc())
        .all()
    )
    associated_policies = [
        {
            "clause_id": c.id,
            "clause_code": c.clause_code,
            "section_title": c.section_title,
            "clause_type": c.clause_type,
            "remedy_type": c.remedy_type,
            "seller_name": c.seller_name,
            "source_page": c.source_page,
            "document_title": c.document.title if c.document else "",
            "policy_version": c.document.policy_version if c.document else "",
            "content": c.content,
        }
        for c in clauses[:15]
    ]

    data["invoices"] = invoices
    data["associated_policies"] = associated_policies
    data["reminders"] = [
        {
            "id": r.id,
            "title": r.title,
            "reminder_type": r.reminder_type,
            "due_date": r.due_date.isoformat(),
            "is_completed": r.is_completed,
        }
        for r in purchase.reminders
    ]
    return data


@router.put("/purchases/{purchase_id}")
def update_purchase(
    purchase_id: int,
    payload: PurchaseUpdate,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
    if purchase is None:
        raise HTTPException(status_code=404, detail="Purchase not found")

    update_data = payload.model_dump(exclude_unset=True)
    if "purchase_amount" in update_data and update_data["purchase_amount"] is not None:
        update_data["purchase_amount"] = Decimal(str(round(update_data["purchase_amount"], 2)))
    for field_name, val in update_data.items():
        setattr(purchase, field_name, val)

    db.commit()
    db.refresh(purchase)
    deadline_service = DeadlineService(settings.app_timezone)
    ref_date = _effective_reference_date(db, settings, is_demo_purchase=purchase.is_demo)
    return _serialize_purchase(purchase, deadline_service, ref_date)


@router.delete("/purchases/{purchase_id}")
def delete_purchase(purchase_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
    if purchase is None:
        raise HTTPException(status_code=404, detail="Purchase not found")
    db.delete(purchase)
    db.commit()
    return {"status": "deleted", "id": purchase_id}


@router.post("/invoices/preview")
async def preview_invoice(
    file: UploadFile | None = File(default=None),
    receipt_text: str | None = Form(default=None),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    parser = InvoiceParserService()
    if file is not None:
        content = await file.read()
        return parser.parse_uploaded_file(file.filename or "invoice.pdf", content, max_bytes=settings.max_upload_bytes)
    if receipt_text and receipt_text.strip():
        return {
            "status": "parsed",
            "message": "Digital receipt parsed. Please review and confirm fields before saving.",
            "filename": "pasted_receipt.txt",
            "extracted": parser.extract_fields_from_text(receipt_text[:15000]),
        }
    raise HTTPException(status_code=400, detail="Provide either an invoice file (.pdf/.txt) or receipt_text.")


@router.post("/invoices/preview-text")
def preview_invoice_text(payload: TextReceiptPreviewRequest) -> dict[str, Any]:
    parser = InvoiceParserService()
    return {
        "status": "parsed",
        "message": "Digital receipt parsed. Please review and confirm fields before saving.",
        "filename": "pasted_receipt.txt",
        "extracted": parser.extract_fields_from_text(payload.receipt_text),
    }


@router.get("/warranties")
def list_warranties(
    status: str | None = Query(default=None, pattern="^(active|expiring|expired|missing_information|unavailable)$"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    pref = ensure_preferences(db)
    query = db.query(Purchase)
    if not pref.show_demo_data:
        query = query.filter(Purchase.is_demo.is_(False))
    purchases = query.order_by(Purchase.id.asc()).all()
    deadline_service = DeadlineService(settings.app_timezone)

    items: list[dict[str, Any]] = []
    for p in purchases:
        ref_date = _effective_reference_date(db, settings, is_demo_purchase=p.is_demo)
        w = deadline_service.calculate_warranty_window(p, reference_date=ref_date)

        # Compute clean filter bucket
        if w.status in {"window_open", "closing_today"}:
            bucket = "expiring" if (w.days_remaining is not None and w.days_remaining <= 30) else "active"
        elif w.status == "expired":
            bucket = "expired"
        else:
            bucket = w.status

        if status:
            if status == "active" and bucket not in {"active", "expiring"}:
                continue
            if status != "active" and bucket != status:
                continue

        seller_obj = p.seller
        items.append(
            {
                "purchase_id": p.id,
                "product_name": p.product_name,
                "brand": p.brand,
                "category": p.category,
                "seller_name": p.seller_name,
                "purchase_date": p.purchase_date.isoformat() if p.purchase_date else None,
                "warranty_start_date": w.start_date.isoformat() if w.start_date else None,
                "warranty_expiry_date": w.deadline_date.isoformat() if w.deadline_date else None,
                "warranty_duration_months": p.warranty_duration_months,
                "days_remaining": w.days_remaining,
                "status": w.status,
                "filter_bucket": bucket,
                "warranty_provider": p.warranty_provider or p.brand,
                "invoice_reference": p.invoice_reference,
                "service_contact": {
                    "email": seller_obj.support_email if seller_obj else None,
                    "phone": seller_obj.support_phone if seller_obj else None,
                    "url": seller_obj.support_url if seller_obj else None,
                },
            }
        )

    items.sort(key=lambda i: (i["days_remaining"] if i["days_remaining"] is not None else 999999))
    return {"total": len(items), "items": items}


@router.get("/reminders")
def list_reminders(db: Session = Depends(get_db)) -> dict[str, Any]:
    pref = ensure_preferences(db)
    query = db.query(Reminder)
    if not pref.show_demo_data:
        query = query.filter(Reminder.is_demo.is_(False))
    rows = query.order_by(Reminder.is_completed.asc(), Reminder.due_date.asc()).all()
    return {
        "total": len(rows),
        "items": [
            {
                "id": r.id,
                "purchase_id": r.purchase_id,
                "product_name": r.purchase.product_name if r.purchase else None,
                "title": r.title,
                "reminder_type": r.reminder_type,
                "due_date": r.due_date.isoformat(),
                "notes": r.notes,
                "is_completed": r.is_completed,
                "is_demo": r.is_demo,
            }
            for r in rows
        ],
    }


@router.post("/reminders", status_code=201)
def create_reminder(payload: ReminderCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if payload.purchase_id is not None:
        p = db.query(Purchase).filter(Purchase.id == payload.purchase_id).first()
        if p is None:
            raise HTTPException(status_code=404, detail="Purchase not found")
    rem = Reminder(
        purchase_id=payload.purchase_id,
        title=payload.title,
        reminder_type=payload.reminder_type,
        due_date=payload.due_date,
        notes=payload.notes,
        is_completed=False,
        is_demo=False,
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return {
        "id": rem.id,
        "purchase_id": rem.purchase_id,
        "title": rem.title,
        "reminder_type": rem.reminder_type,
        "due_date": rem.due_date.isoformat(),
        "notes": rem.notes,
        "is_completed": rem.is_completed,
        "is_demo": rem.is_demo,
    }


@router.patch("/reminders/{reminder_id}")
def update_reminder(reminder_id: int, payload: ReminderUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if rem is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rem, k, v)
    db.commit()
    db.refresh(rem)
    return {
        "id": rem.id,
        "purchase_id": rem.purchase_id,
        "title": rem.title,
        "reminder_type": rem.reminder_type,
        "due_date": rem.due_date.isoformat(),
        "notes": rem.notes,
        "is_completed": rem.is_completed,
    }


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if rem is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    db.delete(rem)
    db.commit()
    return {"status": "deleted", "id": reminder_id}


@router.get("/reminders/{reminder_id}/ics")
def export_reminder_ics(reminder_id: int, db: Session = Depends(get_db)) -> Response:
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if rem is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    dt_str = rem.due_date.strftime("%Y%m%d")
    next_day = (rem.due_date + timedelta(days=1)).strftime("%Y%m%d")
    summary = rem.title.replace("\n", " ").replace(",", "\\,")
    desc = (rem.notes or "ReturnRadar purchase protection reminder").replace("\n", "\\n").replace(",", "\\,")
    ics_content = "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//ReturnRadar//Purchase Protection//EN",
            "BEGIN:VEVENT",
            f"UID:returnradar-rem-{rem.id}@returnradar.local",
            f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART;VALUE=DATE:{dt_str}",
            f"DTEND;VALUE=DATE:{next_day}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{desc}",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
    )
    return Response(
        content=ics_content,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="returnradar-reminder-{rem.id}.ics"'},
    )
