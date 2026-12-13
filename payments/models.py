
from django.db import models
from orders.models import Order


class PaymentStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PROCESSING = "PROCESSING", "Processing"
    SUCCESS = "SUCCESS", "Success"
    FAILED = "FAILED", "Failed"
    CANCELLED = "CANCELLED", "Cancelled"
    REFUNDED = "REFUNDED", "Refunded"
    REFUND_CREATED = "REFUND_CREATED", "Refund Created"
    REFUND_PROCESSED = "REFUND_PROCESSED", "Refund Processed"


class Payment(models.Model):
    id = models.AutoField(primary_key=True)

    order = models.ForeignKey(
        Order,
        on_delete=models.DO_NOTHING,
        db_column="order_id",
        null=True,
        blank=True,
        related_name="payments",
    )

    amount = models.IntegerField()

    payment_method = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=32,
        choices=PaymentStatus.choices,
    )

    gateway = models.CharField(max_length=255, null=True, blank=True)
    gateway_order_id = models.CharField(max_length=255, null=True, blank=True)
    gateway_payment_id = models.CharField(max_length=255, null=True, blank=True)
    currency = models.CharField(max_length=255, null=True, blank=True)
    failure_reason = models.TextField(null=True, blank=True)

    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "payments"

    def __str__(self):
        return f"Payment {self.id}"


class PaymentEvent(models.Model):
    id = models.AutoField(primary_key=True)

    payment = models.ForeignKey(
        Payment,
        on_delete=models.DO_NOTHING,
        db_column="payment_id",
        related_name="events",
    )

    event_type = models.CharField(max_length=255)
    status = models.CharField(max_length=255, null=True, blank=True)

    request_payload = models.JSONField(null=True, blank=True)
    response_payload = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "payment_events"

    def __str__(self):
        return f"PaymentEvent {self.id}"


class Refund(models.Model):
    id = models.AutoField(primary_key=True)

    payment = models.ForeignKey(
        Payment,
        on_delete=models.DO_NOTHING,
        db_column="payment_id",
        null=True,
        blank=True,
        related_name="refunds",
    )

    gateway_refund_id = models.CharField(max_length=255, null=True, blank=True)
    amount = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=255, null=True, blank=True)
    speed_requested = models.CharField(max_length=255, null=True, blank=True)
    speed_processed = models.CharField(max_length=255, null=True, blank=True)

    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "refunds"

    def __str__(self):
        return f"Refund {self.id}"


class IdempotencyKey(models.Model):
    id = models.AutoField(primary_key=True)

    key = models.CharField(max_length=255, unique=True)

    payment = models.ForeignKey(
        Payment,
        on_delete=models.DO_NOTHING,
        db_column="payment_id",
        null=True,
        blank=True,
        related_name="idempotency_keys",
    )

    endpoint = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "idempotency_keys"

    def __str__(self):
        return self.key
