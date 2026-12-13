"""Helpers to keep personal data out of logs and LLM prompts."""

from __future__ import annotations

import re

# Order matters: phones first, so a 10-digit phone is not half-matched as a pincode.
_REDACTIONS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"), "[phone]"),
    (re.compile(r"\b[A-Za-z]{2}\d{6,}\b"), "[awb]"),
    (re.compile(r"(?<!\d)\d{6}(?!\d)"), "[pincode]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[email]"),
]


def mask_phone(phone: str) -> str:
    """'9876500011' -> '98765***11'. Short/odd values are fully masked."""
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if len(digits) < 7:
        return "****"
    return f"{digits[:5]}{'*' * (len(digits) - 7)}{digits[-2:]}"


def redact(text: str) -> str:
    """Replace phone numbers, AWBs, pincodes and emails with placeholders before the text
    goes to an LLM. Order IDs (DB10231) are kept: they are not personal data."""
    for pattern, placeholder in _REDACTIONS:
        text = pattern.sub(placeholder, text)
    return text
