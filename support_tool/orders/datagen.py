"""Generates realistic-looking orders and tickets (seeded, so the output is always the same).

Keeps the 4 sample orders and 2 sample tickets from the brief exactly, adds shipped_at /
delivered_at, and grows the data around them. Pure functions: no database, easy to test.

Timeline rules (also in CLAUDE.md):
  created_at < shipped_at < delivered_at
  packed    -> shipped_at None (ships 12–48 h after ordering)
  shipped   -> shipped_at set, delivered_at None (in transit; ~3% are delayed 9–20 days)
  delivered -> both set (transit 3–7 days, matching kb-004)
  returned  -> RTO: shipped_at set, delivered_at None
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

ORDER_COLUMNS = ["order_id", "customer_phone", "customer_name", "created_at", "status", "courier",
                 "awb", "pincode", "items", "total", "shipped_at", "delivered_at"]
TICKET_COLUMNS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

# From the brief, plus the shipped_at / delivered_at we added.
SAMPLE_ORDERS = [
    {"order_id": "DB10231", "customer_phone": "9876500011", "customer_name": "Asha R",
     "created_at": "2026-11-20T10:12:00", "status": "shipped", "courier": "Delhivery",
     "awb": "DL883201", "pincode": "560034", "items": "Cold Brew 6-pack x1", "total": 540,
     "shipped_at": "2026-11-21T09:30:00", "delivered_at": ""},
    {"order_id": "DB10232", "customer_phone": "9876500022", "customer_name": "Rohit K",
     "created_at": "2026-11-21T14:40:00", "status": "delivered", "courier": "BlueDart",
     "awb": "BD772110", "pincode": "400050", "items": "Beans 250g x2", "total": 798,
     "shipped_at": "2026-11-22T11:00:00", "delivered_at": "2026-11-26T15:20:00"},
    {"order_id": "DB10233", "customer_phone": "9876500011", "customer_name": "Asha R",
     "created_at": "2026-11-25T09:05:00", "status": "packed", "courier": "", "awb": "",
     "pincode": "560034", "items": "Instant Coffee x3", "total": 747,
     "shipped_at": "", "delivered_at": ""},
    {"order_id": "DB10234", "customer_phone": "9876500033", "customer_name": "Meera S",
     "created_at": "2026-11-18T18:22:00", "status": "returned", "courier": "Delhivery",
     "awb": "DL883355", "pincode": "110017", "items": "Cold Brew 6-pack x1", "total": 540,
     "shipped_at": "2026-11-19T12:00:00", "delivered_at": ""},
]
SAMPLE_TICKETS = [
    {"ticket_id": "T501", "customer_phone": "9876500011", "created_at": "2026-11-26T11:00:00",
     "channel": "whatsapp", "message": "where is my order??", "status": "open"},
    {"ticket_id": "T502", "customer_phone": "9876500033", "created_at": "2026-11-26T12:30:00",
     "channel": "email", "message": "I never got my coffee, refund please", "status": "open"},
]

# Products and prices match the knowledge base (kb-012) and the sample totals.
PRODUCTS = [("Cold Brew 6-pack", 540), ("Hazelnut Cold Brew 6-pack", 600),
            ("Beans 250g", 399), ("Instant Coffee", 249)]
PRODUCT_WEIGHTS = [40, 15, 25, 20]
COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("Ecom Express", "EE"), ("XpressBees", "XB")]
COURIER_WEIGHTS = [45, 25, 15, 15]
PINCODES = ["560034", "560076", "560102", "400050", "400076", "400093", "110017", "110092",
            "122002", "201301", "500032", "500081", "600040", "600096", "700091", "411014",
            "380015", "302017", "226010", "682020"]
FIRST_NAMES = ["Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Divya", "Farhan", "Gaurav", "Isha",
               "Karan", "Kavya", "Manish", "Neha", "Nikhil", "Pooja", "Priya", "Rahul", "Riya",
               "Rohan", "Sakshi", "Sameer", "Sana", "Siddharth", "Sneha", "Tanvi", "Varun",
               "Vikram", "Zoya", "Harpreet", "Lakshmi", "Meenakshi", "Naveen", "Deepa", "Imran",
               "Jaya", "Kiran", "Ravi", "Shreya", "Suresh", "Uma"]
CHANNELS = ["whatsapp", "email", "instagram", "phone"]
CHANNEL_WEIGHTS = [50, 30, 10, 10]

MESSAGES = {
    "packed": ["where is my order??", "When will my order ship?", "order kab ship hoga?",
               "I ordered 2 days ago, any update?"],
    "shipped": ["where is my order??", "Tracking hasn't updated for days.", "order kab aayega?",
                "It's been more than a week and it's still not delivered!",
                "mera order abhi tak nahi aaya"],
    "delivered": ["It says delivered but I didn't get anything.",
                  "Got my order but one bottle was leaking."],
    "returned": ["I never got my coffee, refund please", "Why was my order returned?",
                 "refund kab milega?"],
}
FOLLOW_UPS = ["Any update??", "Hello?? Still waiting for a reply.", "koi update?"]

SAMPLE_PHONES = {o["customer_phone"] for o in SAMPLE_ORDERS}
FIRST_GENERATED_ORDER_NUMBER = 10235
FIRST_GENERATED_TICKET_NUMBER = 503


def _iso(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S") if dt else ""


def _customers(rng: random.Random, n: int) -> list[dict]:
    phones: set[str] = set()
    while len(phones) < n:
        phone = f"98765{rng.randint(0, 99999):05d}"
        if phone not in SAMPLE_PHONES:
            phones.add(phone)
    return [{"phone": p, "name": f"{rng.choice(FIRST_NAMES)} {rng.choice('ABCDGJKMNPRSTV')}",
             "pincode": rng.choice(PINCODES)} for p in sorted(phones)]


def _items(rng: random.Random) -> tuple[str, int]:
    n_products = 1 if rng.random() < 0.8 else 2
    chosen = set()
    while len(chosen) < n_products:
        chosen.add(rng.choices(range(len(PRODUCTS)), PRODUCT_WEIGHTS)[0])
    parts, total = [], 0
    for idx in sorted(chosen):
        name, price = PRODUCTS[idx]
        qty = rng.choices([1, 2, 3], [70, 20, 10])[0]
        parts.append(f"{name} x{qty}")
        total += price * qty
    return "; ".join(parts), total


def generate_orders(as_of: datetime, n_orders: int = 1000, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    customers = _customers(rng, n=380)
    # A few customers order often, most order once or twice (realistic repeat buying).
    weights = [1 / (rank + 1) ** 0.6 for rank in range(len(customers))]
    used_awbs = {o["awb"] for o in SAMPLE_ORDERS if o["awb"]}

    generated = []
    for _ in range(n_orders - len(SAMPLE_ORDERS)):
        c = rng.choices(customers, weights)[0]
        created = (as_of - timedelta(days=rng.uniform(0, 60))).replace(
            hour=rng.randint(7, 22), minute=rng.randint(0, 59), second=0, microsecond=0)
        if created > as_of:
            created -= timedelta(days=1)
        items, total = _items(rng)
        row = {"customer_phone": c["phone"], "customer_name": c["name"], "created_at": created,
               "status": "packed", "courier": "", "awb": "", "pincode": c["pincode"],
               "items": items, "total": total, "shipped_at": None, "delivered_at": None}

        shipped = created + timedelta(hours=rng.uniform(12, 48))
        if shipped <= as_of:
            courier, prefix = rng.choices(COURIERS, COURIER_WEIGHTS)[0]
            awb = f"{prefix}{rng.randint(100000, 999999)}"
            while awb in used_awbs:
                awb = f"{prefix}{rng.randint(100000, 999999)}"
            used_awbs.add(awb)
            delayed = rng.random() < 0.03
            arrival = shipped + timedelta(days=rng.uniform(9, 20) if delayed else rng.uniform(3, 7))
            row.update(courier=courier, awb=awb, shipped_at=shipped, status="shipped")
            if arrival <= as_of:
                if rng.random() < 0.04:
                    row["status"] = "returned"          # RTO, never delivered
                else:
                    row.update(status="delivered", delivered_at=arrival)
        generated.append(row)

    generated.sort(key=lambda r: r["created_at"])
    for i, row in enumerate(generated):
        row["order_id"] = f"DB{FIRST_GENERATED_ORDER_NUMBER + i}"
        for key in ("created_at", "shipped_at", "delivered_at"):
            row[key] = _iso(row[key])

    return [dict(o) for o in SAMPLE_ORDERS] + generated


def generate_tickets(orders: list[dict], as_of: datetime, n_tickets: int = 150,
                     seed: int = 42) -> list[dict]:
    """Tickets mostly about orders that aren't simply delivered. Recent ones are usually open.
    About 10 customers also send a follow-up while still open (-> "more than 1 open ticket")."""
    rng = random.Random(seed + 1)
    candidates = [o for o in orders if o["customer_phone"] not in SAMPLE_PHONES]
    weight = {"packed": 3, "shipped": 4, "returned": 6, "delivered": 0.3}
    picked = rng.choices(candidates, [weight[o["status"]] for o in candidates],
                         k=n_tickets - len(SAMPLE_TICKETS) - 10)

    rows = []
    for o in picked:
        created = datetime.fromisoformat(o["created_at"])
        start = created + timedelta(hours=1)
        when = start + (as_of - start) * rng.random() if start < as_of else as_of
        recent = (as_of - when) < timedelta(days=5)
        # Most recent tickets are still open; older ones have mostly been handled.
        status = ("open" if rng.random() < (0.6 if recent else 0.08)
                  else rng.choice(["replied", "closed"]))
        rows.append({"customer_phone": o["customer_phone"], "created_at": when.replace(microsecond=0),
                     "channel": rng.choices(CHANNELS, CHANNEL_WEIGHTS)[0],
                     "message": rng.choice(MESSAGES[o["status"]]), "status": status})

    open_rows = [r for r in rows if r["status"] == "open"]
    for r in rng.sample(open_rows, k=min(10, len(open_rows))):
        rows.append({"customer_phone": r["customer_phone"],
                     "created_at": min(r["created_at"] + timedelta(hours=rng.uniform(3, 30)), as_of),
                     "channel": rng.choices(CHANNELS, CHANNEL_WEIGHTS)[0],
                     "message": rng.choice(FOLLOW_UPS), "status": "open"})

    rows.sort(key=lambda r: r["created_at"])
    for i, r in enumerate(rows):
        r["ticket_id"] = f"T{FIRST_GENERATED_TICKET_NUMBER + i}"
        r["created_at"] = _iso(r["created_at"])
    return [dict(t) for t in SAMPLE_TICKETS] + rows
