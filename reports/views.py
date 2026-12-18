from datetime import datetime, time, timedelta,date
from rest_framework.exceptions import ValidationError
from django.db.models import (
    Count, Q, Sum, Avg, OuterRef, Subquery
)
from django.db.models.functions import (
    Coalesce, TruncDate, TruncMonth
)
from django.utils import timezone

from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, BasePermission

from accounts.models import User, UserRole
from daily_menu.models import DailyMenu
from orders.models import Order
from payments.models import Payment

from .serializers import (
    DashboardStatsSerializer,
    ReportParamSerializer,
    DashboardRevenueSerializer,
    DashboardOrdersSerializer,
    CustomerStatsSerializer,
    DashboardOrdersResponseSerializer,
    SalesAnalyticsSerializer,
)

from utils.pdf_utility import generate_pdf_response

from datetime import datetime, time, timedelta

from django.db.models import Count, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.permissions import BasePermission

from accounts.models import User, UserRole
from daily_menu.models import DailyMenu
from orders.models import Order
from payments.models import Payment

from .serializers import DashboardOrdersSerializer, DashboardStatsSerializer

from django.db.models import Sum, Count, Avg
from django.db.models.functions import TruncDate
from rest_framework import serializers

from .serializers import (
    ReportParamSerializer,
    DashboardRevenueSerializer,
)
from utils.pdf_utility import generate_pdf_response

class IsCanteenOwner(BasePermission):
    """
    Allow access only to authenticated canteen owners.
    Role ID 3 = CANTEEN_OWNER.
    """

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return UserRole.objects.filter(
            user_id=user.id,
            role_id=3
        ).exists()


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):

        today = timezone.localdate()

        start_day = timezone.make_aware(
            datetime.combine(today, time.min)
        )

        next_day = start_day + timedelta(days=1)

        # Order statistics
        orders = Order.objects.aggregate(
            total_orders=Count("id"),

            todays_orders=Count(
                "id",
                filter=Q(
                    created_at__gte=start_day,
                    created_at__lt=next_day
                )
            ),

            active_orders=Count(
                "id",
                filter=~Q(status__in=["COMPLETED", "CANCELLED"])
            ),

            completed_orders=Count(
                "id",
                filter=Q(status="COMPLETED")
            ),

            cancelled_orders=Count(
                "id",
                filter=Q(status="CANCELLED")
            )
        )

        # Revenue statistics
        revenue = Payment.objects.aggregate(
            todays_revenue=Coalesce(
                Sum(
                    "amount",
                    filter=Q(
                        status="SUCCESS",
                        created_at__gte=start_day,
                        created_at__lt=next_day
                    )
                ),
                Value(0)
            ),

            total_revenue=Coalesce(
                Sum(
                    "amount",
                    filter=Q(status="SUCCESS")
                ),
                Value(0)
            )
        )

        # Active customers with CUSTOMER role (role ID 1)
        customer_user_ids = UserRole.objects.filter(
            role_id=1
        ).values("user_id")

        total_customers = User.objects.filter(
            is_active=True,
            id__in=customer_user_ids
        ).count()

        # Today's menu items
        todays_menu_items = DailyMenu.objects.filter(
            menu_date=today
        ).count()

        # Combine response data
        response_data = {
            **orders,
            **revenue,
            "total_customers": total_customers,
            "todays_menu_items": todays_menu_items
        }

        serializer = DashboardStatsSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)

        return Response(serializer.data)




class DashboardRevenueView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):

        params = ReportParamSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)

        start_date = params.validated_data.get("start_date")
        end_date = params.validated_data.get("end_date")
        pdf = params.validated_data.get("pdf", False)

        if start_date is None or end_date is None:
            start_date = end_date = date.today()

        # Base successful-payment queryset
        payments = Payment.objects.filter(status="SUCCESS")

        if start_date:
            payments = payments.filter(created_at__date__gte=start_date)

        if end_date:
            payments = payments.filter(created_at__date__lte=end_date)

        # Revenue summary
        revenue = payments.aggregate(
            total_revenue=Sum("amount"),
            total_transactions=Count("id"),
            average_order_value=Avg("amount"),
        )

        # Daily revenue
        revenue_by_date = (
            payments
            .annotate(r_date=TruncDate("created_at"))
            .values("r_date")
            .annotate(
                revenue=Sum("amount"),
                transactions=Count("id")
            )
            .order_by("-r_date")
        )

        response_data = {
            "start_date": start_date,
            "end_date": end_date,
            "total_revenue": revenue["total_revenue"] or 0,
            "total_transactions": revenue["total_transactions"] or 0,
            "average_order_value": revenue["average_order_value"] or 0,
            "revenue_by_date": list(revenue_by_date),
        }

        serializer = DashboardRevenueSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)

        response_data = serializer.data

        if pdf:
            return generate_pdf_response(
                template_name="dashboard_revenue.html",
                data=response_data,
                filename="dashboard_revenue_report.pdf"
            )

        return Response(response_data)




class DashboardOrdersView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):

        params = ReportParamSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)

        start_date = params.validated_data.get("start_date")
        end_date = params.validated_data.get("end_date")
        pdf = params.validated_data.get("pdf", False)

        orders = Order.objects.all()

        if start_date:
            orders = orders.filter(created_at__date__gte=start_date)

        if end_date:
            orders = orders.filter(created_at__date__lte=end_date)

        # Order summary
        summary = orders.aggregate(
            total_orders=Count("id"),
            pending=Count("id", filter=Q(status="PENDING")),
            preparing=Count("id", filter=Q(status="PREPARING")),
            ready=Count("id", filter=Q(status="READY")),
            completed=Count("id", filter=Q(status="COMPLETED")),
            cancelled=Count("id", filter=Q(status="CANCELLED")),
        )

        # Daily order trend
        order_trend = (
            orders
            .annotate(t_date=TruncDate("created_at"))
            .values("t_date")
            .annotate(orders=Count("id"))
            .order_by("-t_date")
        )

        response_data = {
            "start_date": start_date,
            "end_date": end_date,
            "total_orders": summary["total_orders"],
            "status_summary": {
                "pending": summary["pending"],
                "preparing": summary["preparing"],
                "ready": summary["ready"],
                "completed": summary["completed"],
                "cancelled": summary["cancelled"],
            },
            "order_trend": list(order_trend),
        }

        serializer = DashboardOrdersSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)

        response_data = serializer.data

        if pdf:
            return generate_pdf_response(
                template_name="dashboard_orders.html",
                data=response_data,
                filename="dashboard_orders_report.pdf"
            )

        return Response(response_data)




class CustomerStatsView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):
        params = ReportParamSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)

        start_date = params.validated_data.get("start_date")
        end_date = params.validated_data.get("end_date")
        pdf = params.validated_data.get("pdf", False)

        # Apply the original date filters to users.
        users = User.objects.all()

        if start_date:
            users = users.filter(created_at__date__gte=start_date)

        if end_date:
            users = users.filter(created_at__date__lte=end_date)

        user_ids = users.values_list("id", flat=True)

        # Orders belonging to the filtered users.
        customer_orders = Order.objects.filter(user_id__in=user_ids)

        total_customers = users.count()
        active_customers = users.filter(is_active=True).count()

        customer_with_orders = (
            customer_orders.values("user_id").distinct().count()
        )

        customers_with_orders = customer_orders.values("user_id").distinct()

        customer_wout_orders = users.exclude(
            id__in=customers_with_orders
        ).count()

        total_orders = customer_orders.count()

        total_spendings = (
            customer_orders.aggregate(total=Sum("total_amount"))["total"] or 0
        )

        avg_orders = (
            total_orders / total_customers if total_customers else 0
        )

        summary = {
            "total_customers": total_customers,
            "active_customers": active_customers,
            "customer_with_orders": customer_with_orders,
            "customer_wout_orders": customer_wout_orders,
            "total_orders": total_orders,
            "avg_orders": avg_orders,
            "total_spendings": total_spendings,
        }

        # Top 10 customers by order count.
        order_counts = {
            row["user_id"]: row["total_orders"]
            for row in (
                customer_orders
                .values("user_id")
                .annotate(total_orders=Count("id"))
            )
        }

        spending_by_customer = {
            row["user_id"]: row["total_spent"] or 0
            for row in (
                customer_orders
                .values("user_id")
                .annotate(total_spent=Sum("total_amount"))
            )
        }

        top_customers = []

        for user in users.order_by("id"):
            top_customers.append({
                "id": user.id,
                "name": user.name,
                "total_orders": order_counts.get(user.id, 0),
                "total_spent": spending_by_customer.get(user.id, 0),
            })

        top_customers.sort(
            key=lambda item: item["total_orders"],
            reverse=True
        )
        top_customers = top_customers[:10]

        # Customer growth grouped by month.
        customer_growth = (
            users
            .annotate(period=TruncMonth("created_at"))
            .values("period")
            .annotate(new_customers=Count("id"))
            .order_by("-period")
        )

        growth_data = [
            {
                "period": row["period"].strftime("%Y-%m"),
                "new_customers": row["new_customers"],
            }
            for row in customer_growth
        ]

        response_data = {
            "start_date": start_date,
            "end_date": end_date,
            "summery": summary,
            "top_customers": top_customers,
            "customer_growth": growth_data,
        }

        serializer = CustomerStatsSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)
        response_data = serializer.data

        if pdf:
            return generate_pdf_response(
                template_name="customer_stats.html",
                data=response_data,
                filename="customer_stats_report.pdf"
            )

        return Response(response_data)




from django.db.models import OuterRef, Subquery


class RecentOrdersView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):
        params = ReportParamSerializer(data=request.query_params)
        
        # Pagination parameters
        try:
            page = int(request.query_params.get("page", 1))
            per_page = int(request.query_params.get("per_page", 10))

            if page < 1 or per_page < 1:
                raise ValueError

        except (TypeError, ValueError):
            raise serializers.ValidationError(
                {"pagination": "Page and per_page must be positive integers."}
            )

        # Original recent-orders query joins User.
        customer_name_query = User.objects.filter(
            id=OuterRef("user_id")
        ).values("name")[:1]

        orders = Order.objects.annotate(
            customer_name=Subquery(customer_name_query)
        ).filter(
            customer_name__isnull=False
        )

        start_date = None
        end_date = None

        # Validate optional date filters.
        params.is_valid(raise_exception=True)
        start_date = params.validated_data.get("start_date")
        end_date = params.validated_data.get("end_date")

        if start_date:
            orders = orders.filter(created_at__date__gte=start_date)

        if end_date:
            orders = orders.filter(created_at__date__lte=end_date)

        orders = orders.order_by("-created_at")

        total_records = orders.count()
        total_pages = (
            (total_records + per_page - 1) // per_page
        )

        start = (page - 1) * per_page
        end = start + per_page

        orders = orders[start:end]

        order_data = [
            {
                "order_id": order.id,
                "customer_id": order.user_id,
                "customer_name": order.customer_name,
                "item_count": order.total_items,
                "total_amount": order.total_amount,
                "status": order.status,
                "created_at": order.created_at,
            }
            for order in orders
        ]

        response_data = {
            "orders": order_data,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total_records": total_records,
                "total_pages": total_pages,
            }
        }

        serializer = DashboardOrdersResponseSerializer(
            data=response_data
        )
        serializer.is_valid(raise_exception=True)

        return Response(serializer.data)



class DailySalesAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):
        params = ReportParamSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)

        start_date = params.validated_data.get("start_date")
        end_date = params.validated_data.get("end_date")

        if not start_date or not end_date:
            raise serializers.ValidationError(
                {"detail": "ENTER START AND END DATE"}
            )

        if start_date > end_date:
            raise serializers.ValidationError(
                {"detail": "START DATE CANNOT BE AFTER END DATE"}
            )

        # Original summary excludes cancelled orders.
        summary_orders = Order.objects.exclude(status="CANCELLED")

        summary_orders = summary_orders.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        )

        summary = summary_orders.aggregate(
            total_sales=Sum("total_amount"),
            total_orders=Count("id"),
        )

        total_sales = summary["total_sales"] or 0
        total_orders = summary["total_orders"] or 0

        avg_sale = (
            total_sales // total_orders if total_orders else 0
        )

        # Preserve the original daily breakdown behavior:
        # all statuses are included in each day's figures.
        daily_sales = []

        current_date = start_date

        while current_date <= end_date:
            daily_summary = Order.objects.filter(
                created_at__date=current_date
            ).aggregate(
                order_count=Count("id"),
                sale_amount=Sum("total_amount"),
            )

            daily_sales.append({
                "a_date": current_date,
                "order_count": daily_summary["order_count"],
                "sale_amount": daily_summary["sale_amount"] or 0,
            })

            current_date += timedelta(days=1)

        daily_sales.reverse()

        response_data = {
            "start_date": start_date,
            "end_date": end_date,
            "summery": {
                "total_sales": total_sales,
                "total_orders": total_orders,
                "avg_sale": avg_sale,
            },
            "daily_sales": daily_sales,
        }

        serializer = SalesAnalyticsSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)

        return Response(serializer.data)
