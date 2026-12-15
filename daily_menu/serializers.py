
from datetime import date

from rest_framework import serializers


class DailyMenuFoodItemSerializer(serializers.Serializer):
    food_item_id = serializers.IntegerField()
    available_qty = serializers.IntegerField(min_value=0)


class DailyMenuRequestSerializer(serializers.Serializer):
    menu_date = serializers.DateField(default=date.today)
    food_items = DailyMenuFoodItemSerializer(many=True, required=True)


class PutDailyMenuSerializer(serializers.Serializer):
    menu_date = serializers.DateField(default=date.today)
    available_qty = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0
    )
    is_available = serializers.BooleanField(required=False)


class DailyMenuHistorySerializer(serializers.Serializer):
    menu_date = serializers.DateField(required=False, allow_null=True)
    id = serializers.IntegerField(required=False, allow_null=True)
    food_item_id = serializers.IntegerField(required=False, allow_null=True)
    is_available = serializers.BooleanField(required=False, allow_null=True)
    pagination = serializers.DictField(required=False, allow_null=True)

class FoodItemSerializer(serializers.Serializer):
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
    is_available = serializers.BooleanField()
    is_active = serializers.BooleanField()
    category_id = serializers.IntegerField()

class DailyMenuResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    menu_date = serializers.DateField()
    food_item_id = serializers.IntegerField()
    available_qty = serializers.IntegerField(allow_null=True)
    is_available = serializers.BooleanField()
    food_item = FoodItemSerializer()
