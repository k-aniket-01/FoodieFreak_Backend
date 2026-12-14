
from django.urls import path

from accounts.views import (
    RegisterView,
    FormLoginView,
    LoginView,
    RefreshTokenView,
    UpdatePasswordView,
    AuthMeView,
    LogoutView,
    ForgotPasswordView,
    ResetPasswordView,
)
from accounts.views import (
    GetUserProfileAPIView,
    UpdateUserProfileAPIView,
    DeleteUserProfileAPIView,
    GetUserOrdersAPIView,
    GetUserPaymentsAPIView,
)

urlpatterns = [
    path("auth/register", RegisterView.as_view(), name="auth-register"),
    path("auth/login", FormLoginView.as_view(), name="auth-form-login"),
    path("login", LoginView.as_view(), name="login"),
    path("auth/refresh", RefreshTokenView.as_view(), name="auth-refresh"),
    path("update/password", UpdatePasswordView.as_view(), name="update-password"),
    path("auth/me", AuthMeView.as_view(), name="auth-me"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("auth/forgot/password", ForgotPasswordView.as_view(), name="forgot-password"),
    path("auth/reset/password", ResetPasswordView.as_view(), name="reset-password"),
    path(
    "get/user/profile",
    GetUserProfileAPIView.as_view(),
    name="get-user-profile"
),

path(
    "put/user/profile",
    UpdateUserProfileAPIView.as_view(),
    name="update-user-profile"
),

path(
    "delete/user/profile",
    DeleteUserProfileAPIView.as_view(),
    name="delete-user-profile"
),

path(
    "get/users/orders",
    GetUserOrdersAPIView.as_view(),
    name="get-user-orders"
),

path(
    "get/users/payments",
    GetUserPaymentsAPIView.as_view(),
    name="get-user-payments"
),
]
