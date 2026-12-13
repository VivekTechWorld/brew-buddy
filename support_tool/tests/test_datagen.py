"""Data generator: no database needed."""

from collections import Counter
from datetime import datetime, timedelta

from orders.datagen import (PRODUCTS, SAMPLE_ORDERS, SAMPLE_TICKETS, generate_orders,
                            generate_tickets)

AS_OF = datetime(2026, 12, 1, 23, 59, 59)
PRICES = dict(PRODUCTS)


def _orders():
    return generate_orders(AS_OF)


def test_same_seed_same_data():
    assert _orders() == _orders()


def test_size_and_samples_kept_exactly():
    orders = _orders()
    assert len(orders) == 1000
    assert orders[:4] == SAMPLE_ORDERS
    assert len({o["order_id"] for o in orders}) == 1000
    tickets = generate_tickets(orders, AS_OF)
    assert len(tickets) == 150 and tickets[:2] == SAMPLE_TICKETS


def test_status_timeline_is_consistent():
    for o in _orders():
        created = datetime.fromisoformat(o["created_at"])
        shipped = datetime.fromisoformat(o["shipped_at"]) if o["shipped_at"] else None
        delivered = datetime.fromisoformat(o["delivered_at"]) if o["delivered_at"] else None
        assert created <= AS_OF, o["order_id"]
        if o["status"] == "packed":
            assert shipped is None and delivered is None and not o["awb"], o["order_id"]
        else:
            assert shipped and created < shipped <= AS_OF and o["awb"] and o["courier"], o["order_id"]
        if o["status"] in ("shipped", "returned"):
            assert delivered is None, o["order_id"]
        if o["status"] == "delivered":
            assert delivered and shipped < delivered <= AS_OF, o["order_id"]


def test_awbs_unique_and_totals_match_prices():
    orders = _orders()
    awbs = [o["awb"] for o in orders if o["awb"]]
    assert len(awbs) == len(set(awbs))
    for o in orders[4:]:
        total = 0
        for part in o["items"].split("; "):
            name, qty = part.rsplit(" x", 1)
            total += PRICES[name] * int(qty)
        assert total == o["total"], o["order_id"]


def test_data_contains_the_cases_the_tool_must_flag():
    orders = _orders()
    cutoff = AS_OF - timedelta(days=7)
    stuck = [o for o in orders if o["status"] == "shipped"
             and datetime.fromisoformat(o["shipped_at"]) < cutoff]
    assert len(stuck) >= 2
    assert set(Counter(o["status"] for o in orders)) == {"packed", "shipped", "delivered", "returned"}
    tickets = generate_tickets(orders, AS_OF)
    open_per_customer = Counter(t["customer_phone"] for t in tickets if t["status"] == "open")
    assert any(n > 1 for n in open_per_customer.values())
    known = {o["customer_phone"] for o in orders}
    assert all(t["customer_phone"] in known for t in tickets)
