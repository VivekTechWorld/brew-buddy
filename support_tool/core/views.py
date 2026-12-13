"""Server-rendered pages for the support team. HTTP only — logic lives in the app services."""

from django.shortcuts import render

from core.clock import as_of
from orders import services as order_services
from tickets import services as ticket_services


def search_page(request):
    query = request.GET.get("q", "").strip()
    context = {"query": query, "result": None, "error": None}
    if query:
        try:
            context["result"] = order_services.search(query)
            if context["result"] is None:
                context["error"] = "No customer or order found."
        except order_services.InvalidQuery as e:
            context["error"] = str(e)
    return render(request, "search.html", context)


def tickets_page(request):
    views = ticket_services.open_ticket_views()
    return render(request, "tickets.html", {
        "views": views,
        "urgent": sum(v.urgency == "urgent" for v in views),
        "attention": sum(v.urgency == "attention" for v in views),
    })


def flags_page(request):
    return render(request, "flags.html", {
        "stuck": order_services.stuck_shipments(),
        "repeat": ticket_services.repeat_customers(),
        "as_of": as_of(),
    })


# Example questions shown as one-click chips on the chat page (from eval/questions.txt).
CHAT_EXAMPLES = [
    "How do I make cold brew at home?",
    "cold brew kitne din chalega?",
    "Is it okay to drink coffee during pregnancy?",
    "My order hasn't arrived",
    "Who won the IPL?",
    "Do you have any discount code?",
]


def chat_page(request):
    return render(request, "chat.html", {"examples": CHAT_EXAMPLES})


def nav_counts(request):
    """Context processor: the counters shown in the top navigation on every page."""
    return {"nav": {
        "open_tickets": ticket_services.open_ticket_count(),
        "stuck": len(order_services.stuck_shipments()),
        "repeat": len(ticket_services.repeat_customer_phones()),
    }}
