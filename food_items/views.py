
from django.db import IntegrityError, transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from food_items.models import FoodItem
from categories.models import Category

from food_items.serializers import (
    FoodItemRequestSerializer,
    PatchFoodAvailabilitySerializer,
    FoodItemResponseSerializer
)

# Replace with the exact owner permission class already used in your project.
from accounts.permissions import IsCanteenOwner


class PostFoodItemsView(APIView):
    permission_classes = [IsCanteenOwner]

    def post(self, request):
        serializer = FoodItemRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        if not Category.objects.filter(id=data["category_id"]).exists():
            return Response(
                {"detail": "CATEGORY DOES NOT EXIST"},
                status=status.HTTP_409_CONFLICT
            )

        try:
            with transaction.atomic():
                FoodItem.objects.create(**data)

            return Response(True, status=status.HTTP_201_CREATED)

        except IntegrityError:
            return Response(
                {"detail": "ITEM ALREADY EXISTS"},
                status=status.HTTP_409_CONFLICT
            )


class GetFoodItemsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        food_items = (
            FoodItem.objects
            .filter(
                is_active=True,
                category__is_active=True
            )
            .select_related("category")
            .order_by("id")
        )

        serializer = FoodItemResponseSerializer(
            food_items,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class GetFoodItemByIdView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, id):
        food_item = (
            FoodItem.objects
            .filter(
                id=id,
                is_active=True,
                category__is_active=True
            )
            .select_related("category")
            .first()
        )

        if food_item is None:
            return Response(
                {"detail": "ITEM NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = FoodItemResponseSerializer(food_item)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class PutFoodItemView(APIView):
    permission_classes = [IsCanteenOwner]

    def put(self, request, id):
        food_item = (
            FoodItem.objects
            .filter(
                id=id,
                is_active=True,
                category__is_active=True
            )
            .first()
        )

        if food_item is None:
            return Response(
                {"detail": "ITEM NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = FoodItemRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        if not Category.objects.filter(id=data["category_id"]).exists():
            return Response(
                {"detail": "CATEGORY DOES NOT EXIST"},
                status=status.HTTP_409_CONFLICT
            )

        try:
            for field, value in data.items():
                setattr(food_item, field, value)

            food_item.save()

            return Response(True, status=status.HTTP_200_OK)

        except IntegrityError:
            return Response(
                {"detail": "NAME ALREADY EXISTS"},
                status=status.HTTP_409_CONFLICT
            )


class DeleteFoodItemView(APIView):
    permission_classes = [IsCanteenOwner]

    def delete(self, request, id):
        food_item = (
            FoodItem.objects
            .filter(
                id=id,
                is_active=True,
                category__is_active=True
            )
            .first()
        )

        if food_item is None:
            return Response(
                {"detail": "ITEM DOES NOT EXIST"},
                status=status.HTTP_404_NOT_FOUND
            )

        food_item.is_active = False
        food_item.save(update_fields=["is_active"])

        return Response(True, status=status.HTTP_200_OK)


class PatchFoodAvailabilityView(APIView):
    permission_classes = [IsCanteenOwner]

    def patch(self, request, id):
        food_item = (
            FoodItem.objects
            .filter(
                id=id,
                is_active=True,
                category__is_active=True
            )
            .first()
        )

        if food_item is None:
            return Response(
                {"detail": "ITEM DOES NOT EXIST"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = PatchFoodAvailabilitySerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        food_item.is_available = serializer.validated_data["is_available"]
        food_item.save(update_fields=["is_available"])

        return Response(True, status=status.HTTP_200_OK)
