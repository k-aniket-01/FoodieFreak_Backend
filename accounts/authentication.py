
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from accounts.models import User
from utils.auth_utility import decode_token


class JWTAuthentication(BaseAuthentication):

    def authenticate(self, request):

        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed("Invalid authorization header")

        token = parts[1]

        payload = decode_token(token)

        if payload is None:
            raise AuthenticationFailed("Invalid token")

        if payload.get("type") != "access":
            raise AuthenticationFailed("Invalid token type")

        user_id = payload.get("sub")

        if not user_id:
            raise AuthenticationFailed("Invalid token")

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise AuthenticationFailed("Invalid token")

        user = User.objects.filter(
            id=user_id,
            is_active=True
        ).first()

        if user is None:
            raise AuthenticationFailed("Invalid token")

        return user, token

    def authenticate_header(self, request):
        return "Bearer"
