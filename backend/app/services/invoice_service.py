"""Deterministic digital PDF invoice and receipt text extraction service.

Uses pypdf text extraction and deterministic regular expressions only.
Never invokes AI OCR models. Safely validates uploads and removes temporary files.
"""

from __future__ import annotations

import os
import re
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from app.utils.text_utils import redact_pii


_SELLER_PATTERNS = [
    re.compile(r"(?:Seller|Sold\s*By|Merchant|Retailer|Store)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{2,80})", re.IGNORECASE),
    re.compile(r"\b(BazaarCart|DeccanElectro|VastraMart|NarmadaHome|KaveriTech Direct|MetroLocal Retail)\b", re.IGNORECASE),
]
_PRODUCT_PATTERNS = [
    re.compile(r"(?:Product|Item|Description|Product\s*Name)\s*[:\-]\s*([A-Za-z0-9 &.+()/-]{3,120})", re.IGNORECASE),
]
_PRICE_PATTERNS = [
    re.compile(r"(?:Total\s*Amount|Grand\s*Total|Amount\s*Paid|Total|Price|MRP|INR|Rs\.?|₹)\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)", re.IGNORECASE),
]
_DATE_PATTERNS = [
    re.compile(r"(?:Invoice\s*Date|Order\s*Date|Purchase\s*Date|Date)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2})", re.IGNORECASE),
    re.compile(r"(?:Invoice\s*Date|Order\s*Date|Purchase\s*Date|Date)\s*[:\-]?\s*(\d{2}[/-]\d{2}[/-]\d{4})", re.IGNORECASE),
    re.compile(r"(?:Invoice\s*Date|Order\s*Date|Purchase\s*Date|Date)\s*[:\-]?\s*(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})", re.IGNORECASE),
]
_INVOICE_NO_PATTERN = re.compile(r"(?:Invoice\s*(?:No|Number|#)|Bill\s*No)\s*[:\-#]*\s*([A-Z0-9-]{4,40})", re.IGNORECASE)
_ORDER_NO_PATTERN = re.compile(r"(?:Order\s*(?:No|Number|ID|#))\s*[:\-#]*\s*([A-Z0-9-]{4,40})", re.IGNORECASE)


def _parse_date_string(raw: str) -> str | None:
    raw = raw.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _parse_decimal_string(raw: str) -> float | None:
    cleaned = raw.replace(",", "").strip()
    try:
        val = Decimal(cleaned)
        if val > 0:
            return float(round(val, 2))
    except InvalidOperation:
        return None
    return None


class InvoiceParserService:
    """Extracts structured purchase fields from digital PDFs or pasted text receipts."""

    ALLOWED_EXTENSIONS = {".pdf", ".txt"}

    def extract_fields_from_text(self, text: str) -> dict[str, Any]:
        """Extract seller, product, price, date, invoice and order numbers deterministically."""
        seller = None
        for pat in _SELLER_PATTERNS:
            m = pat.search(text)
            if m:
                seller = m.group(1).strip().splitlines()[0][:120]
                break

        product = None
        for pat in _PRODUCT_PATTERNS:
            m = pat.search(text)
            if m:
                product = m.group(1).strip().splitlines()[0][:180]
                break

        price = None
        for pat in _PRICE_PATTERNS:
            matches = pat.findall(text)
            if matches:
                # Prefer largest positive amount (usually Grand Total)
                parsed_vals = [_parse_decimal_string(val) for val in matches]
                valid = [v for v in parsed_vals if v is not None]
                if valid:
                    price = max(valid)
                    break

        purchase_date = None
        for pat in _DATE_PATTERNS:
            m = pat.search(text)
            if m:
                purchase_date = _parse_date_string(m.group(1))
                if purchase_date:
                    break

        inv_match = _INVOICE_NO_PATTERN.search(text)
        ord_match = _ORDER_NO_PATTERN.search(text)

        return {
            "seller_name": seller,
            "product_name": product,
            "purchase_amount": price,
            "purchase_date": purchase_date,
            "invoice_reference": inv_match.group(1).strip() if inv_match else None,
            "order_reference": ord_match.group(1).strip() if ord_match else None,
            "redacted_excerpt": redact_pii(text)[:500],
        }

    def parse_uploaded_file(self, filename: str, content_bytes: bytes, max_bytes: int = 5 * 1024 * 1024) -> dict[str, Any]:
        """Validate upload, extract digital text via pypdf without OCR, and clean temp files."""
        safe_name = Path(filename or "invoice.pdf").name
        ext = Path(safe_name).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            return {
                "status": "unsupported_file_type",
                "message": "Only digital .pdf or .txt invoice files are supported.",
                "filename": safe_name,
                "extracted": {},
            }
        if not content_bytes or len(content_bytes) > max_bytes:
            return {
                "status": "invalid_file_size",
                "message": f"File must be non-empty and under {max_bytes // (1024 * 1024)} MB.",
                "filename": safe_name,
                "extracted": {},
            }

        if ext == ".txt":
            text = content_bytes.decode("utf-8", errors="ignore").strip()
            if not text:
                return {
                    "status": "empty_document",
                    "message": "Uploaded text receipt is empty.",
                    "filename": safe_name,
                    "extracted": {},
                }
            return {
                "status": "parsed",
                "message": "Receipt text extracted. Please review and confirm before saving.",
                "filename": safe_name,
                "extracted": self.extract_fields_from_text(text),
            }

        # Validate PDF header signature
        if not content_bytes.lstrip().startswith(b"%PDF"):
            return {
                "status": "invalid_pdf",
                "message": "Uploaded file is not a valid PDF document.",
                "filename": safe_name,
                "extracted": {},
            }

        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(content_bytes)
                tmp_path = tmp.name

            reader = PdfReader(tmp_path)
            pages_text = []
            for page in reader.pages[:10]:
                extracted = page.extract_text() or ""
                if extracted.strip():
                    pages_text.append(extracted)
            combined = "\n".join(pages_text).strip()

            if len(combined) < 15:
                return {
                    "status": "scanned_pdf_manual_required",
                    "message": (
                        "This PDF appears to be scanned or image-only without selectable text. "
                        "Per platform rules, no OCR AI model is used—please enter the purchase details manually."
                    ),
                    "filename": safe_name,
                    "extracted": {},
                }

            return {
                "status": "parsed",
                "message": "Digital PDF invoice extracted. Please verify and edit fields before saving.",
                "filename": safe_name,
                "extracted": self.extract_fields_from_text(combined),
            }
        except Exception:
            return {
                "status": "pdf_parse_error",
                "message": "Unable to read the PDF structure. Please enter purchase details manually.",
                "filename": safe_name,
                "extracted": {},
            }
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
