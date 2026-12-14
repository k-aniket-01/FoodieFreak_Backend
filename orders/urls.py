
from django.urls import path

from orders.views import (
    PostOrderView,
    GetOrderByIdView,
    GetOrdersHistoryView,
    CancelOrderView,
    GetOrderStatusView,
    GetActiveOrdersView,
    GetCanteenOrdersView,
    GetCanteenOrderDetailsView,
    CanteenOrderStatusTransitionView,
)


urlpatterns = [
    # Customer endpoints
    path("post/order", PostOrderView.as_view()),
    path("get/order/<int:id>", GetOrderByIdView.as_view()),
    path("get/orders/history", GetOrdersHistoryView.as_view()),
    path("order/<int:id>/cancel", CancelOrderView.as_view()),
    path("order/<int:id>/status", GetOrderStatusView.as_view()),
    path("get/orders/active", GetActiveOrdersView.as_view()),

    # Canteen owner endpoints
    path("get/canteen/orders", GetCanteenOrdersView.as_view()),
    path("canteen/order/<int:id>", GetCanteenOrderDetailsView.as_view()),

    path(
        "patch/canteen/order/<int:id>/prepare",
        CanteenOrderStatusTransitionView.as_view(),
        {"transition": "PREPARING"}
    ),
    path(
        "patch/canteen/order/<int:id>/ready",
        CanteenOrderStatusTransitionView.as_view(),
        {"transition": "READY"}
    ),
    path(
        "patch/canteen/order/<int:id>/complete",
        CanteenOrderStatusTransitionView.as_view(),
        {"transition": "COMPLETED"}
    ),
    path(
        "patch/canteen/order/<int:id>/cancel",
        CanteenOrderStatusTransitionView.as_view(),
        {"transition": "CANCELLED"}
    ),
]
