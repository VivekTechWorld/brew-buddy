"""Small hand-made dataset (the brief's sample + edge cases) with a fixed 'today'."""

from datetime import date, datetime

import pytest

from orders.models import Customer, Order
from tickets.models import Ticket

AS_OF = datetime(2026, 12, 1, 23, 59, 59)


@pytest.fixture(autouse=True)
def fixed_today(settings):
    settings.AS_OF_DATE = date(2026, 12, 1)


def dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


@pytest.fixture
def data(db):
    asha = Customer.objects.create(phone="9876500011", name="Asha R")
    rohit = Customer.objects.create(phone="9876500022", name="Rohit K")
    meera = Customer.objects.create(phone="9876500033", name="Meera S")
    nobody = Customer.objects.create(phone="9876500044", name="Nisha P")   # no orders

    Order.objects.create(order_id="DB10231", customer=asha, created_at=dt("2026-11-20T10:12"),
                         status="shipped", courier="Delhivery", awb="DL883201", pincode="560034",
                         items="Cold Brew 6-pack x1", total=540,
                         shipped_at=dt("2026-11-21T09:30"))                  # 10 days: stuck
    Order.objects.create(order_id="DB10233", customer=asha, created_at=dt("2026-11-25T09:05"),
                         status="packed", pincode="560034", items="Instant Coffee x3", total=747)
    Order.objects.create(order_id="DB10232", customer=rohit, created_at=dt("2026-11-21T14:40"),
                         status="delivered", courier="BlueDart", awb="BD772110", pincode="400050",
                         items="Beans 250g x2", total=798, shipped_at=dt("2026-11-22T11:00"),
                         delivered_at=dt("2026-11-26T15:20"))
    Order.objects.create(order_id="DB10234", customer=meera, created_at=dt("2026-11-18T18:22"),
                         status="returned", courier="Delhivery", awb="DL883355", pincode="110017",
                         items="Cold Brew 6-pack x1", total=540, shipped_at=dt("2026-11-19T12:00"))
    Order.objects.create(order_id="DB10240", customer=rohit, created_at=dt("2026-11-23T10:00"),
                         status="shipped", courier="BlueDart", awb="BD772999", pincode="400050",
                         items="Beans 250g x1", total=399,
                         shipped_at=dt("2026-11-25T00:00"))                  # 6.99 days: not stuck

    Ticket.objects.create(ticket_id="T501", customer=asha, created_at=dt("2026-11-26T11:00"),
                          channel="whatsapp", message="where is my order??")
    Ticket.objects.create(ticket_id="T502", customer=meera, created_at=dt("2026-11-26T12:30"),
                          channel="email", message="I never got my coffee, refund please")
    Ticket.objects.create(ticket_id="T503", customer=asha, created_at=dt("2026-11-27T09:00"),
                          channel="email", message="Any update??")          # Asha: 2 open
    Ticket.objects.create(ticket_id="T504", customer=rohit, created_at=dt("2026-11-20T09:00"),
                          channel="email", message="old", status="closed")
    Ticket.objects.create(ticket_id="T505", customer=nobody, created_at=dt("2026-11-28T09:00"),
                          channel="phone", message="where is my coffee")
    return {"asha": asha, "rohit": rohit, "meera": meera, "nobody": nobody}
