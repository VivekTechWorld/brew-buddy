"""Customers and orders.

Indexes are chosen for the three lookups the support team does (see README, "1 lakh orders"):
  - order_id      -> PRIMARY KEY (B-tree)                    one row, O(log n)
  - awb           -> UNIQUE index (B-tree, NULLs allowed)    one row, O(log n)
  - phone         -> Customer PRIMARY KEY, then
                     (customer_phone, created_at DESC)       all orders of a customer, already
                                                             sorted newest first (no filesort)
  - stuck flag    -> (status, shipped_at)                    range scan on shipped orders only
"""

from django.db import models


class Customer(models.Model):
    phone = models.CharField(max_length=10, primary_key=True)
    name = models.CharField(max_length=100)

    def __str__(self) -> str:
        return f"{self.name} ({self.phone})"

    @property
    def first_name(self) -> str:
        return self.name.split()[0] if self.name else "there"


class OrderStatus(models.TextChoices):
    PACKED = "packed", "Packed"
    SHIPPED = "shipped", "Shipped"
    DELIVERED = "delivered", "Delivered"
    RETURNED = "returned", "Returned"   # RTO: shipped, never delivered, came back to warehouse


class Order(models.Model):
    order_id = models.CharField(max_length=12, primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders",
                                 db_column="customer_phone")
    created_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=OrderStatus.choices)
    courier = models.CharField(max_length=30, blank=True)
    awb = models.CharField(max_length=20, unique=True, null=True, blank=True)
    pincode = models.CharField(max_length=6)
    items = models.CharField(max_length=255)
    total = models.PositiveIntegerField(help_text="Order total in rupees")
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="order_customer_recent_idx"),
            models.Index(fields=["status", "shipped_at"], name="order_status_shipped_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.order_id} ({self.status})"
