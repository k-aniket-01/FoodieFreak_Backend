
from rest_framework import serializers
from accounts.models import User


class AuthRegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=255)
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    role = serializers.IntegerField(default=1)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("EMAIL/PHONE ALREADY EXISTS")
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("EMAIL/PHONE ALREADY EXISTS")
        return value

    def validate_role(self, value):
        if value not in [1, 3]:
            raise serializers.ValidationError("Invalid role")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Password do not match"
            })
        return attrs


class AuthLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class RefreshTokenSerializer(serializers.Serializer):
    refresh_token = serializers.CharField()


class AuthUpdatePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)
    confirm_pass = serializers.CharField(write_only=True)


class AuthRegisterResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "email", "phone"]


class AuthMeResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField(allow_null=True)
    roles = serializers.ListField(required=False)
    carts = serializers.ListField(required=False)
    orders = serializers.ListField(required=False)



from cart.models import Cart
from orders.models import Order


class RoleResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(
        allow_null=True,
        required=False
    )


class OrderResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            "id",
            "user_id",
            "total_amount",
            "status",
        ]


class CartResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cart
        fields = ["id", "user_id"]


class AuthMeResponseSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    carts = CartResponseSerializer(many=True, read_only=True)
    orders = OrderResponseSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "roles",
            "carts",
            "orders",
        ]

    def get_roles(self, obj):
        roles = [
            user_role.role
            for user_role in obj.userrole_set.select_related("role").all()
        ]

        return RoleResponseSerializer(roles, many=True).data



from rest_framework import serializers
from accounts.models import User


class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "is_active",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "is_active",
            "created_at",
        ]


class UserProfileUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "name",
            "email",
            "phone",
        ]


class UserOrderSerializer(serializers.Serializer):

    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    total_items = serializers.IntegerField()
    total_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2
    )
    status = serializers.CharField()
    created_at = serializers.DateTimeField()


class UserPaymentSerializer(serializers.Serializer):

    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField(allow_null=True)
    is_active = serializers.BooleanField()
    order_id = serializers.IntegerField()
    transaction_id = serializers.CharField(allow_null=True)
    payment_method = serializers.CharField(allow_null=True)
    status = serializers.CharField()