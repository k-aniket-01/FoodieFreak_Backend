
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from django.conf import settings
from jose import JWTError, jwt
from passlib.context import CryptContext


# --------------------------------------------------
# Configuration
# --------------------------------------------------

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 2


# --------------------------------------------------
# Password Utilities
# --------------------------------------------------

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:
    """Generate a bcrypt password hash."""
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """Verify a password against an existing bcrypt hash."""
    return pwd_context.verify(
        plain_password,
        hashed_password
    )


# --------------------------------------------------
# JWT Utilities
# --------------------------------------------------

def create_access_token(data: dict) -> tuple[str, str]:
    """Generate an access token and its JTI."""

    payload = data.copy()

    jti = str(uuid4())

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload.update({
        "exp": expire,
        "type": "access",
        "jti": jti
    })

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token, jti


def create_refresh_token(data: dict) -> tuple[str, str]:
    """Generate a refresh token and its JTI."""

    payload = data.copy()

    jti = str(uuid4())

    expire = datetime.now(timezone.utc) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )

    payload.update({
        "exp": expire,
        "type": "refresh",
        "jti": jti
    })

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token, jti


def decode_token(token: str):
    """Decode and validate an HS256 JWT."""

    try:
        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

    except JWTError:
        return None
