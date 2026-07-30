import hmac
import secrets

from flask import current_app, request, session

_ADMIN_PASSWORD_CACHE: str | None = None


def get_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def csrf_is_valid() -> bool:
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    expected = session.get("_csrf_token")
    supplied = request.form.get("csrf_token")
    return (
        isinstance(expected, str)
        and isinstance(supplied, str)
        and hmac.compare_digest(expected, supplied)
    )


def get_current_user() -> dict | None:
    user_id = session.get("user_id")
    role = session.get("user_role")
    name = session.get("user_name")
    if user_id is None or role is None:
        return None
    user = {"user_id": user_id, "role": role, "name": name}
    driver_id = session.get("driver_id")
    if driver_id is not None:
        user["driver_id"] = driver_id
    return user


def is_authenticated() -> bool:
    return session.get("user_id") is not None


def is_admin() -> bool:
    return session.get("user_role") == "admin"


def login_user(user_id: int, name: str, role: str = "customer", driver_id: int | None = None) -> None:
    session["user_id"] = user_id
    session["user_name"] = name
    session["user_role"] = role
    if driver_id is not None:
        session["driver_id"] = driver_id
    session.permanent = True


def logout_user() -> None:
    session.pop("user_id", None)
    session.pop("user_name", None)
    session.pop("user_role", None)
    session.pop("is_admin", None)
    session.pop("driver_id", None)
