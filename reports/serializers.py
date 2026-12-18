
from rest_framework import serializers


# Common date filters
class DateParamSerializer(serializers.Serializer):
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)


class ReportParamSerializer(DateParamSerializer):
    pdf = serializers.BooleanField(required=False, default=False)


# Dashboard statistics
class DashboardStatsSerializer(serializers.Serializer):
    total_orders = serializers.IntegerField(required=False, allow_null=True)
    todays_orders = serializers.IntegerField(required=False, allow_null=True)
    active_orders = serializers.IntegerField(required=False, allow_null=True)
    completed_orders = serializers.IntegerField(required=False, allow_null=True)
    cancelled_orders = serializers.IntegerField(required=False, allow_null=True)

    todays_revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    total_revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    average_order_value = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, default=0
    )

    total_customers = serializers.IntegerField(required=False, allow_null=True)
    todays_menu_items = serializers.IntegerField(required=False, allow_null=True)


# Revenue report
class RevenueByDateSerializer(serializers.Serializer):
    r_date = serializers.DateField(required=False, allow_null=True)

    revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        required=False, allow_null=True, default=0
    )

    transactions = serializers.IntegerField(
        required=False, allow_null=True, default=0
    )


class DashboardRevenueSerializer(DateParamSerializer):
    total_revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        required=False, allow_null=True, default=0
    )

    total_transactions = serializers.IntegerField(
        required=False, allow_null=True, default=0
    )

    average_order_value = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        required=False, allow_null=True, default=0
    )

    revenue_by_date = RevenueByDateSerializer(
        many=True, required=False, default=list
    )


# Orders report
class StatusSummarySerializer(serializers.Serializer):
    pending = serializers.IntegerField(required=False, allow_null=True)
    preparing = serializers.IntegerField(required=False, allow_null=True)
    ready = serializers.IntegerField(required=False, allow_null=True)
    completed = serializers.IntegerField(required=False, allow_null=True)
    cancelled = serializers.IntegerField(required=False, allow_null=True)


class OrderTrendSerializer(serializers.Serializer):
    t_date = serializers.DateField(required=False, allow_null=True)
    orders = serializers.IntegerField(required=False, allow_null=True)


class DashboardOrdersSerializer(DateParamSerializer):
    total_orders = serializers.IntegerField(required=False, allow_null=True)
    status_summary = StatusSummarySerializer()
    order_trend = OrderTrendSerializer(many=True, required=False, default=list)


# Customer statistics
class CustomerStatsSummarySerializer(serializers.Serializer):
    total_customers = serializers.IntegerField(required=False, allow_null=True)
    active_customers = serializers.IntegerField(required=False, allow_null=True)
    customer_with_orders = serializers.IntegerField(required=False, allow_null=True)
    customer_wout_orders = serializers.IntegerField(required=False, allow_null=True)
    total_orders = serializers.IntegerField(required=False, allow_null=True)

    avg_orders = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )

    total_spendings = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )


class CustomerStatTopCustomersSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(required=False, allow_null=True)
    total_orders = serializers.IntegerField(required=False, allow_null=True, default=0)

    total_spent = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        required=False, allow_null=True, default=0
    )


class CustomerStatCustomerGrowthSerializer(serializers.Serializer):
    period = serializers.CharField(required=False, allow_null=True)
    new_customers = serializers.IntegerField(required=False, allow_null=True, default=0)


class CustomerStatsSerializer(DateParamSerializer):
    summery = CustomerStatsSummarySerializer(required=False)
    top_customers = CustomerStatTopCustomersSerializer(
        many=True, required=False, default=list
    )
    customer_growth = CustomerStatCustomerGrowthSerializer(
        many=True, required=False, default=list
    )


# Recent orders
class DashboardOrderSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(required=False, allow_null=True)
    customer_id = serializers.IntegerField(required=False, allow_null=True)
    customer_name = serializers.CharField(required=False, allow_null=True)
    item_count = serializers.IntegerField(required=False, allow_null=True)

    total_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        required=False, allow_null=True
    )

    status = serializers.CharField(required=False, allow_null=True)
    created_at = serializers.DateTimeField(required=False, allow_null=True)


class PaginationResponseSerializer(serializers.Serializer):
    page = serializers.IntegerField()
    per_page = serializers.IntegerField()
    total_records = serializers.IntegerField()
    total_pages = serializers.IntegerField()


class DashboardOrdersResponseSerializer(serializers.Serializer):
    orders = DashboardOrderSerializer(many=True, required=False, default=list)
    pagination = PaginationResponseSerializer(required=False, allow_null=True)


# Daily sales analytics
class SalesAnalyticsSummarySerializer(serializers.Serializer):

    total_sales = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )

    total_orders = serializers.IntegerField(required=False, allow_null=True)

    avg_sale = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )


class SalesAnalyticsDailySalesSerializer(serializers.Serializer):
    a_date = serializers.DateField(required=False, allow_null=True)
    order_count = serializers.IntegerField(required=False, allow_null=True)

    sale_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )


class SalesAnalyticsSerializer(DateParamSerializer):
    summery = SalesAnalyticsSummarySerializer(required=False)

    daily_sales = SalesAnalyticsDailySalesSerializer(
        many=True, required=False, default=list
    )
