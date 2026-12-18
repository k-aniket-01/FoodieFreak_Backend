
from django.db import models


class Category(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, null=True, blank=True, unique=True)
    description = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(null=True, blank=True, default=True)

    class Meta:
        managed = False
        db_table = "categories"

    def __str__(self):
        return self.name or f"Category {self.id}"
