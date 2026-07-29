import os

from dotenv import load_dotenv

load_dotenv()

DEVELOPMENT_SECRET_KEY = "development-only-change-me"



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
    API_TIMEOUT_SECONDS = float(os.getenv("API_TIMEOUT_SECONDS", "10"))
    ORDER_STATUSES = ORDER_STATUSES
    CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
