"""Deterministic query language detection and resolution for ReturnRadar.

Supports English ('en'), Hindi ('hi'), Telugu ('te'), and mixed-language queries
(Devanagari+English, Telugu+English, and Romanized Hinglish/Tenglish) without
invoking any prohibited external LLM or translation API.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["en", "hi", "te"]
RequestedLanguage = Literal["auto", "en", "hi", "te"]

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_LATIN_WORD_RE = re.compile(r"\b[A-Za-z]{2,}\b")
_DEVANAGARI_WORD_RE = re.compile(r"[\u0900-\u097F]+")
_TELUGU_WORD_RE = re.compile(r"[\u0C00-\u0C7F]+")

# Curated Romanized Hindi & Telugu function/problem markers for code-mixed Latin queries
_ROMAN_HINDI_MARKERS = {
    "mera", "meri", "mere", "mujhe", "maine", "humara", "hamara", "aap", "kya",
    "nahi", "nahin", "hai", "hain", "ho", "raha", "rahi", "rahe", "gaya", "gayi",
    "kar", "sakta", "sakti", "milega", "milegi", "mil", "hoga", "hogi", "chahiye",
    "kharab", "toot", "tut", "awaaz", "aawaz", "pasand", "galat", "samaan", "wapas",
    "badal", "badalna", "khula", "khol", "diya", "mein", "me", "se", "ko", "ke", "ki",
    "par", "aur", "lekin", "kyun", "kab", "kaise", "aaj", "kal", "kaam", "band",
}

_ROMAN_TELUGU_MARKERS = {
    "naa", "nenu", "naaku", "naku", "meeru", "meeku", "adi", "idi", "emi", "ela",
    "ledu", "ledhu", "undi", "undhi", "avvatam", "avtundi", "avtunda", "ostundi",
    "ostunda", "vastundi", "vastunda", "chesanu", "chesa", "ochindi", "vachindi",
    "raledu", "raatam", "pani", "panicheyatam", "sound", "nachaledu", "nachaledhu",
    "bagoledu", "thappu", "tappu", "vere", "marpu", "marchukovacha", "lo", "ki",
    "kosam", "kani", "kaani", "mariyu", "tarvata", "taruvata", "kotta", "okka",
}

# Words shared with English so they shouldn't alone trigger Hinglish/Tenglish
_SHARED_ENGLISH = {"me", "lo", "sound", "pani"}


@dataclass
class LanguageDetectionResult:
    detected_language: LanguageCode
    response_language: LanguageCode
    language_source: Literal["auto_detected", "manual_override"]
    is_mixed: bool
    confidence_note: str

    def to_dict(self) -> dict[str, object]:
        return {
            "detected_language": self.detected_language,
            "response_language": self.response_language,
            "language_source": self.language_source,
            "is_mixed": self.is_mixed,
            "confidence_note": self.confidence_note,
        }


def detect_query_language(text: str) -> tuple[LanguageCode, bool, str]:
    """Detect dominant language ('en', 'hi', or 'te') and whether the query is code-mixed."""
    cleaned = (text or "").strip()
    if not cleaned:
        return "en", False, "empty_default_en"

    hi_chars = len(_DEVANAGARI_RE.findall(cleaned))
    te_chars = len(_TELUGU_RE.findall(cleaned))
    hi_words = len(_DEVANAGARI_WORD_RE.findall(cleaned))
    te_words = len(_TELUGU_WORD_RE.findall(cleaned))
    latin_words_raw = _LATIN_WORD_RE.findall(cleaned)
    latin_tokens = {w.lower() for w in latin_words_raw}

    # 1. Native Indic script detection (handles pure & script+English mixed queries)
    if hi_chars > 0 or te_chars > 0:
        has_latin = len(latin_words_raw) > 0
        if hi_chars >= te_chars:
            # In mixed Devanagari + English product/model queries, Hindi is the user's primary language
            # unless Devanagari is a single stray character with many English words.
            if hi_words >= 2 or hi_chars >= 4 or len(latin_words_raw) <= 2:
                return "hi", has_latin, "devanagari_dominant" if has_latin else "devanagari_script"
        else:
            if te_words >= 2 or te_chars >= 4 or len(latin_words_raw) <= 2:
                return "te", has_latin, "telugu_dominant" if has_latin else "telugu_script"

    # 2. Romanized Hinglish / Tenglish detection
    hi_hits = len((latin_tokens & _ROMAN_HINDI_MARKERS) - _SHARED_ENGLISH)
    te_hits = len((latin_tokens & _ROMAN_TELUGU_MARKERS) - _SHARED_ENGLISH)

    # Allow 1 strong unmistakable marker if accompanied by another marker (including shared like 'me')
    hi_total = len(latin_tokens & _ROMAN_HINDI_MARKERS)
    te_total = len(latin_tokens & _ROMAN_TELUGU_MARKERS)

    if hi_hits >= 2 and hi_total > te_total:
        return "hi", True, "romanized_hindi_mixed"
    if te_hits >= 2 and te_total > hi_total:
        return "te", True, "romanized_telugu_mixed"
    if hi_hits == 1 and hi_total >= 2 and hi_total > te_total:
        return "hi", True, "romanized_hindi_mixed"
    if te_hits == 1 and te_total >= 2 and te_total > hi_total:
        return "te", True, "romanized_telugu_mixed"

    return "en", False, "english_latin"


def resolve_response_language(
    query: str,
    requested_language: str | None = "auto",
) -> LanguageDetectionResult:
    """Resolve response language: honor manual override if set, otherwise auto-detect from query."""
    detected, is_mixed, note = detect_query_language(query)
    req = (requested_language or "auto").strip().lower()
    if req in {"en", "hi", "te"}:
        return LanguageDetectionResult(
            detected_language=detected,
            response_language=req,  # type: ignore[arg-type]
            language_source="manual_override",
            is_mixed=is_mixed,
            confidence_note=note,
        )
    return LanguageDetectionResult(
        detected_language=detected,
        response_language=detected,
        language_source="auto_detected",
        is_mixed=is_mixed,
        confidence_note=note,
    )
