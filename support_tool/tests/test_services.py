import pytest

from common.llm.base import LLMResponse
from orders import services as orders
from tests.conftest import AS_OF
from tickets import replies
from tickets import services as tickets
from tickets.models import Ticket, TicketReply


# --- search ------------------------------------------------------------------

@pytest.mark.parametrize("query, expected", [
    ("9876500011", ("phone", "9876500011")),
    ("+91 98765-00011", ("phone", "9876500011")),
    ("09876500011", ("phone", "9876500011")),
    ("db10231", ("order_id", "DB10231")),
    ("dl883201", ("awb", "DL883201")),
])
def test_classify(query, expected):
    assert orders.classify(query) == expected


@pytest.mark.parametrize("query", ["", "hello", "12345", "DB", "1234567890"])
def test_classify_rejects_garbage(query):
    with pytest.raises(orders.InvalidQuery):
        orders.classify(query)


@pytest.mark.parametrize("query", ["9876500011", "DB10231", "DB10233", "DL883201"])
def test_any_identifier_returns_all_customer_orders_newest_first(data, query):
    result = orders.search(query, as_of=AS_OF)
    assert result.customer.phone == "9876500011"
    assert [o.order_id for o in result.orders] == ["DB10233", "DB10231"]


def test_search_marks_stuck_orders(data):
    assert orders.search("9876500011", as_of=AS_OF).stuck_ids == {"DB10231"}


def test_search_not_found(data):
    assert orders.search("9876599999", as_of=AS_OF) is None
    assert orders.search("DB99999", as_of=AS_OF) is None


# --- flags -------------------------------------------------------------------

def test_stuck_means_shipped_over_7_days_and_not_delivered(data):
    # DB10231 shipped 10 days ago -> stuck. DB10240 shipped 6.99 days ago -> not yet.
    # DB10234 returned and DB10232 delivered -> never stuck.
    assert [o.order_id for o in orders.stuck_shipments(AS_OF)] == ["DB10231"]


def test_repeat_customers_counts_only_open_tickets(data):
    assert tickets.repeat_customer_phones() == {"9876500011": 2}
    Ticket.objects.filter(ticket_id="T503").update(status="replied")
    assert tickets.repeat_customer_phones() == {}


# --- suggested replies -------------------------------------------------------

def _view(ticket_id):
    return next(v for v in tickets.open_ticket_views(AS_OF) if v.ticket.ticket_id == ticket_id)


def test_open_tickets_only_and_oldest_first(data):
    assert [v.ticket.ticket_id for v in tickets.open_ticket_views(AS_OF)] == \
        ["T501", "T502", "T503", "T505"]


def test_reply_uses_latest_order_and_shows_flags(data):
    v = _view("T501")
    assert v.latest_order.order_id == "DB10233" and v.template_key == "packed"
    assert "DB10233" in v.suggested_reply and "Asha" in v.suggested_reply
    assert "2 open tickets" in v.flags and "stuck shipment: DB10231" in v.flags


def test_urgency_stuck_beats_repeat(data):
    assert _view("T501").urgency == "urgent"        # Asha: stuck DB10231 and 2 open tickets
    assert _view("T502").urgency == "normal"
    assert tickets.open_ticket_count() == 4


def test_returned_reply_mentions_refund(data):
    v = _view("T502")
    assert v.template_key == "returned" and "₹540" in v.suggested_reply


def test_customer_without_orders_gets_ask_for_order_id(data):
    v = _view("T505")
    assert v.latest_order is None and v.template_key == "no_order"


def test_stuck_shipment_gets_apology_template(data):
    from orders.models import Order
    assert replies.template_key(Order.objects.get(pk="DB10231"), AS_OF) == "shipped_delayed"
    assert replies.template_key(Order.objects.get(pk="DB10240"), AS_OF) == "shipped"


def test_every_template_renders_without_leftover_placeholders(data):
    from orders.models import Order
    for order in Order.objects.all():
        key = replies.template_key(order, AS_OF)
        text = replies.render(replies.TEMPLATES[key], replies.values_for(order.customer, order))
        assert "{" not in text, (key, text)


# --- polish with AI ----------------------------------------------------------

class FakeLLM:
    def __init__(self, text=None, fail=False):
        self.text, self.fail, self.sent = text, fail, []

    def generate(self, *, model, system, user, temperature=None, max_output_tokens=None):
        self.sent.append(user)
        if self.fail:
            raise RuntimeError("quota")
        return LLMResponse(text=self.text or user, model=model, input_tokens=50, output_tokens=40)


def test_polish_sends_template_only_no_customer_data(data):
    llm = FakeLLM(text="Hello {first_name}! Good news: {order_id} ({items}) is packed and ships "
                       "within 1–2 business days. We'll share tracking soon.")
    result = tickets.polish_reply(_view("T501"), llm=llm)
    sent = llm.sent[0]
    assert "{first_name}" in sent and "Asha" not in sent and "DB10233" not in sent
    assert result.used_ai and result.text.startswith("Hello Asha! Good news: DB10233")


def test_polish_dropping_a_placeholder_keeps_original(data):
    result = tickets.polish_reply(_view("T501"), llm=FakeLLM(text="Hi {first_name}, it's packed!"))
    assert not result.used_ai and result.text == _view("T501").suggested_reply
    assert "original was kept" in result.note


def test_polish_failure_keeps_original(data):
    result = tickets.polish_reply(_view("T501"), llm=FakeLLM(fail=True))
    assert not result.used_ai and result.text == _view("T501").suggested_reply


# --- send --------------------------------------------------------------------

def test_send_reply_saves_audit_and_closes_ticket(data):
    v = _view("T502")
    tickets.send_reply(v, "  Edited reply  ", used_ai=True)
    reply = TicketReply.objects.get(ticket_id="T502")
    assert reply.final_text == "Edited reply" and reply.used_ai
    assert reply.suggested_text == v.suggested_reply
    assert Ticket.objects.get(pk="T502").status == "replied"
