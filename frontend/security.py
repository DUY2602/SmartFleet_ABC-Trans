import hmac
import secrets

from flask import current_app, request, session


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
