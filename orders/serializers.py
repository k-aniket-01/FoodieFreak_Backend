
from datetime import date

from rest_framework import serializers


ORDER_STATUSES = [
    "PENDING",
    "PREPARING",
    "READY",
    "COMPLETED",
    "CANCELLED",
]

FILTER_ORDER_STATUSES = ["ALL"] + ORDER_STATUSES

SORT_FIELDS = [
    "CREATED_AT",
    "TOTAL_AMOUNT",
    "TOTAL_ITEMS",
    "STATUS",
]

SORT_ORDERS = ["ASC", "DESC"]


class PaginationRequestSerializer(serializers.Serializer):
    page = serializers.IntegerField(required=False, default=1, min_value=1)
    per_page = serializers.IntegerField(required=False, default=10, min_value=1)


class GetOrderRequestSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=ORDER_STATUSES,
        required=False,
        allow_null=True
    )
    pagination = PaginationRequestSerializer(required=False, allow_null=True)


class GetCanteenOrdersRequestSerializer(serializers.Serializer):
    page = serializers.IntegerField(required=False, default=1, min_value=1)
    per_page = serializers.IntegerField(required=False, default=10, min_value=1)

    status = serializers.ChoiceField(
        choices=FILTER_ORDER_STATUSES,
        required=False,
        default="ALL"
    )
    customer_id = serializers.IntegerField(required=False, allow_null=True)
    order_id = serializers.IntegerField(required=False, allow_null=True)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)

    sort_by = serializers.ChoiceField(
        choices=SORT_FIELDS,
        required=False,
        default="CREATED_AT"
    )
    sort_order = serializers.ChoiceField(
        choices=SORT_ORDERS,
        required=False,
        default="DESC"
    )


class OrderItemResponseSerializer(serializers.Serializer):
    food_item_id = serializers.IntegerField()
    food_name = serializers.CharField()
    quantity = serializers.IntegerField()
    item_price = serializers.IntegerField()
    sub_total = serializers.IntegerField()


class OrderSummarySerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    status = serializers.CharField()
    total_items = serializers.IntegerField()
    total_amount = serializers.IntegerField()


class OrderDetailResponseSerializer(OrderSummarySerializer):
    items = OrderItemResponseSerializer(many=True)


class OrderHistoryItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    total_items = serializers.IntegerField()
    total_amount = serializers.IntegerField()
    status = serializers.CharField()
    created_at = serializers.DateTimeField()


class OrderHistoryResponseSerializer(serializers.Serializer):
    page = serializers.IntegerField()
    per_page = serializers.IntegerField()
    total_records = serializers.IntegerField()
    total_pages = serializers.IntegerField()
    orders = OrderHistoryItemSerializer(many=True)


class OrderStatusResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = serializers.CharField()
    created_at = serializers.DateTimeField()


class CanteenOrderItemSerializer(serializers.Serializer):
    food_item_id = serializers.IntegerField()
    food_name = serializers.CharField()
    quantity = serializers.IntegerField()
    price = serializers.IntegerField()
    sub_total = serializers.IntegerField()


class CustomerResponseSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    customer_name = serializers.CharField()
    customer_email = serializers.EmailField()


class CanteenOrderDetailResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = serializers.CharField()
    total_items = serializers.IntegerField()
    total_amount = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    customer = CustomerResponseSerializer()
    items = CanteenOrderItemSerializer(many=True)
