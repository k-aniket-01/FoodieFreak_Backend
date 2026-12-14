
import os
import time
import secrets

from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from accounts.models import User, UserRole
from accounts.serializers import (
    AuthRegisterSerializer,
    AuthLoginSerializer,
    RefreshTokenSerializer,
    AuthUpdatePasswordSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    AuthRegisterResponseSerializer,
    AuthMeResponseSerializer,
)

from utils.auth_utility import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)

from utils.redis_utility import (
    set_value,
    get_value,
    get_delete_value,
)

from utils.mail_utility import send_email


def validation_error(serializer):
    """Return FastAPI-compatible validation status code."""
    if not serializer.is_valid():
        return Response(serializer.errors, status=422)
    return None


def create_token_response(user):
    access_token, _ = create_access_token({
        "sub": str(user.id)
    })

    refresh_token, _ = create_refresh_token({
        "sub": str(user.id)
    })

    return Response({
        "token_type": "Bearer",
        "access_token": access_token,
        "refresh_token": refresh_token,
    })


# ---------------------------------------------------------
# 1. POST /auth/register
# ---------------------------------------------------------

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AuthRegisterSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        data = serializer.validated_data

        try:
            with transaction.atomic():
                user = User.objects.create(
                    name=data["name"],
                    email=data["email"],
                    phone=data["phone"],
                    password=hash_password(data["password"]),
                    is_active=True,
                    created_at=timezone.now(),
                )

                UserRole.objects.create(
                    user_id=user.id,
                    role_id=data["role"],
                )

            return Response(
                AuthRegisterResponseSerializer(user).data,
                status=201,
            )

        except IntegrityError:
            return Response(
                {"detail": "EMAIL/PHONE ALREADY EXISTS"},
                status=409,
            )


# ---------------------------------------------------------
# 2. POST /auth/login (form-based login)
# ---------------------------------------------------------

class FormLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # Original FastAPI endpoint accepts OAuth2 form fields:
        # username and password.
        data = {
            "email": request.data.get("username"),
            "password": request.data.get("password"),
        }

        serializer = AuthLoginSerializer(data=data)

        error = validation_error(serializer)
        if error:
            return error

        return self.authenticate_user(serializer.validated_data)


# ---------------------------------------------------------
# 3. POST /login (JSON login)
# ---------------------------------------------------------

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AuthLoginSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        return self.authenticate_user(serializer.validated_data)

    def authenticate_user(self, data):
        user = User.objects.filter(
            email=data["email"],
            is_active=True,
        ).first()

        if user is None:
            return Response(
                {"detail": "USER NOT FOUND"},
                status=404,
            )

        if not verify_password(data["password"], user.password):
            return Response(
                {"detail": "WRONG CREDENTIALS"},
                status=401,
            )

        return create_token_response(user)


# ---------------------------------------------------------
# 4. POST /auth/refresh
# ---------------------------------------------------------

class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        refresh_token = serializer.validated_data["refresh_token"]
        payload = decode_token(refresh_token)

        if payload is None:
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        if payload.get("type") != "refresh":
            return Response(
                {"detail": "INVALID TOKEN TYPE"},
                status=401,
            )

        blacklist_key = f"blacklist:{payload.get('jti')}"
        blacklist_value = get_value(blacklist_key)

        if blacklist_value == str(payload.get("sub")):
            return Response(
                {"detail": "INVALID TOKEN OR BLACKLISTED"},
                status=401,
            )

        user = User.objects.filter(
            id=payload.get("sub"),
            is_active=True,
        ).first()

        if user is None:
            return Response(
                {"detail": "INVALID USER"},
                status=401,
            )

        return create_token_response(user)


# ---------------------------------------------------------
# 5. PATCH /update/password
# ---------------------------------------------------------

class UpdatePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        serializer = AuthUpdatePasswordSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        data = serializer.validated_data
        user = request.user

        if not verify_password(data["current_password"], user.password):
            return Response(
                {"detail": "WRONG CREDENTIALS"},
                status=422,
            )

        # Preserving the original FastAPI logic exactly.
        is_same = verify_password(
            data["confirm_password"],
            user.password,
        )

        if is_same:
            return Response(
                {
                    "detail":
                    "CURRENT PASSWORD & NEW PASSWORD CANNOT BE SAME"
                },
                status=422,
            )

        user.password = hash_password(data["new_password"])
        user.save(update_fields=["password"])

        return Response(True)


# ---------------------------------------------------------
# 6. GET /auth/me
# ---------------------------------------------------------

class AuthMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = AuthMeResponseSerializer(request.user)
        return Response(serializer.data)


# ---------------------------------------------------------
# 7. POST /auth/logout
# ---------------------------------------------------------

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        refresh_token = serializer.validated_data["refresh_token"]
        payload = decode_token(refresh_token)

        if payload is None:
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        if payload.get("type") != "refresh":
            return Response(
                {"detail": "INVALID TOKEN TYPE"},
                status=401,
            )

        user = request.user

        if str(payload.get("sub")) != str(user.id):
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        ttl = int(payload.get("exp", 0) - time.time())

        if ttl > 0:
            set_value(
                f"blacklist:{payload.get('jti')}",
                str(user.id),
                ex=ttl,
            )

        return Response(True)


# ---------------------------------------------------------
# 8. POST /auth/forgot/password
# ---------------------------------------------------------

class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email=email,
            is_active=True,
        ).first()

        # Original behavior: return true even when user is absent.
        if user is None:
            return Response(True)

        token = secrets.token_urlsafe(50)

        foodiefreak_url = os.getenv("FoodieFreakUrl")
        reset_link = (
            f"{foodiefreak_url}/reset/password?token={token}"
        )

        set_value(
            f"reset_token:{token}",
            user.email,
            ex=300,
        )

        subject = "Rest Your FoodieFreak Account - FoodieFreak"

        text_content = (
            f"Hello {user.name},\n\n"
            f"Use this link to reset your password:\n{reset_link}\n\n"
            "This link expires in 5 minutes."
        )

        html_content = f"""
        <p>Hello {user.name},</p>
        <p>Click the link below to reset your FoodieFreak password:</p>
        <p><a href="{reset_link}">Reset Password</a></p>
        <p>This link expires in 5 minutes.</p>
        """

        send_email(
            subject=subject,
            recipient=user.email,
            text_content=text_content,
            html_content=html_content,
        )

        return Response(True)


# ---------------------------------------------------------
# 9. POST /auth/reset/password?token=...
# ---------------------------------------------------------

class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)

        error = validation_error(serializer)
        if error:
            return error

        token = request.query_params.get("token")

        if not token:
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        email = get_delete_value(f"reset_token:{token}")

        if email is None:
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        user = User.objects.filter(
            email=email,
            is_active=True,
        ).first()

        if user is None:
            return Response(
                {"detail": "INVALID TOKEN"},
                status=401,
            )

        # Original FastAPI behavior does not compare confirm_pass.
        user.password = hash_password(
            serializer.validated_data["password"]
        )

        user.save(update_fields=["password"])

        return Response(True)


from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from accounts.models import User
from orders.models import Order
from payments.models import Payment

from accounts.serializers import (
    UserProfileSerializer,
    UserProfileUpdateSerializer,
    UserOrderSerializer,
    UserPaymentSerializer,
)


class GetUserProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        serializer = UserProfileSerializer(user)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
        

class UpdateUserProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request):

        user = request.user

        serializer = UserProfileUpdateSerializer(
            user,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        response = UserProfileSerializer(user)

        return Response(
            response.data,
            status=status.HTTP_200_OK
        )
        

class DeleteUserProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request):

        user = request.user

        user.is_active = False

        user.save(update_fields=["is_active"])

        return Response(
            {
                "message": "User profile deleted successfully"
            },
            status=status.HTTP_200_OK
        )
        

class GetUserOrdersAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        orders = Order.objects.filter(
            user_id=user.id
        ).order_by("-created_at")

        order_serializer = UserOrderSerializer(
            orders,
            many=True
        )

        response_data = {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "phone": user.phone,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "orders": order_serializer.data
        }

        return Response(
            response_data,
            status=status.HTTP_200_OK
        )
        

class GetUserPaymentsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        payments = Payment.objects.filter(
            order__user_id=user.id
        ).select_related(
            "order"
        ).order_by("-created_at")

        response_data = []

        for payment in payments:

            response_data.append({
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "phone": user.phone,
                "is_active": user.is_active,
                "order_id": payment.order_id,
                "transaction_id": payment.gateway_payment_id,
                "payment_method": payment.payment_method,
                "status": payment.status,
            })

        serializer = UserPaymentSerializer(
            response_data,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
        
        
