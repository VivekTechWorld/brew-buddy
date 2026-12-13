"""Support tickets and the replies agents send."""

from django.db import models

from orders.models import Customer


class TicketStatus(models.TextChoices):
    OPEN = "open", "Open"
    REPLIED = "replied", "Replied"
    CLOSED = "closed", "Closed"


class Channel(models.TextChoices):
    WHATSAPP = "whatsapp", "WhatsApp"
    EMAIL = "email", "Email"
    INSTAGRAM = "instagram", "Instagram"
    PHONE = "phone", "Phone"


class Ticket(models.Model):
    ticket_id = models.CharField(max_length=10, primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="tickets",
                                 db_column="customer_phone")
    created_at = models.DateTimeField()
    channel = models.CharField(max_length=10, choices=Channel.choices)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=TicketStatus.choices,
                              default=TicketStatus.OPEN)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            # Open-ticket list and "more than 1 open ticket" flag both filter on status first.
            models.Index(fields=["status", "customer"], name="ticket_status_customer_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.ticket_id} ({self.status})"


class TicketReply(models.Model):
    """Audit of what was actually sent: the suggestion, the agent's final text, and AI use."""

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="replies")
    suggested_text = models.TextField()
    final_text = models.TextField()
    used_ai = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
