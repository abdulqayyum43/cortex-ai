from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from config import settings

limiter = Limiter(key_func=get_remote_address)

_key_store = None


def set_key_store(store):
    global _key_store
    _key_store = store


def get_tier_limit(request: Request) -> str:
    api_key = request.headers.get("x-api-key", "")
    tier = _key_store.tier(api_key) if (_key_store and _key_store.exists(api_key)) else "free"
    limits = {
        "free":       "10/minute",
        "pro":        "60/minute",
        "team":       "200/minute",
        "enterprise": "1000/minute",
    }
    return limits.get(tier, "10/minute")
