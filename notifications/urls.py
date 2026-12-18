
from django.urls import path

from .views import (
    GetNotificationView,
    UnreadNotificationView,
    ReadNotificationView,
    ReadAllNotificationView,
    DeleteNotificationView,
    CreateNotificationView,
)


urlpatterns = [

    path(
        "notification/get",
        GetNotificationView.as_view(),
        name="get-notification"
    ),

    path(
        "notification/unread",
        UnreadNotificationView.as_view(),
        name="unread-notification"
    ),

    path(
        "notification/<int:id>/read",
        ReadNotificationView.as_view(),
        name="read-notification"
    ),

    path(
        "notification/read/all",
        ReadAllNotificationView.as_view(),
        name="read-all-notification"
    ),

    path(
        "notification/<int:id>/delete",
        DeleteNotificationView.as_view(),
        name="delete-notification"
    ),

    path(
        "notification/create",
        CreateNotificationView.as_view(),
        name="create-notification"
    ),

]
