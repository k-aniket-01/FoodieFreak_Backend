
from django.db import models
from accounts.models import User


class Notification(models.Model):
    id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="user_id",
        null=True,
        blank=True,
        related_name="notifications",
    )

    title = models.CharField(max_length=255, null=True, blank=True)
    message = models.TextField(null=True, blank=True)

    is_read = models.BooleanField(null=True, blank=True)

    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "notifications"

    def __str__(self):
        return self.title or f"Notification {self.id}"
