
from rest_framework import serializers


class PostCategorySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )


class PutCategorySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )


class CategoryResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(
        allow_null=True,
        required=False
    )
    is_active = serializers.BooleanField()
