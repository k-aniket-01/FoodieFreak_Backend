from rest_framework import serializers

from cart.models import Cart, CartItem
from food_items.models import FoodItem


# =====================================================
# POST CART ITEM REQUEST
# =====================================================

class PostCartItemSerializer(serializers.Serializer):

    food_item_id = serializers.IntegerField(
        required=True
    )

    quantity = serializers.IntegerField(
        required=True,
        min_value=1
    )

    def validate_food_item_id(self, value):

        if not FoodItem.objects.filter(id=value).exists():
            raise serializers.ValidationError(
                "FOOD ITEM NOT FOUND"
            )

        return value


# =====================================================
# PUT CART ITEM REQUEST
# =====================================================

class PutCartItemSerializer(serializers.Serializer):

    quantity = serializers.IntegerField(
        required=True,
        min_value=1
    )


# =====================================================
# CART ITEMS RESPONSE
# =====================================================

class CartItemsSerializer(serializers.ModelSerializer):

    food_item_id = serializers.IntegerField(
        read_only=True
    )

    name = serializers.CharField(
        source="food_item.name",
        read_only=True
    )

    price = serializers.DecimalField(
        source="food_item.price",
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    sub_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem

        fields = [
            "id",
            "food_item_id",
            "name",
            "price",
            "quantity",
            "sub_total",
        ]

    def get_sub_total(self, obj):

        return obj.food_item.price * obj.quantity


# =====================================================
# CART SUMMARY RESPONSE
# =====================================================

class CartSummarySerializer(serializers.Serializer):

    cart_id = serializers.IntegerField()
    total_items = serializers.IntegerField()
    total_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2
    )


# =====================================================
# GET CART RESPONSE
# =====================================================

class GetCartResponseSerializer(serializers.Serializer):

    cart_id = serializers.IntegerField()

    total_items = serializers.IntegerField()

    total_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    items = CartItemsSerializer(
        many=True
    )