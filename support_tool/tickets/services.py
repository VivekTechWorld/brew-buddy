"""Open tickets with suggested replies, the repeat-customer flag, AI polish, and sending."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime

from django.db import transaction
from django.db.models import Count, Prefetch

from core.clock import as_of as default_as_of
from orders.models import Order
from orders.services import is_stuck
from tickets import replies
from tickets.models import Ticket, TicketReply, TicketStatus

log = logging.getLogger(__name__)

POLISH_SYSTEM_PROMPT = """You rewrite customer-support replies for Daily Brew, a coffee brand.
Make the reply warm, clear and natural. Keep it under 4 sentences.
Keep EVERY {placeholder} exactly as written, including the curly braces. Do not add new placeholders.
Do not add any facts, dates, prices, promises or links that are not in the original.
Return only the rewritten reply."""


@dataclass
class TicketView:
    ticket: Ticket
    latest_order: Order | None
    template_key: str
    suggested_reply: str
    flags: list[str] = field(default_factory=list)
    has_stuck_order: bool = False
    is_repeat_customer: bool = False

    @property
    def urgency(self) -> str:
        """'urgent' (a stuck shipment), 'attention' (repeat customer) or 'normal'."""
        if self.has_stuck_order:
            return "urgent"
        return "attention" if self.is_repeat_customer else "normal"


@dataclass
class PolishResult:
    text: str
    used_ai: bool
    note: str = ""
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


def open_ticket_count() -> int:
    return Ticket.objects.filter(status=TicketStatus.OPEN).count()


def repeat_customer_phones() -> dict[str, int]:
    """Customers with more than 1 open ticket -> number of open tickets.
    Uses the (status, customer) index: filter on status, group by customer."""
    rows = (Ticket.objects.filter(status=TicketStatus.OPEN)
            .values("customer_id").annotate(n=Count("ticket_id")).filter(n__gt=1))
    return {r["customer_id"]: r["n"] for r in rows}


def repeat_customers() -> list[dict]:
    counts = repeat_customer_phones()
    tickets = (Ticket.objects.filter(status=TicketStatus.OPEN, customer_id__in=counts)
               .select_related("customer").order_by("customer_id", "created_at"))
    grouped: dict[str, dict] = {}
    for t in tickets:
        entry = grouped.setdefault(t.customer_id, {"customer": t.customer,
                                                   "open_tickets": counts[t.customer_id],
                                                   "ticket_ids": []})
        entry["ticket_ids"].append(t.ticket_id)
    return sorted(grouped.values(), key=lambda e: -e["open_tickets"])


def _open_tickets():
    # One query for tickets + customers, one for all their orders (newest first): no N+1.
    return (Ticket.objects.filter(status=TicketStatus.OPEN).select_related("customer")
            .prefetch_related(Prefetch("customer__orders",
                                       queryset=Order.objects.order_by("-created_at")))
            .order_by("created_at"))


def build_view(ticket: Ticket, as_of: datetime, repeat: dict[str, int]) -> TicketView:
    orders = list(ticket.customer.orders.all())
    latest = orders[0] if orders else None
    key = replies.template_key(latest, as_of)
    flags = []
    if ticket.customer_id in repeat:
        flags.append(f"{repeat[ticket.customer_id]} open tickets")
    stuck = [o.order_id for o in orders if is_stuck(o, as_of)]
    if stuck:
        flags.append("stuck shipment: " + ", ".join(stuck))
    text = replies.render(replies.TEMPLATES[key], replies.values_for(ticket.customer, latest))
    return TicketView(ticket, latest, key, text, flags, has_stuck_order=bool(stuck),
                      is_repeat_customer=ticket.customer_id in repeat)


def open_ticket_views(as_of: datetime | None = None) -> list[TicketView]:
    now = as_of or default_as_of()
    repeat = repeat_customer_phones()
    return [build_view(t, now, repeat) for t in _open_tickets()]


def get_open_ticket_view(ticket_id: str, as_of: datetime | None = None) -> TicketView | None:
    ticket = _open_tickets().filter(ticket_id=ticket_id).first()
    if ticket is None:
        return None
    return build_view(ticket, as_of or default_as_of(), repeat_customer_phones())


def polish_reply(view: TicketView, llm=None) -> PolishResult:
    """Rewrite the template with the small LLM. Only the placeholder template is sent — no
    customer data. If the model drops or invents a placeholder, or fails, keep the original."""
    template = replies.TEMPLATES[view.template_key]
    values = replies.values_for(view.ticket.customer, view.latest_order)
    original = replies.render(template, values)
    try:
        from common.config import model_name
        if llm is None:
            from common.llm.gemini import GeminiClient
            llm = GeminiClient()
        resp = llm.generate(model=model_name("small"), system=POLISH_SYSTEM_PROMPT,
                            user=template, temperature=0.4, max_output_tokens=1024)
    except Exception as e:  # quota, network, bad key...
        log.warning("Polish failed (%s); keeping the template", type(e).__name__)
        return PolishResult(original, used_ai=False, note="AI is unavailable right now.")

    if not resp.text or replies.placeholders(resp.text) != replies.placeholders(template):
        return PolishResult(original, used_ai=False, model=resp.model,
                            input_tokens=resp.input_tokens, output_tokens=resp.output_tokens,
                            note="AI changed the order details, so the original was kept.")
    return PolishResult(replies.render(resp.text, values), used_ai=True, model=resp.model,
                        input_tokens=resp.input_tokens, output_tokens=resp.output_tokens)


@transaction.atomic
def send_reply(view: TicketView, final_text: str, used_ai: bool) -> TicketReply:
    """Store what was sent (audit) and mark the ticket replied. Actual delivery to WhatsApp /
    email is out of scope for this tool."""
    reply = TicketReply.objects.create(ticket=view.ticket, suggested_text=view.suggested_reply,
                                       final_text=final_text.strip(), used_ai=used_ai)
    Ticket.objects.filter(pk=view.ticket.pk).update(status=TicketStatus.REPLIED)
    return reply
