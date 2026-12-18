
from django.db import models
from food_items.models import FoodItem


class DailyMenu(models.Model):
    id = models.AutoField(primary_key=True)

    food_item = models.ForeignKey(
        FoodItem,
        on_delete=models.DO_NOTHING,
        db_column="food_item_id",
        null=True,
        blank=True,
        related_name="daily_menus",
    )

    menu_date = models.DateField(null=True, blank=True)
    available_qty = models.IntegerField(null=True, blank=True)
    is_available = models.BooleanField(null=True, blank=True, default=True)

    class Meta:
        managed = False
        db_table = "daily_menus"
        unique_together = (("food_item", "menu_date"),)

    def __str__(self):
        return f"DailyMenu {self.id}"
