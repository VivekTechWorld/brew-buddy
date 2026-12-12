"""Helpers to keep personal data out of logs."""

from __future__ import annotations


def mask_phone(phone: str) -> str:
    """'9876500011' -> '98765****11'. Short/odd values are fully masked."""
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if len(digits) < 7:
        return "****"
    return f"{digits[:5]}{'*' * (len(digits) - 7)}{digits[-2:]}"
