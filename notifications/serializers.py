
from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification
        fields = [
            "id",
            "user_id",
            "title",
            "message",
            "is_read",
        ]
        read_only_fields = fields
