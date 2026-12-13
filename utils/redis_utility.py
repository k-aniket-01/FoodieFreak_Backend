
import redis

from django.conf import settings


redis_cache = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=True
)


def set_value(key: str, value: str, ex: int | None = None):
    """Store a value with an optional expiry in seconds."""
    return redis_cache.set(key, value, ex=ex)


def get_value(key: str):
    """Retrieve a value."""
    return redis_cache.get(key)


def delete_value(key: str):
    """Delete a key."""
    return redis_cache.delete(key)


def get_delete_value(key: str):
    """Atomically retrieve and delete a key."""
    return redis_cache.getdel(key)


def key_exists(key: str) -> bool:
    """Check whether a key exists."""
    return bool(redis_cache.exists(key))


def check_connection() -> bool:
    """Check Redis connectivity."""
    return bool(redis_cache.ping())
