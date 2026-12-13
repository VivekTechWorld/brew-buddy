"""python manage.py load_data  ->  data/orders.csv + data/tickets.csv into MySQL.

Replaces all demo data (customers, orders, tickets, replies) in one transaction, so running it
twice gives the same result.
"""

import csv
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from orders.models import Customer, Order
from tickets.models import Ticket, TicketReply

DATA_DIR = Path(settings.BASE_DIR) / "data"


def _dt(value: str) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _read(name: str) -> list[dict]:
    path = DATA_DIR / name
    if not path.exists():
        raise CommandError(f"{path} not found. Run: python manage.py generate_data")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Command(BaseCommand):
    help = "Load orders.csv and tickets.csv into the database (replaces existing demo data)."

    @transaction.atomic
    def handle(self, *args, **opts):
        order_rows, ticket_rows = _read("orders.csv"), _read("tickets.csv")

        TicketReply.objects.all().delete()
        Ticket.objects.all().delete()
        Order.objects.all().delete()
        Customer.objects.all().delete()

        names = {r["customer_phone"]: r["customer_name"] for r in order_rows}
        Customer.objects.bulk_create(Customer(phone=p, name=n) for p, n in names.items())
        Order.objects.bulk_create(
            Order(order_id=r["order_id"], customer_id=r["customer_phone"],
                  created_at=_dt(r["created_at"]), status=r["status"], courier=r["courier"],
                  awb=r["awb"] or None, pincode=r["pincode"], items=r["items"],
                  total=int(r["total"]), shipped_at=_dt(r["shipped_at"]),
                  delivered_at=_dt(r["delivered_at"]))
            for r in order_rows
        )
        missing = {r["customer_phone"] for r in ticket_rows} - names.keys()
        if missing:
            raise CommandError(f"Tickets reference unknown customers: {sorted(missing)[:5]}")
        Ticket.objects.bulk_create(
            Ticket(ticket_id=r["ticket_id"], customer_id=r["customer_phone"],
                   created_at=_dt(r["created_at"]), channel=r["channel"], message=r["message"],
                   status=r["status"])
            for r in ticket_rows
        )
        self.stdout.write(f"Loaded {len(names)} customers, {len(order_rows)} orders, "
                          f"{len(ticket_rows)} tickets.")
