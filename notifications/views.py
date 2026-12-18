
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from .models import Notification
from .serializers import NotificationSerializer


class GetNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        notifications = Notification.objects.filter(
            user_id=request.user.id
        )

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class UnreadNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        notifications = Notification.objects.filter(
            user_id=request.user.id,
            is_read=False
        ).order_by("-created_at")

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class ReadNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, id):

        notification = Notification.objects.filter(
            id=id,
            user_id=request.user.id
        ).first()

        if not notification:
            return Response(
                {"detail": "NOTIFICATION NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        notification.is_read = True
        notification.save(update_fields=["is_read"])

        return Response(
            True,
            status=status.HTTP_200_OK
        )


class ReadAllNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request):

        notifications = Notification.objects.filter(
            user_id=request.user.id,
            is_read=False
        )

        count = notifications.count()

        if count == 0:
            return Response(
                {"detail": "NOTIFICATION NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        notifications.update(is_read=True)

        return Response(
            {
                "status": True,
                "message": f"All {count} notifications marked as read."
            },
            status=status.HTTP_200_OK
        )


class DeleteNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, id):

        notification = Notification.objects.filter(
            id=id,
            user_id=request.user.id
        ).first()

        if not notification:
            return Response(
                {"detail": "NOTIFICATION NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND
            )

        notification.delete()

        return Response(
            True,
            status=status.HTTP_200_OK
        )


class CreateNotificationView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        user_id = request.data.get("user_id")
        title = request.data.get("title")
        message = request.data.get("message")

        if not user_id or not title or not message:
            return Response(
                {"detail": "user_id, title and message are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        notification = Notification.objects.create(
            user_id=user_id,
            title=title,
            message=message
        )

        serializer = NotificationSerializer(notification)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )
