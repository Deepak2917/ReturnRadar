"""SQLAlchemy ORM models for ReturnRadar."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="auto", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    show_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    use_demo_reference_date: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Seller(Base):
    __tablename__ = "sellers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    seller_type: Mapped[str] = mapped_column(String(40), default="marketplace", nullable=False)
    support_email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    support_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    support_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pickup_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    products: Mapped[list["Product"]] = relationship("Product", back_populates="seller")
    purchases: Mapped[list["Purchase"]] = relationship("Purchase", back_populates="seller")
    policy_documents: Mapped[list["PolicyDocument"]] = relationship("PolicyDocument", back_populates="seller")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    model_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sku: Mapped[str | None] = mapped_column(String(80), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    seller_id: Mapped[int | None] = mapped_column(ForeignKey("sellers.id", ondelete="SET NULL"), nullable=True)
    default_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    return_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    return_counting_basis: Mapped[str] = mapped_column(String(30), default="delivery", nullable=False)
    replacement_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    replacement_counting_basis: Mapped[str] = mapped_column(String(30), default="delivery", nullable=False)
    warranty_duration_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    warranty_provider: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    seller: Mapped["Seller | None"] = relationship("Seller", back_populates="products")
    purchases: Mapped[list["Purchase"]] = relationship("Purchase", back_populates="product")
    embeddings: Mapped[list["ProductEmbedding"]] = relationship(
        "ProductEmbedding", back_populates="product", cascade="all, delete-orphan"
    )


class Purchase(Base):
    __tablename__ = "purchases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    model_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    seller_id: Mapped[int | None] = mapped_column(ForeignKey("sellers.id", ondelete="SET NULL"), nullable=True)
    seller_name: Mapped[str] = mapped_column(String(120), nullable=False)
    purchase_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    invoice_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    order_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    return_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    return_counting_basis: Mapped[str] = mapped_column(String(30), default="delivery", nullable=False)
    replacement_duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    replacement_counting_basis: Mapped[str] = mapped_column(String(30), default="delivery", nullable=False)
    warranty_duration_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    warranty_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    warranty_provider: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    product: Mapped["Product | None"] = relationship("Product", back_populates="purchases")
    seller: Mapped["Seller | None"] = relationship("Seller", back_populates="purchases")
    invoices: Mapped[list["Invoice"]] = relationship(
        "Invoice", back_populates="purchase", cascade="all, delete-orphan"
    )
    reminders: Mapped[list["Reminder"]] = relationship(
        "Reminder", back_populates="purchase", cascade="all, delete-orphan"
    )
    support_records: Mapped[list["SupportRecord"]] = relationship(
        "SupportRecord", back_populates="purchase", cascade="all, delete-orphan"
    )


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id", ondelete="CASCADE"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(30), default="pdf", nullable=False)
    extracted_seller: Mapped[str | None] = mapped_column(String(120), nullable=True)
    extracted_product: Mapped[str | None] = mapped_column(String(200), nullable=True)
    extracted_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    extracted_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    extracted_invoice_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    extracted_order_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(40), default="parsed", nullable=False)
    raw_excerpt_redacted: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    purchase: Mapped["Purchase"] = relationship("Purchase", back_populates="invoices")


class PolicyDocument(Base):
    __tablename__ = "policy_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    seller_id: Mapped[int | None] = mapped_column(ForeignKey("sellers.id", ondelete="SET NULL"), nullable=True)
    seller_name: Mapped[str] = mapped_column(String(120), nullable=False)
    document_type: Mapped[str] = mapped_column(String(60), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(40), default="v1.0", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    seller: Mapped["Seller | None"] = relationship("Seller", back_populates="policy_documents")
    clauses: Mapped[list["PolicyClause"]] = relationship(
        "PolicyClause", back_populates="document", cascade="all, delete-orphan"
    )


class PolicyClause(Base):
    __tablename__ = "policy_clauses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("policy_documents.id", ondelete="CASCADE"), nullable=False)
    clause_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    section_title: Mapped[str] = mapped_column(String(180), nullable=False)
    clause_type: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    product_scope: Mapped[str | None] = mapped_column(String(140), nullable=True)
    seller_name: Mapped[str] = mapped_column(String(120), nullable=False)
    remedy_type: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_page: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    duration_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    counting_basis: Mapped[str | None] = mapped_column(String(30), nullable=True)
    is_mandatory_exception: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    parent_clause_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    related_clause_codes: Mapped[str | None] = mapped_column(String(300), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    document: Mapped["PolicyDocument"] = relationship("PolicyDocument", back_populates="clauses")
    conditions: Mapped[list["PolicyCondition"]] = relationship(
        "PolicyCondition", back_populates="clause", cascade="all, delete-orphan"
    )
    embeddings: Mapped[list["PolicyEmbedding"]] = relationship(
        "PolicyEmbedding", back_populates="clause", cascade="all, delete-orphan"
    )


class PolicyCondition(Base):
    __tablename__ = "policy_conditions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("policy_clauses.id", ondelete="CASCADE"), nullable=False)
    condition_key: Mapped[str] = mapped_column(String(80), nullable=False)
    condition_label: Mapped[str] = mapped_column(String(200), nullable=False)
    expected_value: Mapped[str] = mapped_column(String(40), nullable=False)
    effect: Mapped[str] = mapped_column(String(40), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    clause: Mapped["PolicyClause"] = relationship("PolicyClause", back_populates="conditions")


class ProductEmbedding(Base):
    __tablename__ = "product_embeddings"
    __table_args__ = (UniqueConstraint("product_id", "model_id", name="uq_product_embedding_model"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model_id: Mapped[str] = mapped_column(String(120), nullable=False)
    dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    vector_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    product: Mapped["Product"] = relationship("Product", back_populates="embeddings")


class PolicyEmbedding(Base):
    __tablename__ = "policy_embeddings"
    __table_args__ = (UniqueConstraint("clause_id", "model_id", name="uq_policy_embedding_model"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("policy_clauses.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[str] = mapped_column(String(40), nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model_id: Mapped[str] = mapped_column(String(120), nullable=False)
    dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    vector_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    clause: Mapped["PolicyClause"] = relationship("PolicyClause", back_populates="embeddings")


class IssueExemplar(Base):
    __tablename__ = "issue_exemplars"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_category: Mapped[str] = mapped_column(String(80), nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    example_text: Mapped[str] = mapped_column(Text, nullable=False)
    remedy_hint: Mapped[str] = mapped_column(String(60), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dimension: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vector_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    purchase_id: Mapped[int | None] = mapped_column(ForeignKey("purchases.id", ondelete="CASCADE"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    reminder_type: Mapped[str] = mapped_column(String(40), default="custom", nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    purchase: Mapped["Purchase | None"] = relationship("Purchase", back_populates="reminders")


class SupportRecord(Base):
    __tablename__ = "support_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    purchase_id: Mapped[int | None] = mapped_column(ForeignKey("purchases.id", ondelete="CASCADE"), nullable=True)
    issue_category: Mapped[str] = mapped_column(String(80), nullable=False)
    user_query: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    matched_product_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    assessment_status: Mapped[str] = mapped_column(String(60), nullable=False)
    confirmed_conditions_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    purchase: Mapped["Purchase | None"] = relationship("Purchase", back_populates="support_records")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    run_timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    mode: Mapped[str] = mapped_column(String(60), nullable=False)
    dataset_split: Mapped[str] = mapped_column(String(20), default="test", nullable=False)
    total_queries: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False)
    per_language_json: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[str] = mapped_column(Text, nullable=False)
