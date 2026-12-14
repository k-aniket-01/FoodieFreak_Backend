
from django.urls import path

from daily_menu.views import (
    PostDailyMenuView,
    GetTodayDailyMenuView,
    GetDailyMenuView,
    PutDailyMenuView,
    DeleteDailyMenuItemView,
    GetDailyMenuHistoryView
)

urlpatterns = [
    path("post/daily/menu", PostDailyMenuView.as_view()),
    path("get/daily/menu/", GetTodayDailyMenuView.as_view()),
    path("get/daily/menu/<str:dt>", GetDailyMenuView.as_view()),
    path("put/daily/menu/<int:id>", PutDailyMenuView.as_view()),
    path("delete/daily/menu/item/<int:id>", DeleteDailyMenuItemView.as_view()),
    path("get/daily/menu/history", GetDailyMenuHistoryView.as_view()),
]
