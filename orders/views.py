
from datetime import datetime, time

from django.db import transaction
from django.db.models import Count, Sum, F, ExpressionWrapper, IntegerField
from django.core.paginator import Paginator
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from orders.models import Order, OrderItem
from cart.models import Cart, CartItem
from daily_menu.models import DailyMenu
from food_items.models import FoodItem

from accounts.permissions import IsCustomer, IsCanteenOwner

from orders.serializers import (
    GetOrderRequestSerializer,
    GetCanteenOrdersRequestSerializer,
    OrderHistoryItemSerializer,
    OrderHistoryResponseSerializer,
    OrderDetailResponseSerializer,
    OrderStatusResponseSerializer,
    CanteenOrderDetailResponseSerializer,
)


ACTIVE_STATUSES = ["PENDING", "PREPARING", "READY"]

ALLOWED_TRANSITIONS = {
    "PENDING": {"PREPARING", "CANCELLED"},
    "PREPARING": {"READY", "COMPLETED"},
    "READY": {"COMPLETED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}


def paginate_queryset(queryset, page, per_page):
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(page)

    return {
        "page": page_obj.number,
        "per_page": per_page,
        "total_records": paginator.count,
        "total_pages": paginator.num_pages,
        "results": page_obj.object_list,
    }


def order_history_response(queryset, page, per_page):
    pagination = paginate_queryset(queryset, page, per_page)

    orders = OrderHistoryItemSerializer(
        pagination["results"],
        many=True
    ).data

    return {
        "page": pagination["page"],
        "per_page": pagination["per_page"],
        "total_records": pagination["total_records"],
        "total_pages": pagination["total_pages"],
        "orders": orders,
    }


class PostOrderView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request):
        user = request.user

        cart = Cart.objects.filter(user_id=user.id).first()

        if cart is None:
            return Response(
                {"detail": "CART NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            with transaction.atomic():
                cart_items = list(
                    CartItem.objects
                    .filter(cart_id=cart.id)
                    .select_related("food_item")
                )

                if not cart_items:
                    return Response(
                        {"detail": "CART IS EMPTY"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                today = timezone.localdate()
                food_ids = [item.food_item_id for item in cart_items]

                menu_items = list(
                    DailyMenu.objects
                    .select_for_update()
                    .filter(
                        menu_date=today,
                        food_item_id__in=food_ids,
                        is_available=True
                    )
                )

                menu_lookup = {
                    item.food_item_id: item for item in menu_items
                }

                total_amount = 0

                for cart_item in cart_items:
                    menu_item = menu_lookup.get(cart_item.food_item_id)

                    if menu_item is None:
                        return Response(
                            {
                                "detail":
                                f"FOOD ITEM {cart_item.food_item.name} "
                                "NOT AVAILABLE TODAY"
                            },
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    if cart_item.quantity > menu_item.available_qty:
                        return Response(
                            {
                                "detail":
                                f"ONLY {menu_item.available_qty} "
                                f"QUANTITY OF '{cart_item.food_item.name}' "
                                "IS AVAILABLE"
                            },
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    total_amount += (
                        cart_item.quantity * cart_item.food_item.price
                    )

                order = Order.objects.create(
                    user_id=user.id,
                    total_items=len(cart_items),
                    total_amount=total_amount,
                    status="PENDING"
                )

                order_items = []

                for cart_item in cart_items:
                    menu_item = menu_lookup[cart_item.food_item_id]

                    menu_item.available_qty -= cart_item.quantity

                    if menu_item.available_qty == 0:
                        menu_item.is_available = False

                    menu_item.save(
                        update_fields=["available_qty", "is_available"]
                    )

                    order_items.append(
                        OrderItem(
                            order_id=order.id,
                            food_item_id=cart_item.food_item_id,
                            quantity=cart_item.quantity,
                            item_price=cart_item.food_item.price
                        )
                    )

                OrderItem.objects.bulk_create(order_items)

                CartItem.objects.filter(cart_id=cart.id).delete()

            return Response(
                {
                    "id": order.id,
                    "user_id": order.user_id,
                    "total_items": order.total_items,
                    "total_amount": order.total_amount,
                    "status": order.status,
                    "created_at": order.created_at,
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class GetOrderByIdView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request, id):
        user = request.user

        order = Order.objects.filter(
            id=id,
            user_id=user.id
        ).first()

        if order is None:
            return Response(
                {
                    "order_id": id,
                    "message": "NO ORDER FOUND",
                    "total_items": 0,
                    "total_amount": 0,
                    "items": []
                },
                status=status.HTTP_404_NOT_FOUND
            )

        items = (
            OrderItem.objects
            .filter(order_id=order.id)
            .select_related("food_item")
        )

        item_data = [
            {
                "food_item_id": item.food_item_id,
                "food_name": item.food_item.name,
                "quantity": item.quantity,
                "item_price": item.item_price,
                "sub_total": item.quantity * item.item_price,
            }
            for item in items
        ]

        data = {
            "order_id": order.id,
            "user_id": order.user_id,
            "status": order.status,
            "total_items": order.total_items,
            "total_amount": order.total_amount,
            "items": item_data,
        }

        serializer = OrderDetailResponseSerializer(data)

        return Response(serializer.data, status=status.HTTP_200_OK)


class GetOrdersHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request):
        serializer = GetOrderRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        filters = serializer.validated_data

        queryset = Order.objects.filter(
            user_id=request.user.id
        )

        if filters.get("id") is not None:
            queryset = queryset.filter(id=filters["id"])

        if filters.get("status") is not None:
            queryset = queryset.filter(status=filters["status"])

        queryset = queryset.order_by("-created_at")

        pagination = filters.get("pagination") or {}

        page = pagination.get("page", 1)
        per_page = pagination.get("per_page", 10)

        response_data = order_history_response(
            queryset,
            page,
            per_page
        )

        response_serializer = OrderHistoryResponseSerializer(
            data=response_data
        )
        response_serializer.is_valid(raise_exception=True)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )


class CancelOrderView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def patch(self, request, id):
        order = Order.objects.filter(
            id=id,
            user_id=request.user.id
        ).first()

        if order is None:
            return Response(
                {"detail": "ORDER DETAILS NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        if order.status in ["COMPLETED", "READY", "PREPARING"]:
            return Response(
                {
                    "detail":
                    f"'{order.status}' ORDER CAN NOT BE CANCELLED"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if order.status == "CANCELLED":
            return Response(
                {"detail": "ORDER IS ALREADY CANCELLED"},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.status = "CANCELLED"
        order.save(update_fields=["status"])

        return Response(
            {
                "id": order.id,
                "user_id": order.user_id,
                "total_items": order.total_items,
                "total_amount": order.total_amount,
                "status": order.status,
                "created_at": order.created_at,
            },
            status=status.HTTP_200_OK
        )


class GetOrderStatusView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request, id):
        order = Order.objects.filter(
            id=id,
            user_id=request.user.id
        ).first()

        if order is None:
            return Response(
                {"detail": "ORDER NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = OrderStatusResponseSerializer(order)

        return Response(serializer.data, status=status.HTTP_200_OK)


class GetActiveOrdersView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request):
        orders = Order.objects.filter(
            user_id=request.user.id,
            status__in=ACTIVE_STATUSES
        ).order_by("-created_at")

        serializer = OrderHistoryItemSerializer(
            orders,
            many=True
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class GetCanteenOrdersView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request):
        serializer = GetCanteenOrdersRequestSerializer(
            data=request.query_params
        )
        serializer.is_valid(raise_exception=True)

        filters = serializer.validated_data

        queryset = Order.objects.all()

        if filters["status"] != "ALL":
            queryset = queryset.filter(status=filters["status"])

        if filters.get("customer_id") is not None:
            queryset = queryset.filter(
                user_id=filters["customer_id"]
            )

        if filters.get("order_id") is not None:
            queryset = queryset.filter(
                id=filters["order_id"]
            )

        if filters.get("start_date"):
            queryset = queryset.filter(
                created_at__gte=datetime.combine(
                    filters["start_date"],
                    time.min
                )
            )

        if filters.get("end_date"):
            queryset = queryset.filter(
                created_at__lte=datetime.combine(
                    filters["end_date"],
                    time.max
                )
            )

        sort_field_map = {
            "CREATED_AT": "created_at",
            "TOTAL_AMOUNT": "total_amount",
            "TOTAL_ITEMS": "total_items",
            "STATUS": "status",
        }

        sort_field = sort_field_map[filters["sort_by"]]

        if filters["sort_order"] == "DESC":
            sort_field = f"-{sort_field}"

        queryset = queryset.order_by(sort_field)

        response_data = order_history_response(
            queryset,
            filters["page"],
            filters["per_page"]
        )

        response_serializer = OrderHistoryResponseSerializer(
            data=response_data
        )
        response_serializer.is_valid(raise_exception=True)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )


class GetCanteenOrderDetailsView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def get(self, request, id):
        order = (
            Order.objects
            .filter(id=id)
            .select_related("user")
            .first()
        )

        if order is None:
            return Response(
                {"detail": "ORDER NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        items = (
            OrderItem.objects
            .filter(order_id=order.id)
            .select_related("food_item")
        )

        item_data = [
            {
                "food_item_id": item.food_item_id,
                "food_name": item.food_item.name,
                "quantity": item.quantity,
                "price": item.item_price,
                "sub_total": item.quantity * item.item_price,
            }
            for item in items
        ]

        data = {
            "id": order.id,
            "status": order.status,
            "total_items": order.total_items,
            "total_amount": order.total_amount,
            "created_at": order.created_at,
            "customer": {
                "customer_id": order.user_id,
                "customer_name": order.user.name,
                "customer_email": order.user.email,
            },
            "items": item_data,
        }

        response_serializer = CanteenOrderDetailResponseSerializer(data)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )


class CanteenOrderStatusTransitionView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def patch(self, request, id, transition):
        if transition not in ALLOWED_TRANSITIONS:
            return Response(
                {"detail": "INVALID ORDER STATUS"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            order = (
                Order.objects
                .select_for_update()
                .filter(id=id)
                .first()
            )

            if order is None:
                return Response(
                    {"detail": "ORDER NOT FOUND"},
                    status=status.HTTP_404_NOT_FOUND
                )

            if order.status == transition:
                return Response(
                    {
                        "detail":
                        f"ORDER IS ALREADY BEING {order.status}"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            allowed = ALLOWED_TRANSITIONS.get(order.status, set())

            if transition not in allowed:
                return Response(
                    {
                        "detail":
                        f"{order.status} ORDER CANNOT CHANGE TO "
                        f"{transition}. ITS ONLY CAN CHANGE TO "
                        f"{sorted(allowed)}"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            order.status = transition
            order.save(update_fields=["status"])

        return Response(
            {
                "id": order.id,
                "user_id": order.user_id,
                "total_items": order.total_items,
                "total_amount": order.total_amount,
                "status": order.status,
                "created_at": order.created_at,
            },
            status=status.HTTP_200_OK
        )
