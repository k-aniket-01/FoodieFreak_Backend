
import json
import os
import time
from datetime import datetime, time as datetime_time

import razorpay

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status

from accounts.permissions import IsCustomer, IsCanteenOwner

from orders.models import Order
from payments.models import Payment, PaymentEvent, IdempotencyKey, Refund

from utils.payment_utility import razorpay_client

from .serializers import (
    CreatePaymentSerializer,
    VerifyPaymentSerializer,
    RefundRequestSerializer,
    PaymentHistoryQuerySerializer,
    CanteenPaymentsQuerySerializer,
    PaymentResponseSerializer,
)


# ---------------------------------------------------------
# Common helpers
# ---------------------------------------------------------

def payment_pagination(queryset, page, per_page):
    total_records = queryset.count()
    total_pages = (total_records + per_page - 1) // per_page

    start = (page - 1) * per_page
    end = start + per_page

    return queryset[start:end], {
        "page": page,
        "per_page": per_page,
        "total_records": total_records,
        "total_pages": total_pages,
    }


# def payment_event(
#     payment,
#     event_type,
#     event_status=None,
#     request_payload=None,
#     response_payload=None,
# ):
#     return PaymentEvent.objects.create(
#         payment=payment,
#         event_type=event_type,
#         status=event_status,
#         request_payload=request_payload,
#         response_payload=response_payload,
#     )

def payment_event(
    event_type,
    payment=None,
    event_status=None,
    request_payload=None,
    response_payload=None,
):
    return PaymentEvent.objects.create(
        payment=payment,
        event_type=event_type,
        status=event_status,
        request_payload=request_payload,
        response_payload=response_payload,
    )

def verify_webhook_signature(request, signature):
    raw_body = request.body.decode("utf-8")

    razorpay_client.utility.verify_webhook_signature(
        raw_body,
        signature,
        os.getenv("WEBHOOK_SECRET"),
    )

    return raw_body, json.loads(raw_body)


def get_webhook_headers(request):
    signature = request.headers.get("X-Razorpay-Signature")
    event_id = request.headers.get("X-Razorpay-Event-Id")

    if not signature or not event_id:
        return None, None

    return signature, event_id


# ---------------------------------------------------------
# 1. Create payment
# POST /payment/create
# ---------------------------------------------------------

class CreatePaymentView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request):
        serializer = CreatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data["order_id"]

        order = Order.objects.filter(
            id=order_id,
            user=request.user,
        ).first()

        if not order:
            return Response(
                {"detail": "ORDER NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status != "PENDING":
            return Response(
                {"detail": "ORDER IS NOT PAYABLE"},
                status=status.HTTP_409_CONFLICT,
            )

        if order.total_amount <= 0:
            return Response(
                {"detail": "ORDER AMOUNT SHOULD BE GREATER THAN ZERO"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                existing_payment = (
                    Payment.objects.select_for_update()
                    .filter(order_id=order_id)
                    .first()
                )

                if existing_payment:
                    if existing_payment.status == "PENDING":
                        return Response(
                            {
                                "payment_id": existing_payment.id,
                                "id": existing_payment.gateway_order_id,
                                "amount": existing_payment.amount * 100,
                                "currency": existing_payment.currency,
                            },
                            status=status.HTTP_200_OK,
                        )

                    if existing_payment.status not in ["CANCELLED", "FAILED"]:
                        return Response(
                            {"detail": "A PAYMENT IS ALREADY PROCESSED"},
                            status=status.HTTP_409_CONFLICT,
                        )

                payment_details = {
                    "amount": order.total_amount * 100,
                    "currency": "INR",
                    "receipt": f"FF-{int(time.time())}-{order.id}",
                    "partial_payment": False,
                }

                # Create the order at Razorpay.
                gateway_data = razorpay_client.order.create(payment_details)

                payment = Payment.objects.create(
                    order=order,
                    amount=order.total_amount,
                    gateway="RAZORPAY",
                    gateway_order_id=gateway_data.get("id"),
                    currency=gateway_data.get("currency"),
                    status="PENDING",
                )

                payment_event(
                    payment=payment,
                    event_type="GATEWAY_ORDER_CREATED",
                    event_status="PENDING",
                    request_payload=payment_details,
                    response_payload=gateway_data,
                )

                response_data = dict(gateway_data)
                response_data["payment_id"] = payment.id

                return Response(response_data, status=status.HTTP_201_CREATED)

        except razorpay.errors.BadRequestError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------
# 2. Verify payment
# POST /payment/verify
# ---------------------------------------------------------

class VerifyPaymentView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        payment = Payment.objects.select_related("order").filter(
            id=data["payment_id"]
        ).first()

        if not payment:
            return Response(
                {"detail": "NOT FOUND"},
                status=status.HTTP_409_CONFLICT,
            )

        if payment.status == "SUCCESS":
            return Response(True, status=status.HTTP_200_OK)

        try:
            signature_data = {
                "razorpay_order_id": data["razorpay_order_id"],
                "razorpay_payment_id": data["razorpay_payment_id"],
                "razorpay_signature": data["razorpay_signature"],
            }

            razorpay_client.utility.verify_payment_signature(signature_data)

            gateway_payment = razorpay_client.payment.fetch(
                data["razorpay_payment_id"]
            )

            if gateway_payment.get("order_id") != payment.gateway_order_id:
                return Response(
                    {"detail": "INVALID ORDER ID"},
                    status=status.HTTP_409_CONFLICT,
                )

            gateway_status = gateway_payment.get("status")

            with transaction.atomic():
                payment = Payment.objects.select_for_update().select_related(
                    "order"
                ).get(id=payment.id)

                if gateway_status == "captured":
                    payment.status = "SUCCESS"
                    payment.order.status = "PREPARING"
                    payment.order.save(update_fields=["status"])

                elif gateway_status == "failed":
                    payment.status = "FAILED"

                else:
                    return Response(
                        {
                            "status": False,
                            "message": (
                                f"Payment is not complete. "
                                f"Current status: {gateway_status}"
                            ),
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                payment.gateway_payment_id = gateway_payment.get("id")
                payment.payment_method = gateway_payment.get("method")
                payment.save(
                    update_fields=[
                        "status",
                        "gateway_payment_id",
                        "payment_method",
                    ]
                )

                payment_event(
                    payment=payment,
                    event_type="PAYMENT_SUCCESS",
                    event_status="SUCCESS",
                    request_payload=data,
                    response_payload=gateway_payment,
                )

            return Response(True, status=status.HTTP_200_OK)

        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"detail": "Invalid payment signature"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"status": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


# ---------------------------------------------------------
# 3. Payment webhook
# POST /webhook/payment
# ---------------------------------------------------------

class PaymentWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        signature, event_id = get_webhook_headers(request)

        if not signature or not event_id:
            return Response(
                {"detail": "Missing Razorpay webhook headers"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            raw_body, payload = verify_webhook_signature(request, signature)
        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"detail": "Invalid webhook signature"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            event_data = payload["payload"]["payment"]["entity"]
            gateway_order_id = event_data.get("order_id")

            with transaction.atomic():
                if IdempotencyKey.objects.filter(key=event_id).exists():
                    return Response(
                        {"success": True, "duplicate": True},
                        status=status.HTTP_200_OK,
                    )

                payment = (
                    Payment.objects.select_for_update()
                    .filter(gateway_order_id=gateway_order_id)
                    .first()
                )

                if not payment:
                    return Response(
                        {"success": True},
                        status=status.HTTP_200_OK,
                    )

                event_name = payload.get("event")
                gateway_status = event_data.get("status")

                payment.payment_method = event_data.get("method")
                payment.gateway_payment_id = event_data.get("id")

                if event_name == "payment.captured":
                    timestamp = event_data.get("created_at")

                    payment.status = "SUCCESS"

                    if timestamp:
                        payment.paid_at = datetime.fromtimestamp(
                            timestamp,
                            tz=datetime.now().astimezone().tzinfo,
                        )

                    order = Order.objects.select_for_update().get(
                        id=payment.order_id
                    )
                    order.status = "PREPARING"
                    order.save(update_fields=["status"])

                elif event_name == "payment.authorized":
                    payment.status = "PROCESSING"

                elif event_name == "payment.failed":
                    payment.status = "FAILED"
                    payment.failure_reason = event_data.get("error_reason")

                payment.save()

                payment_event(
                    payment=payment,
                    event_type=event_name,
                    event_status=gateway_status,
                    request_payload=payload,
                )

                IdempotencyKey.objects.create(
                    key=event_id,
                    payment=payment,
                    endpoint=event_name,
                )

            return Response({"success": True}, status=status.HTTP_200_OK)

        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------
# 4. Customer payment history
# GET /payment/history
# ---------------------------------------------------------

class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request):
        serializer = PaymentHistoryQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        params = serializer.validated_data

        queryset = Payment.objects.filter(
            order__user=request.user
        )

        if params.get("id") is not None:
            queryset = queryset.filter(id=params["id"])

        if params.get("gateway_order_id"):
            queryset = queryset.filter(
                gateway_order_id=params["gateway_order_id"]
            )

        if params.get("gateway_payment_id"):
            queryset = queryset.filter(
                gateway_payment_id=params["gateway_payment_id"]
            )

        if params.get("amount") is not None:
            queryset = queryset.filter(amount=params["amount"])

        if params.get("status"):
            queryset = queryset.filter(status=params["status"])

        if params.get("order_id") is not None:
            queryset = queryset.filter(order_id=params["order_id"])

        if params.get("start_date"):
            queryset = queryset.filter(
                created_at__date__gte=params["start_date"]
            )

        if params.get("end_date"):
            queryset = queryset.filter(
                created_at__date__lte=params["end_date"]
            )

        sort_by = params["sort_by"]
        if params["sort_order"] == "DESC":
            sort_by = f"-{sort_by}"

        queryset = queryset.order_by(sort_by, "-id")

        page_data, pagination = payment_pagination(
            queryset,
            params["page"],
            params["per_page"],
        )

        payments = PaymentResponseSerializer(
            page_data,
            many=True,
        ).data

        return Response(
            {
                "data": payments,
                "pagination": pagination,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# 5. Get customer payment by ID
# GET /payment/<id>
# ---------------------------------------------------------

class GetPaymentView(APIView):
    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request, id):
        payment = Payment.objects.filter(
            id=id,
            order__user=request.user,
        ).first()

        if not payment:
            return Response(
                {"detail": "ORDER NOT FOUND"},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            PaymentResponseSerializer(payment).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# 6. Create refund
# POST /refund/create
# ---------------------------------------------------------

class CreateRefundView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def post(self, request):
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        try:
            with transaction.atomic():
                # payment = (
                #     Payment.objects.select_for_update()
                #     .select_related("order")
                #     .filter(id=data["payment_id"])
                #     .first()
                # )
                payment = (
                    Payment.objects.select_for_update(of=("self",))
                    .select_related("order")
                    .filter(id=data["payment_id"])
                    .first()
                )

                if not payment:
                    return Response(
                        {"detail": "PAYMENT DETAILS NOT FOUND"},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                if payment.status != "SUCCESS":
                    return Response(
                        {"detail": "PAYMENT CANNOT BE REFUNDED"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if payment.order.status not in ["PENDING", "PREPARING"]:
                    return Response(
                        {"detail": "PAYMENT CANNOT BE REFUNDED"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if Refund.objects.filter(payment_id=payment.id).exists():
                    return Response(
                        {"detail": "A REFUND ALREADY PROCESSED"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                refund_amount = int(payment.amount * 100)

                gateway_data = razorpay_client.payment.refund(
                    payment.gateway_payment_id,
                    {
                        "amount": refund_amount,
                        "speed": "normal",
                    },
                )

                Refund.objects.create(
                    payment=payment,
                    gateway_refund_id=gateway_data.get("id"),
                    amount=gateway_data.get("amount", 0) // 100,
                    status=gateway_data.get("status"),
                    speed_requested=gateway_data.get("speed_requested"),
                    speed_processed=gateway_data.get("speed_processed"),
                )

                payment.status = "REFUND_CREATED"
                payment.order.status = "CANCELLED"

                payment.save(update_fields=["status"])
                payment.order.save(update_fields=["status"])

                payment_event(
                    payment=payment,
                    event_type=gateway_data.get("entity"),
                    event_status=gateway_data.get("status"),
                    request_payload=data,
                    response_payload=gateway_data,
                )

            return Response(True, status=status.HTTP_200_OK)

        except razorpay.errors.BadRequestError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------
# 7. Refund webhook
# POST /webhook/refund
# ---------------------------------------------------------

class RefundWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        signature, event_id = get_webhook_headers(request)

        if not signature or not event_id:
            return Response(
                {"detail": "Missing Razorpay webhook headers"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            raw_body, payload = verify_webhook_signature(request, signature)
        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"detail": "Invalid webhook signature"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            event_data = payload["payload"]["refund"]["entity"]

            with transaction.atomic():
                if IdempotencyKey.objects.filter(key=event_id).exists():
                    return Response(
                        {"success": False, "duplicate": True},
                        status=status.HTTP_200_OK,
                    )

                refund = (
                    Refund.objects.select_for_update()
                    .filter(gateway_refund_id=event_data.get("id"))
                    .first()
                )

                if not refund:
                    return Response(
                        {"success": False},
                        status=status.HTTP_200_OK,
                    )

                refund.status = event_data.get("status")
                refund.speed_requested = event_data.get("speed_requested")
                refund.speed_processed = event_data.get("speed_processed")
                refund.save(
                    update_fields=[
                        "status",
                        "speed_requested",
                        "speed_processed",
                    ]
                )

                payment_event(
                    payment=refund.payment_id,
                    event_type=payload.get("event"),
                    event_status=event_data.get("status"),
                    request_payload=payload,
                )

                IdempotencyKey.objects.create(
                    key=event_id,
                    payment_id=refund.payment_id,
                    endpoint=payload.get("event"),
                )

            return Response(True, status=status.HTTP_200_OK)

        except Exception as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ---------------------------------------------------------
# 8. Canteen payment history
# POST /canteen/payments/
# ---------------------------------------------------------

class CanteenPaymentsHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsCanteenOwner]

    def post(self, request):
        serializer = CanteenPaymentsQuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        params = serializer.validated_data

        queryset = Payment.objects.select_related(
            "order",
            "order__user",
        ).all()

        # The original FastAPI service had its filter and sorting
        # calls commented out. This migration applies the filters
        # exposed by CanteenPaymentsRequestSchema.

        if params.get("id") is not None:
            queryset = queryset.filter(id=params["id"])

        if params.get("order_id") is not None:
            queryset = queryset.filter(order_id=params["order_id"])

        if params.get("gateway"):
            queryset = queryset.filter(gateway=params["gateway"])

        if params.get("amount") is not None:
            queryset = queryset.filter(amount=params["amount"])

        if params.get("payment_method"):
            queryset = queryset.filter(
                payment_method=params["payment_method"]
            )

        if params.get("status"):
            queryset = queryset.filter(status=params["status"])

        queryset = queryset.order_by("-created_at", "-id")

        page_data, pagination = payment_pagination(
            queryset,
            params["page"],
            params["per_page"],
        )

        response_data = [
            {
                "order_id": payment.order_id,
                "name": payment.order.user.name,
                "status": payment.status,
                "payment_id": payment.id,
                "amount": payment.amount,
                "gateway": payment.gateway,
                "payment_method": payment.payment_method,
            }
            for payment in page_data
        ]

        return Response(
            {
                "pagination": pagination,
                "data": response_data,
            },
            status=status.HTTP_200_OK,
        )
