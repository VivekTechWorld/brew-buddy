from django.contrib import admin

from tickets.models import Ticket, TicketReply


class TicketReplyInline(admin.TabularInline):
    model = TicketReply
    extra = 0
    readonly_fields = ("suggested_text", "final_text", "used_ai", "created_at")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_id", "customer", "channel", "status", "created_at", "message")
    list_filter = ("status", "channel")
    search_fields = ("ticket_id", "customer__phone", "message")
    list_select_related = ("customer",)
    inlines = [TicketReplyInline]
