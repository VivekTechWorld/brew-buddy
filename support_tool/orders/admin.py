from django.contrib import admin

from orders.models import Customer, Order


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("phone", "name")
    search_fields = ("phone", "name")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_id", "customer", "status", "created_at", "shipped_at", "delivered_at",
                    "courier", "awb", "total")
    list_filter = ("status", "courier")
    search_fields = ("order_id", "awb", "customer__phone")
    list_select_related = ("customer",)
