"""Order search and the stuck-shipment flag. No HTTP here — views and the API call these."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.conf import settings
from django.db.models import QuerySet

from core.clock import as_of as default_as_of
from orders.models import Customer, Order, OrderStatus

ORDER_ID_RE = re.compile(r"^DB\d{4,}$", re.IGNORECASE)
AWB_RE = re.compile(r"^[A-Z]{2}\d{6,}$", re.IGNORECASE)
PHONE_RE = re.compile(r"^(?:\+?91|0)?([6-9]\d{9})$")   # Indian mobile, optional +91 / 0


class InvalidQuery(ValueError):
    """The search text is not a phone number, order ID or AWB."""


@dataclass
class SearchResult:
    match_type: str                    # "phone" | "order_id" | "awb"
    customer: Customer
    orders: list[Order]                # newest first
    stuck_ids: set[str] = field(default_factory=set)


def classify(query: str) -> tuple[str, str]:
    """Work out what the agent typed. Order ID is checked first ('DB10231' is not an AWB)."""
    q = query.strip()
    if ORDER_ID_RE.match(q):
        return "order_id", q.upper()
    if AWB_RE.match(q):
        return "awb", q.upper()
    phone = PHONE_RE.match(re.sub(r"[\s\-()]", "", q))
    if phone:
        return "phone", phone.group(1)
    raise InvalidQuery("Enter a 10-digit phone number, an order ID (e.g. DB10231) or an AWB (e.g. DL883201).")


def search(query: str, as_of: datetime | None = None) -> SearchResult | None:
    """All of the customer's orders, newest first, found by phone, order ID or AWB.

    Each lookup is one indexed query: order_id = primary key, awb = unique index,
    phone = (customer_phone, created_at DESC) index, which also returns rows already sorted.
    """
    match_type, value = classify(query)
    if match_type == "phone":
        customer = Customer.objects.filter(phone=value).first()
    else:
        lookup = {"order_id": value} if match_type == "order_id" else {"awb": value}
        order = Order.objects.select_related("customer").filter(**lookup).first()
        customer = order.customer if order else None
    if customer is None:
        return None

    orders = list(customer.orders.order_by("-created_at"))
    now = as_of or default_as_of()
    return SearchResult(match_type, customer, orders,
                        stuck_ids={o.order_id for o in orders if is_stuck(o, now)})


def stuck_cutoff(as_of: datetime) -> datetime:
    return as_of - timedelta(days=settings.STUCK_AFTER_DAYS)


def is_stuck(order: Order, as_of: datetime) -> bool:
    """Shipped more than STUCK_AFTER_DAYS (7) days ago and still not delivered."""
    return (order.status == OrderStatus.SHIPPED and order.shipped_at is not None
            and order.shipped_at < stuck_cutoff(as_of))


def stuck_shipments(as_of: datetime | None = None) -> QuerySet[Order]:
    """Uses the (status, shipped_at) index: equality on status, range on shipped_at."""
    now = as_of or default_as_of()
    return (Order.objects.select_related("customer")
            .filter(status=OrderStatus.SHIPPED, shipped_at__lt=stuck_cutoff(now))
            .order_by("shipped_at"))
