
from django.db import models
from categories.models import Category


class FoodItem(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, null=True, blank=True, unique=True)
    description = models.TextField(null=True, blank=True)
    price = models.IntegerField(null=True, blank=True)

    category = models.ForeignKey(
        Category,
        on_delete=models.DO_NOTHING,
        db_column="category_id",
        null=True,
        blank=True,
        related_name="food_items",
    )

    is_active = models.BooleanField(null=True, blank=True, default=True)
    is_available = models.BooleanField(null=True, blank=True, default=True)

    class Meta:
        managed = False
        db_table = "food_items"

    def __str__(self):
        return self.name or f"Food Item {self.id}"
