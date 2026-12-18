
from django.utils import timezone
from django.db import models
from accounts.models import User
from food_items.models import FoodItem


class OrderStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PREPARING = "PREPARING", "Preparing"
    READY = "READY", "Ready"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"


class Order(models.Model):
    id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="user_id",
        null=True,
        blank=True,
        related_name="orders",
    )

    total_amount = models.IntegerField(null=True, blank=True)

    status = models.CharField(
        max_length=32,
        choices=OrderStatus.choices,
    )

    total_items = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, )

    class Meta:
        managed = False
        db_table = "orders"

    def __str__(self):
        return f"Order {self.id}"


class OrderItem(models.Model):
    id = models.AutoField(primary_key=True)

    order = models.ForeignKey(
        Order,
        on_delete=models.DO_NOTHING,
        db_column="order_id",
        null=True,
        blank=True,
        related_name="items",
    )

    food_item = models.ForeignKey(
        FoodItem,
        on_delete=models.DO_NOTHING,
        db_column="food_item_id",
        null=True,
        blank=True,
        related_name="order_items",
    )

    quantity = models.IntegerField(null=True, blank=True)
    item_price = models.IntegerField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "order_items"

    def __str__(self):
        return f"OrderItem {self.id}"
