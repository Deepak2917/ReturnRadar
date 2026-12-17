"""Database seeding and safe demo-data reset service."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import (
    Invoice,
    IssueExemplar,
    PolicyClause,
    PolicyCondition,
    PolicyDocument,
    Product,
    Purchase,
    Reminder,
    Seller,
    SupportRecord,
    UserPreference,
)
from app.services.seed_data_catalog import (
    POLICY_DOCUMENTS_DATA,
    PRODUCTS_DATA,
    PURCHASES_DATA,
    SELLERS_DATA,
)
from app.services.seed_policies_data import ISSUE_EXEMPLARS_SEED, build_policy_clauses_seed
from app.utils.text_utils import sha256_text


def ensure_preferences(db: Session) -> UserPreference:
    pref = db.query(UserPreference).first()
    if pref is None:
        pref = UserPreference(
            preferred_language="auto",
            timezone="Asia/Kolkata",
            currency="INR",
            show_demo_data=True,
            use_demo_reference_date=True,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def seed_demo_data(db: Session, reset_existing_demo: bool = False) -> dict[str, int]:
    """Populate synthetic demonstration records. Preserves all real user records (is_demo=False)."""
    ensure_preferences(db)

    if reset_existing_demo:
        # Delete demo records safely in dependency order; keep user records (is_demo=False) untouched
        db.query(SupportRecord).filter(SupportRecord.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(Reminder).filter(Reminder.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(Invoice).filter(Invoice.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(Purchase).filter(Purchase.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(PolicyClause).filter(PolicyClause.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(PolicyDocument).filter(PolicyDocument.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(Product).filter(Product.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(Seller).filter(Seller.is_demo.is_(True)).delete(synchronize_session=False)
        db.query(IssueExemplar).filter(IssueExemplar.is_demo.is_(True)).delete(synchronize_session=False)
        db.commit()

    # Check if demo data already exists — if so, still sync any newly added policy docs/clauses idempotently
    if db.query(Purchase).filter(Purchase.is_demo.is_(True)).count() > 0:
        seller_by_name = {s.name: s for s in db.query(Seller).all()}
        doc_by_key: dict[str, PolicyDocument] = {}
        existing_docs_by_source = {d.source_name: d for d in db.query(PolicyDocument).all()}
        for d in POLICY_DOCUMENTS_DATA:
            if d["source"] in existing_docs_by_source:
                doc_by_key[d["key"]] = existing_docs_by_source[d["source"]]
            else:
                seller_obj = seller_by_name.get(d["seller"])
                doc = PolicyDocument(
                    title=d["title"],
                    seller_id=seller_obj.id if seller_obj else None,
                    seller_name=d["seller"],
                    document_type=d["doc_type"],
                    policy_version=d["version"],
                    language=d.get("language", "en"),
                    effective_date=d["effective_date"],
                    source_name=d["source"],
                    is_demo=True,
                )
                db.add(doc)
                db.flush()
                doc_by_key[d["key"]] = doc

        existing_codes = {row[0] for row in db.query(PolicyClause.clause_code).all()}
        for c in build_policy_clauses_seed():
            if c["clause_code"] in existing_codes:
                continue
            doc_obj = doc_by_key[c["doc_key"]]
            clause = PolicyClause(
                document_id=doc_obj.id,
                clause_code=c["clause_code"],
                section_title=c["section_title"],
                clause_type=c["clause_type"],
                category=c["category"],
                product_scope=c["product_scope"],
                seller_name=c["seller_name"],
                remedy_type=c["remedy_type"],
                language=c.get("language", "en"),
                content=c["content"],
                source_page=c["source_page"],
                duration_value=c["duration_value"],
                duration_unit=c["duration_unit"],
                counting_basis=c["counting_basis"],
                is_mandatory_exception=c["is_mandatory_exception"],
                parent_clause_code=c["parent_clause_code"],
                related_clause_codes=c["related_clause_codes"],
                content_hash=sha256_text(c["content"]),
                is_demo=True,
            )
            db.add(clause)
            db.flush()
            for idx, (ckey, clabel, expected, effect) in enumerate(c["conditions"], start=1):
                db.add(
                    PolicyCondition(
                        clause_id=clause.id,
                        condition_key=ckey,
                        condition_label=clabel,
                        expected_value=expected,
                        effect=effect,
                        priority=idx,
                    )
                )
        db.commit()
        return {
            "sellers": db.query(Seller).count(),
            "products": db.query(Product).count(),
            "purchases": db.query(Purchase).count(),
            "policy_documents": db.query(PolicyDocument).count(),
            "policy_clauses": db.query(PolicyClause).count(),
            "issue_exemplars": db.query(IssueExemplar).count(),
            "reminders": db.query(Reminder).count(),
        }

    # 1. Sellers
    seller_by_name: dict[str, Seller] = {}
    for s in SELLERS_DATA:
        existing = db.query(Seller).filter(Seller.name == s["name"]).first()
        if existing:
            seller_by_name[s["name"]] = existing
        else:
            obj = Seller(**s, is_demo=True)
            db.add(obj)
            db.flush()
            seller_by_name[s["name"]] = obj

    # 2. Products
    product_by_sku: dict[str, Product] = {}
    for p in PRODUCTS_DATA:
        seller_obj = seller_by_name.get(p["seller"])
        obj = Product(
            name=p["name"],
            brand=p["brand"],
            category=p["category"],
            model_number=p["model_number"],
            sku=p["sku"],
            description=p["description"],
            seller_id=seller_obj.id if seller_obj else None,
            default_price=Decimal(str(p["price"])),
            return_duration_days=p["ret"],
            return_counting_basis=p["ret_basis"],
            replacement_duration_days=p["rep"],
            replacement_counting_basis=p["rep_basis"],
            warranty_duration_months=p["war"],
            warranty_provider=p["war_provider"],
            is_demo=True,
        )
        db.add(obj)
        db.flush()
        product_by_sku[p["sku"]] = obj

    # 3. Purchases + sample digital invoice records + reminders
    for item in PURCHASES_DATA:
        prod = product_by_sku[item["sku"]]
        seller_obj = db.query(Seller).filter(Seller.id == prod.seller_id).first()
        seller_name = seller_obj.name if seller_obj else "Unknown"
        purchase = Purchase(
            product_id=prod.id,
            product_name=prod.name,
            brand=prod.brand,
            category=prod.category,
            model_number=prod.model_number,
            seller_id=prod.seller_id,
            seller_name=seller_name,
            purchase_amount=Decimal(str(item["amount"])),
            currency="INR",
            purchase_date=item["purchase_date"],
            delivery_date=item["delivery_date"],
            invoice_reference=item["invoice_ref"],
            order_reference=item["order_ref"],
            return_duration_days=prod.return_duration_days,
            return_counting_basis=prod.return_counting_basis,
            replacement_duration_days=prod.replacement_duration_days,
            replacement_counting_basis=prod.replacement_counting_basis,
            warranty_duration_months=prod.warranty_duration_months,
            warranty_start_date=item["delivery_date"] or item["purchase_date"],
            warranty_provider=prod.warranty_provider,
            notes=item["notes"],
            is_demo=True,
        )
        db.add(purchase)
        db.flush()

        # Sample synthetic digital invoice metadata
        db.add(
            Invoice(
                purchase_id=purchase.id,
                filename=f"{item['invoice_ref']}.pdf",
                file_type="pdf",
                extracted_seller=seller_name,
                extracted_product=prod.name,
                extracted_price=Decimal(str(item["amount"])),
                extracted_date=item["purchase_date"],
                extracted_invoice_number=item["invoice_ref"],
                extracted_order_number=item["order_ref"],
                extraction_status="demo_seeded",
                raw_excerpt_redacted=f"Demo Invoice | Seller: {seller_name} | Item: {prod.name} | Amount: INR {item['amount']}",
                is_demo=True,
            )
        )

        # Auto-create relevant reminders for upcoming windows around 2026-12-16
        base_dt = item["delivery_date"] or item["purchase_date"]
        if prod.replacement_duration_days and base_dt:
            rep_due = base_dt + timedelta(days=prod.replacement_duration_days)
            if rep_due >= date(2026, 12, 16):
                db.add(
                    Reminder(
                        purchase_id=purchase.id,
                        title=f"{prod.name} replacement window closes",
                        reminder_type="replacement",
                        due_date=rep_due,
                        notes=f"Seller: {seller_name} | {prod.replacement_duration_days}-day replacement limit.",
                        is_completed=False,
                        is_demo=True,
                    )
                )
        if prod.return_duration_days and prod.return_duration_days > 0 and base_dt:
            ret_due = base_dt + timedelta(days=prod.return_duration_days)
            if date(2026, 12, 16) <= ret_due <= date(2027, 1, 15):
                db.add(
                    Reminder(
                        purchase_id=purchase.id,
                        title=f"{prod.name} return/exchange deadline",
                        reminder_type="return",
                        due_date=ret_due,
                        notes=f"Seller: {seller_name} | {prod.return_duration_days}-day return/exchange window.",
                        is_completed=False,
                        is_demo=True,
                    )
                )

    # Specific warranty expiring soon reminder (VayuPure HEPA Air Purifier -> 2026-12-28)
    vayupure = db.query(Purchase).filter(Purchase.invoice_reference == "INV-BC-2025-4410").first()
    if vayupure:
        db.add(
            Reminder(
                purchase_id=vayupure.id,
                title="VayuPure HEPA Air Purifier 12-month warranty expires",
                reminder_type="warranty",
                due_date=date(2026, 12, 28),
                notes="Inspect motor noise or sensor performance before 12-month warranty closes.",
                is_completed=False,
                is_demo=True,
            )
        )

    # 4. Policy Documents
    doc_by_key: dict[str, PolicyDocument] = {}
    for d in POLICY_DOCUMENTS_DATA:
        seller_obj = seller_by_name.get(d["seller"])
        doc = PolicyDocument(
            title=d["title"],
            seller_id=seller_obj.id if seller_obj else None,
            seller_name=d["seller"],
            document_type=d["doc_type"],
            policy_version=d["version"],
            language=d.get("language", "en"),
            effective_date=d["effective_date"],
            source_name=d["source"],
            is_demo=True,
        )
        db.add(doc)
        db.flush()
        doc_by_key[d["key"]] = doc

    # 5. Policy Clauses + Conditions
    for c in build_policy_clauses_seed():
        doc_obj = doc_by_key[c["doc_key"]]
        clause = PolicyClause(
            document_id=doc_obj.id,
            clause_code=c["clause_code"],
            section_title=c["section_title"],
            clause_type=c["clause_type"],
            category=c["category"],
            product_scope=c["product_scope"],
            seller_name=c["seller_name"],
            remedy_type=c["remedy_type"],
            language=c.get("language", "en"),
            content=c["content"],
            source_page=c["source_page"],
            duration_value=c["duration_value"],
            duration_unit=c["duration_unit"],
            counting_basis=c["counting_basis"],
            is_mandatory_exception=c["is_mandatory_exception"],
            parent_clause_code=c["parent_clause_code"],
            related_clause_codes=c["related_clause_codes"],
            content_hash=sha256_text(c["content"]),
            is_demo=True,
        )
        db.add(clause)
        db.flush()

        for idx, (ckey, clabel, expected, effect) in enumerate(c["conditions"], start=1):
            db.add(
                PolicyCondition(
                    clause_id=clause.id,
                    condition_key=ckey,
                    condition_label=clabel,
                    expected_value=expected,
                    effect=effect,
                    priority=idx,
                )
            )

    # 6. Multilingual Issue Exemplars
    for cat, lang, text, hint in ISSUE_EXEMPLARS_SEED:
        db.add(
            IssueExemplar(
                issue_category=cat,
                language=lang,
                example_text=text,
                remedy_hint=hint,
                content_hash=sha256_text(text),
                is_demo=True,
            )
        )

    db.commit()
    return {
        "sellers": db.query(Seller).count(),
        "products": db.query(Product).count(),
        "purchases": db.query(Purchase).count(),
        "policy_documents": db.query(PolicyDocument).count(),
        "policy_clauses": db.query(PolicyClause).count(),
        "issue_exemplars": db.query(IssueExemplar).count(),
        "reminders": db.query(Reminder).count(),
    }


def export_synthetic_snapshots(data_root: Path) -> None:
    """Write readable JSON snapshots of synthetic catalog and policies to data/."""
    syn_dir = data_root / "synthetic"
    pol_dir = data_root / "policies"
    syn_dir.mkdir(parents=True, exist_ok=True)
    pol_dir.mkdir(parents=True, exist_ok=True)

    (syn_dir / "sellers.json").write_text(json.dumps(SELLERS_DATA, indent=2), encoding="utf-8")
    (syn_dir / "products.json").write_text(json.dumps(PRODUCTS_DATA, indent=2), encoding="utf-8")
    serializable_purchases = [
        {
            **p,
            "purchase_date": p["purchase_date"].isoformat() if p["purchase_date"] else None,
            "delivery_date": p["delivery_date"].isoformat() if p["delivery_date"] else None,
        }
        for p in PURCHASES_DATA
    ]
    (syn_dir / "purchases.json").write_text(json.dumps(serializable_purchases, indent=2), encoding="utf-8")

    serializable_docs = [
        {**d, "effective_date": d["effective_date"].isoformat()} for d in POLICY_DOCUMENTS_DATA
    ]
    (pol_dir / "policy_documents.json").write_text(json.dumps(serializable_docs, indent=2), encoding="utf-8")
    (pol_dir / "policy_clauses.json").write_text(
        json.dumps(build_policy_clauses_seed(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
