
from rest_framework import serializers


class FoodItemRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )
    price = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0
    )
    category_id = serializers.IntegerField()


class PatchFoodAvailabilitySerializer(serializers.Serializer):
    is_available = serializers.BooleanField()


class CategorySubSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(
        required=False,
        allow_null=True
    )
    is_active = serializers.BooleanField()


class FoodItemResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(
        required=False,
        allow_null=True
    )
    price = serializers.IntegerField(
        required=False,
        allow_null=True
    )
    is_active = serializers.BooleanField()
    category_id = serializers.IntegerField()
    category = CategorySubSerializer(read_only=True)
