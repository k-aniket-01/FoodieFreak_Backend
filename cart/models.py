
from django.db import models
from accounts.models import User
from food_items.models import FoodItem


class Cart(models.Model):
    id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="user_id",
        null=True,
        blank=True,
        related_name="carts",
    )

    class Meta:
        managed = False
        db_table = "carts"

    def __str__(self):
        return f"Cart {self.id}"


class CartItem(models.Model):
    id = models.AutoField(primary_key=True)

    cart = models.ForeignKey(
        Cart,
        on_delete=models.DO_NOTHING,
        db_column="cart_id",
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
        related_name="cart_items",
    )

    quantity = models.IntegerField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "cart_items"
        unique_together = (("cart", "food_item"),)

    def __str__(self):
        return f"CartItem {self.id}"
