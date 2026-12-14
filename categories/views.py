
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from categories.models import Category
from categories.serializers import (
    PostCategorySerializer,
    PutCategorySerializer,
    CategoryResponseSerializer
)

# Replace this with your existing owner permission class.
from accounts.permissions import IsCanteenOwner


class PostCategoryView(APIView):
    permission_classes = [IsCanteenOwner]

    def post(self, request):
        serializer = PostCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                Category.objects.create(**serializer.validated_data)

            return Response(True, status=status.HTTP_201_CREATED)

        except IntegrityError:
            return Response(
                {"detail": "CATEGORY EXISTS"},
                status=status.HTTP_409_CONFLICT
            )


class GetCategoriesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = Category.objects.filter(is_active=True).order_by("id")

        serializer = CategoryResponseSerializer(
            categories,
            many=True
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class GetCategoryByIdView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, id):
        category = Category.objects.filter(
            id=id,
            is_active=True
        ).first()

        if category is None:
            return Response(
                {"detail": "CATEGORY NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = CategoryResponseSerializer(category)

        return Response(serializer.data, status=status.HTTP_200_OK)


class PutCategoryView(APIView):
    permission_classes = [IsCanteenOwner]

    def put(self, request, id):
        category = Category.objects.filter(
            id=id,
            is_active=True
        ).first()

        if category is None:
            return Response(
                {"detail": "CATEGORY NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = PutCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        for field, value in serializer.validated_data.items():
            setattr(category, field, value)

        try:
            category.save()
            return Response(True, status=status.HTTP_200_OK)

        except IntegrityError:
            return Response(
                {"detail": "CATEGORY EXISTS"},
                status=status.HTTP_409_CONFLICT
            )


class DeleteCategoryView(APIView):
    permission_classes = [IsCanteenOwner]

    def delete(self, request, id):
        category = Category.objects.filter(
            id=id,
            is_active=True
        ).first()

        if category is None:
            return Response(
                {"detail": "CATEGORY NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        category.is_active = False
        category.save(update_fields=["is_active"])

        return Response(True, status=status.HTTP_200_OK)
