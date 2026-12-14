
from django.urls import path

from food_items.views import (
    PostFoodItemsView,
    GetFoodItemsView,
    GetFoodItemByIdView,
    PutFoodItemView,
    DeleteFoodItemView,
    PatchFoodAvailabilityView
)

urlpatterns = [
    path("post/food/items", PostFoodItemsView.as_view()),
    path("get/food/items", GetFoodItemsView.as_view()),
    path("get/food/item/<int:id>", GetFoodItemByIdView.as_view()),
    path("put/food/item/<int:id>", PutFoodItemView.as_view()),
    path("delete/food/item/<int:id>", DeleteFoodItemView.as_view()),
    path(
        "patch/foods/<int:id>/availability",
        PatchFoodAvailabilityView.as_view()
    ),
]
