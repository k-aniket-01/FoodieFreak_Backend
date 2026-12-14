
from django.urls import path

from categories.views import (
    PostCategoryView,
    GetCategoriesView,
    GetCategoryByIdView,
    PutCategoryView,
    DeleteCategoryView
)

urlpatterns = [
    path("post/category", PostCategoryView.as_view()),
    path("get/categories", GetCategoriesView.as_view()),
    path("get/category/<int:id>", GetCategoryByIdView.as_view()),
    path("put/category/<int:id>", PutCategoryView.as_view()),
    path("delete/category/<int:id>", DeleteCategoryView.as_view()),
]
