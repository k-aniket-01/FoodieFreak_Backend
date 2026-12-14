
from django.urls import path

from .views import (
    CreatePaymentView,
    VerifyPaymentView,
    PaymentWebhookView,
    PaymentHistoryView,
    GetPaymentView,
    CreateRefundView,
    RefundWebhookView,
    CanteenPaymentsHistoryView,
)


urlpatterns = [
    path("payment/create", CreatePaymentView.as_view(), name="payment-create"),
    path("payment/verify", VerifyPaymentView.as_view(), name="payment-verify"),

    path("webhook/payment", PaymentWebhookView.as_view(), name="payment-webhook"),
    path("webhook/refund", RefundWebhookView.as_view(), name="refund-webhook"),

    path("payment/history", PaymentHistoryView.as_view(), name="payment-history"),
    path("payment/<int:id>", GetPaymentView.as_view(), name="payment-detail"),

    path("refund/create", CreateRefundView.as_view(), name="refund-create"),

    path(
        "canteen/payments/",
        CanteenPaymentsHistoryView.as_view(),
        name="canteen-payment-history",
    ),
]
