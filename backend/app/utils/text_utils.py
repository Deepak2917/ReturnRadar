"""Text normalization, content hashing, and PII scrubbing utilities."""

from __future__ import annotations

import hashlib
import re


_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?91[-\s]?)?[6-9]\d{9}\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
_PIN_RE = re.compile(r"\bPIN[:\s-]*\d{6}\b", re.IGNORECASE)
_INVOICE_ID_RE = re.compile(r"\b(?:INV|ORD|TXN|GSTIN)[-/:#\s]*[A-Z0-9-]{5,}\b", re.IGNORECASE)


def sha256_text(text: str) -> str:
    """Return deterministic SHA-256 hex digest for normalized text."""
    normalized = " ".join(text.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def redact_pii(text: str) -> str:
    """Remove personal identifiers before sending text to external embedding APIs."""
    cleaned = _EMAIL_RE.sub("[EMAIL]", text)
    cleaned = _PHONE_RE.sub("[PHONE]", cleaned)
    cleaned = _CARD_RE.sub("[CARD]", cleaned)
    cleaned = _PIN_RE.sub("[PIN]", cleaned)
    cleaned = _INVOICE_ID_RE.sub("[REF]", cleaned)
    return " ".join(cleaned.split()).strip()


def tokenize_keywords(text: str) -> set[str]:
    """Tokenize multilingual/ASCII text for deterministic keyword baseline."""
    tokens = re.findall(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", text.lower())
    stopwords = {
        "the", "is", "are", "was", "were", "a", "an", "and", "or", "for", "to",
        "of", "in", "on", "with", "my", "i", "it", "not", "but", "this", "that",
        "can", "will", "from", "have", "has", "do", "does", "did", "me", "what",
    }
    return {t for t in tokens if len(t) > 1 and t not in stopwords}
