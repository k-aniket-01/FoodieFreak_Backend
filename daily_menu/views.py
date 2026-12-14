
from datetime import date

from django.core.paginator import Paginator, EmptyPage
from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from daily_menu.models import DailyMenu

from daily_menu.serializers import (
    DailyMenuRequestSerializer,
    PutDailyMenuSerializer,
    DailyMenuHistorySerializer,
    DailyMenuResponseSerializer
)

# Use your existing owner permission class.
from accounts.permissions import IsCanteenOwner


class PostDailyMenuView(APIView):
    permission_classes = [IsCanteenOwner]

    def post(self, request):
        serializer = DailyMenuRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data
        menu_date = validated_data["menu_date"]
        food_items = validated_data["food_items"]

        try:
            with transaction.atomic():
                menu_objects = [
                    DailyMenu(
                        food_item_id=item["food_item_id"],
                        menu_date=menu_date,
                        available_qty=item["available_qty"]
                    )
                    for item in food_items
                ]

                DailyMenu.objects.bulk_create(menu_objects)

            return Response(True, status=status.HTTP_201_CREATED)

        except IntegrityError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )


class GetTodayDailyMenuView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        today = timezone.localdate()

        menu_items = DailyMenu.objects.filter(
            menu_date=today,
            is_available=True
        ).select_related("food_item")

        serializer = DailyMenuResponseSerializer(
            menu_items,
            many=True
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class GetDailyMenuView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, dt):
        try:
            menu_date = date.fromisoformat(dt)
        except ValueError:
            return Response(
                {"detail": "INVALID DATE FORMAT. USE YYYY-MM-DD"},
                status=status.HTTP_400_BAD_REQUEST
            )

        menu_items = DailyMenu.objects.filter(
            menu_date=menu_date,
            is_available=True
        ).select_related("food_item")

        serializer = DailyMenuResponseSerializer(
            menu_items,
            many=True
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class PutDailyMenuView(APIView):
    permission_classes = [IsCanteenOwner]

    def put(self, request, id):
        menu_item = DailyMenu.objects.filter(id=id).first()

        if menu_item is None:
            return Response(
                {"detail": "MENU ITEM NOT FOUND"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = PutDailyMenuSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        for field, value in serializer.validated_data.items():
            setattr(menu_item, field, value)

        try:
            menu_item.save()
            return Response(True, status=status.HTTP_200_OK)

        except IntegrityError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )


class DeleteDailyMenuItemView(APIView):
    permission_classes = [IsCanteenOwner]

    def delete(self, request, id):
        menu_item = DailyMenu.objects.filter(id=id).first()

        if menu_item is None:
            return Response(
                {"detail": "MENU ITEM NOT FOUND"},
                status=status.HTTP_400_BAD_REQUEST
            )

        menu_item.delete()

        return Response(
            {
                "status": True,
                "message": f"Deleted {id}"
            },
            status=status.HTTP_200_OK
        )


class GetDailyMenuHistoryView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DailyMenuHistorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        filters = serializer.validated_data
        query = DailyMenu.objects.all().select_related("food_item")

        # Apply only filters supplied in the request.
        for field in ("menu_date", "id", "food_item_id", "is_available"):
            value = filters.get(field)

            if value is not None:
                query = query.filter(**{field: value})

        query = query.order_by("-menu_date", "-id")

        pagination = filters.get("pagination")

        if pagination:
            page = pagination.get("page", 1)
            page_size = pagination.get("page_size", 10)

            try:
                page = int(page)
                page_size = int(page_size)

                if page < 1 or page_size < 1:
                    raise ValueError

            except (TypeError, ValueError):
                return Response(
                    {"detail": "INVALID PAGINATION"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            paginator = Paginator(query, page_size)

            try:
                query = paginator.page(page).object_list
            except EmptyPage:
                query = []

        response_serializer = DailyMenuResponseSerializer(
            query,
            many=True
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK
        )
