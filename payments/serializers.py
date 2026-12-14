
from rest_framework import serializers


PAYMENT_STATUSES = [
    "PENDING",
    "PROCESSING",
    "SUCCESS",
    "FAILED",
    "CANCELLED",
    "REFUNDED",
    "REFUND_CREATED",
    "REFUND_PROCESSED",
]

PAYMENT_SORT_FIELDS = [
    "paid_at",
    "created_at",
    "updated_at",
    "amount",
    "status",
]


class CreatePaymentSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(min_value=1)


class VerifyPaymentSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    razorpay_order_id = serializers.CharField()
    razorpay_payment_id = serializers.CharField()
    razorpay_signature = serializers.CharField()


class RefundRequestSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )


class PaymentHistoryQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, default=1)
    per_page = serializers.IntegerField(min_value=1, default=10)
    id = serializers.IntegerField(required=False)
    gateway_order_id = serializers.CharField(required=False)
    gateway_payment_id = serializers.CharField(required=False)
    amount = serializers.IntegerField(required=False)
    status = serializers.ChoiceField(
        choices=PAYMENT_STATUSES,
        required=False,
    )
    order_id = serializers.IntegerField(required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    sort_by = serializers.ChoiceField(
        choices=PAYMENT_SORT_FIELDS,
        default="paid_at",
    )
    sort_order = serializers.ChoiceField(
        choices=["ASC", "DESC"],
        default="DESC",
    )

    def validate(self, attrs):
        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")

        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError(
                {"end_date": "End date must be greater than or equal to start date."}
            )

        return attrs


class CanteenPaymentsQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, default=1)
    per_page = serializers.IntegerField(min_value=1, default=10)
    id = serializers.IntegerField(required=False)
    order_id = serializers.IntegerField(required=False)
    gateway = serializers.CharField(required=False)
    amount = serializers.IntegerField(required=False)
    payment_method = serializers.CharField(required=False)
    status = serializers.CharField(required=False)


class PaymentResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    order_id = serializers.IntegerField(allow_null=True)
    gateway = serializers.CharField(allow_null=True)
    gateway_order_id = serializers.CharField(allow_null=True)
    gateway_payment_id = serializers.CharField(allow_null=True)
    amount = serializers.IntegerField()
    currency = serializers.CharField(allow_null=True)
    payment_method = serializers.CharField(allow_null=True)
    status = serializers.CharField()
    failure_reason = serializers.CharField(allow_null=True)
    paid_at = serializers.DateTimeField(allow_null=True)
    created_at = serializers.DateTimeField(allow_null=True)
    updated_at = serializers.DateTimeField(allow_null=True)
