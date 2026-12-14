from django.db import transaction
from django.db.models import Count, Sum, F, DecimalField, ExpressionWrapper
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from cart.models import Cart, CartItem
from food_items.models import FoodItem

from cart.serializers import (
    PostCartItemSerializer,
    PutCartItemSerializer,
    CartItemsSerializer,
    CartSummarySerializer,
    GetCartResponseSerializer,
)


class PostCartItemAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = PostCartItemSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        food_item_id = serializer.validated_data["food_item_id"]
        quantity = serializer.validated_data["quantity"]

        user = request.user

        with transaction.atomic():

            cart, created = Cart.objects.get_or_create(
                user_id=user.id
            )

            cart_item, item_created = CartItem.objects.get_or_create(
                cart_id=cart.id,
                food_item_id=food_item_id,
                defaults={
                    "quantity": quantity
                }
            )

            if not item_created:

                cart_item.quantity += quantity

                cart_item.save(
                    update_fields=["quantity"]
                )

        return Response(
            True,
            status=status.HTTP_200_OK
        )
        
class GetCartItemsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        cart = Cart.objects.filter(
            user_id=user.id
        ).first()

        if cart is None:

            return Response(
                [],
                status=status.HTTP_200_OK
            )

        cart_items = (
            CartItem.objects
            .filter(cart_id=cart.id)
            .select_related("food_item")
        )

        if not cart_items.exists():

            return Response(
                {
                    "cart_id": cart.id,
                    "message": "CART IS EMPTY",
                    "total_items": 0,
                    "total_amount": 0,
                    "items": []
                },
                status=status.HTTP_200_OK
            )

        summary = cart_items.aggregate(
            total_items=Count("id"),
            total_amount=Sum(
                ExpressionWrapper(
                    F("quantity") * F("food_item__price"),
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2
                    )
                )
            )
        )

        items_serializer = CartItemsSerializer(
            cart_items,
            many=True
        )

        response_data = {
            "cart_id": cart.id,
            "total_items": summary["total_items"] or 0,
            "total_amount": summary["total_amount"] or 0,
            "items": items_serializer.data
        }

        return Response(
            response_data,
            status=status.HTTP_200_OK
        )
        

class UpdateCartItemAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request, id):

        serializer = PutCartItemSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = request.user

        cart = Cart.objects.filter(
            user_id=user.id
        ).first()

        if cart is None:

            return Response(
                {"message": "CART NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_item = CartItem.objects.filter(
            id=id,
            cart_id=cart.id
        ).first()

        if cart_item is None:

            return Response(
                {"message": "ITEM NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_item.quantity = serializer.validated_data["quantity"]

        cart_item.save(
            update_fields=["quantity"]
        )

        return Response(
            True,
            status=status.HTTP_200_OK
        )
        

class DeleteCartItemAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, id):

        user = request.user

        cart = Cart.objects.filter(
            user_id=user.id
        ).first()

        if cart is None:

            return Response(
                {"message": "CART NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_item = CartItem.objects.filter(
            id=id,
            cart_id=cart.id
        ).first()

        if cart_item is None:

            return Response(
                {"message": "ITEM NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_item.delete()

        return Response(
            True,
            status=status.HTTP_200_OK
        )
        


class ClearCartItemsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request):

        user = request.user

        cart = Cart.objects.filter(
            user_id=user.id
        ).first()

        if cart is None:

            return Response(
                {"message": "CART NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        deleted_count, deleted_details = CartItem.objects.filter(
            cart_id=cart.id
        ).delete()

        if deleted_count == 0:

            return Response(
                {"message": "NO ITEM FOUND TO REMOVE"},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            True,
            status=status.HTTP_200_OK
        )
        
        

class GetCartSummaryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        cart = Cart.objects.filter(
            user_id=user.id
        ).first()

        if cart is None:

            return Response(
                {"message": "CART NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_items = CartItem.objects.filter(
            cart_id=cart.id
        )

        summary = cart_items.aggregate(
            total_items=Count("id"),
            total_amount=Sum(
                ExpressionWrapper(
                    F("quantity") * F("food_item__price"),
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2
                    )
                )
            )
        )

        if summary["total_items"] is None:

            return Response(
                {
                    "cart_id": cart.id,
                    "message": "CART IS EMPTY",
                    "total_items": 0,
                    "total_amount": 0
                },
                status=status.HTTP_200_OK
            )

        response_data = {
            "cart_id": cart.id,
            "total_items": summary["total_items"],
            "total_amount": summary["total_amount"] or 0
        }

        return Response(
            response_data,
            status=status.HTTP_200_OK
        )
        
        
