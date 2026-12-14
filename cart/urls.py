from django.urls import path

from cart.views import (
    PostCartItemAPIView,
    GetCartItemsAPIView,
    UpdateCartItemAPIView,
    DeleteCartItemAPIView,
    ClearCartItemsAPIView,
    GetCartSummaryAPIView,
)

urlpatterns = [

    path(
        "post/cart/item",
        PostCartItemAPIView.as_view(),
        name="post-cart-item"
    ),

    path(
        "get/cart/items",
        GetCartItemsAPIView.as_view(),
        name="get-cart-items"
    ),

    path(
        "put/cart/item/<int:id>",
        UpdateCartItemAPIView.as_view(),
        name="put-cart-item"
    ),

    path(
        "delete/cart/item/<int:id>",
        DeleteCartItemAPIView.as_view(),
        name="delete-cart-item"
    ),

    path(
        "clear/cart/items",
        ClearCartItemsAPIView.as_view(),
        name="clear-cart-items"
    ),

    path(
        "get/cart/summery",
        GetCartSummaryAPIView.as_view(),
        name="get-cart-summary"
    ),

]