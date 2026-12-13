"""Suggested-reply templates, one per order situation.

Templates use {placeholders}. The "Polish with AI" feature sends ONLY the template (never the
filled-in values), so no customer data reaches the LLM. Values are filled in locally.
Wording follows the knowledge base: ship in 1–2 business days, deliver in 3–7 (kb-004),
damage reports within 48 h with photo (kb-016), RTO refund 7–10 business days (kb-017).
"""

from __future__ import annotations

import re
from datetime import datetime

from orders.models import Customer, Order, OrderStatus
from orders.services import is_stuck

TEMPLATES = {
    "packed": (
        "Hi {first_name}, thanks for reaching out! Your order {order_id} ({items}) is packed and "
        "will be handed to our courier within 1–2 business days. You'll get the tracking details "
        "as soon as it ships."
    ),
    "shipped": (
        "Hi {first_name}, your order {order_id} shipped on {shipped_date} with {courier} "
        "(AWB {awb}). Delivery usually takes 3–7 business days depending on your pin code, and "
        "you can track it on the {courier} website using the AWB number."
    ),
    "shipped_delayed": (
        "Hi {first_name}, I'm sorry your order {order_id} is taking longer than expected. It "
        "shipped on {shipped_date} with {courier} (AWB {awb}) and hasn't been delivered yet. "
        "I've raised it with {courier} and will update you within 24 hours."
    ),
    "delivered": (
        "Hi {first_name}, our records show order {order_id} was delivered on {delivered_date} by "
        "{courier}. If you didn't receive it, or something arrived damaged, please reply within "
        "48 hours of delivery with a photo and we'll arrange a replacement or refund."
    ),
    "returned": (
        "Hi {first_name}, I'm sorry, order {order_id} couldn't be delivered and was returned to "
        "our warehouse by {courier}. Your refund of ₹{total} will be processed within 7–10 "
        "business days of the return. Would you like us to send it again instead?"
    ),
    "no_order": (
        "Hi {first_name}, thanks for reaching out! We couldn't find an order linked to this "
        "number. Could you share your order ID (it starts with DB) so we can check?"
    ),
}

PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


def template_key(order: Order | None, as_of: datetime) -> str:
    if order is None:
        return "no_order"
    if order.status == OrderStatus.SHIPPED and is_stuck(order, as_of):
        return "shipped_delayed"
    return order.status


def _date(dt: datetime | None) -> str:
    return f"{dt.day} {dt:%b}" if dt else ""


def values_for(customer: Customer, order: Order | None) -> dict[str, str]:
    values = {"first_name": customer.first_name}
    if order:
        values.update(order_id=order.order_id, items=order.items, courier=order.courier or "",
                      awb=order.awb or "", total=f"{order.total:,}",
                      shipped_date=_date(order.shipped_at),
                      delivered_date=_date(order.delivered_at))
    return values


def placeholders(template: str) -> set[str]:
    return set(PLACEHOLDER_RE.findall(template))


def render(template: str, values: dict[str, str]) -> str:
    return PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), template)
