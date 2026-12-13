"""python manage.py generate_data  ->  data/orders.csv (~1000 rows) + data/tickets.csv"""

import csv
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.clock import as_of
from orders.datagen import ORDER_COLUMNS, TICKET_COLUMNS, generate_orders, generate_tickets

DATA_DIR = Path(settings.BASE_DIR) / "data"


class Command(BaseCommand):
    help = "Generate realistic orders.csv and tickets.csv (seeded, reproducible)."

    def add_arguments(self, parser):
        parser.add_argument("--orders", type=int, default=1000)
        parser.add_argument("--tickets", type=int, default=150)
        parser.add_argument("--seed", type=int, default=42)

    def handle(self, *args, **opts):
        now = as_of()
        orders = generate_orders(now, n_orders=opts["orders"], seed=opts["seed"])
        tickets = generate_tickets(orders, now, n_tickets=opts["tickets"], seed=opts["seed"])

        DATA_DIR.mkdir(exist_ok=True)
        for name, rows, cols in (("orders.csv", orders, ORDER_COLUMNS),
                                 ("tickets.csv", tickets, TICKET_COLUMNS)):
            with open(DATA_DIR / name, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=cols)
                writer.writeheader()
                writer.writerows(rows)

        self.stdout.write(f"As of {now:%Y-%m-%d %H:%M}: wrote {len(orders)} orders, "
                          f"{len(tickets)} tickets to {DATA_DIR}")
        self.stdout.write(f"Order statuses: {dict(Counter(o['status'] for o in orders))}")
        self.stdout.write(f"Ticket statuses: {dict(Counter(t['status'] for t in tickets))}")
