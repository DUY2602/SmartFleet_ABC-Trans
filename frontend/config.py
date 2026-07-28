import os
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DEVELOPMENT_SECRET_KEY = "development-only-change-me"

SEEDED_CUSTOMERS: tuple[dict[str, Any], ...] = (
    {"customer_id": 1, "name": "Nguyen Minh Anh", "account_class": "INDIVIDUAL",
     "email": "minhanh@example.vn"},
    {"customer_id": 2, "name": "Tran Gia Bao", "account_class": "INDIVIDUAL",
     "email": "giabao@example.vn"},
    {"customer_id": 3, "name": "Saigon Retail Company", "account_class": "B2B",
     "email": "info@saigonretail.vn"},
    {"customer_id": 4, "name": "Mekong Foods Distribution", "account_class": "B2B",
     "email": "ops@mekongfoods.vn"},
)

SEEDED_ADMINS: tuple[dict[str, Any], ...] = (
    {"user_id": 100, "name": "System Admin", "email": "admin@smartfleet.vn"},
)

ORDER_STATUSES: tuple[str, ...] = (
    "PENDING_APPROVAL",
    "APPROVED_PENDING_PAYMENT",
    "CONFIRMED_FOR_DISPATCH",
    "DISPATCHED",
    "COMPLETED",
    "REJECTED",
    "PENDING_CLARIFICATION",
)


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    APP_ENV = os.getenv("APP_ENV", "development")
    FASTAPI_URL = os.getenv("FASTAPI_URL", "http://127.0.0.1:8000").rstrip("/")
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG = _as_bool(os.getenv("FLASK_DEBUG"), default=APP_ENV == "development")
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", DEVELOPMENT_SECRET_KEY)
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin")
    GOGODUK_API_KEY = os.getenv("GOGODUK_API_KEY", "")
    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    SEEDED_CUSTOMER_PASSWORD = os.getenv("SEEDED_CUSTOMER_PASSWORD", "password")
    API_TIMEOUT_SECONDS = float(os.getenv("API_TIMEOUT_SECONDS", "10"))
    SEEDED_CUSTOMERS = SEEDED_CUSTOMERS
    SEEDED_ADMINS = SEEDED_ADMINS
    ORDER_STATUSES = ORDER_STATUSES
    CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
