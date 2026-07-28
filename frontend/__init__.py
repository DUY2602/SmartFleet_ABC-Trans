from typing import Any

from flask import Flask, render_template, session
from werkzeug.exceptions import HTTPException

from frontend.api_client import ApiClient
from frontend.config import DEVELOPMENT_SECRET_KEY, Config
from frontend.filters import format_datetime, format_number, status_label
from frontend.routes import main_bp
from frontend.security import (
    get_csrf_token,
    is_authenticated,
    register_user_password,
)


def _jinja_current_user() -> dict | None:
    user_id = session.get("user_id")
    role = session.get("user_role")
    name = session.get("user_name")
    if user_id is None or role is None:
        return None
    return {"user_id": user_id, "role": role, "name": name}


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if not test_config or "SESSION_COOKIE_SECURE" not in test_config:
        app.config["SESSION_COOKIE_SECURE"] = app.config.get("APP_ENV") not in {
            "development",
            "testing",
        }

    if app.config.get("APP_ENV") not in {"development", "testing"}:
        if app.config.get("SECRET_KEY") == DEVELOPMENT_SECRET_KEY:
            raise RuntimeError("FLASK_SECRET_KEY must be configured outside development")

    api_client = app.config.get("API_CLIENT") or ApiClient(
        app.config["FASTAPI_URL"],
        timeout=app.config["API_TIMEOUT_SECONDS"],
    )
    app.extensions["api_client"] = api_client

    seeded_customer_pw = app.config["SEEDED_CUSTOMER_PASSWORD"]
    for c in app.config.get("SEEDED_CUSTOMERS", ()):
        register_user_password(c["customer_id"], seeded_customer_pw)

    seeded_admin_pw = app.config.get("ADMIN_PASSWORD", "admin")
    for a in app.config.get("SEEDED_ADMINS", ()):
        register_user_password(a["user_id"], seeded_admin_pw)

    from frontend.auth.routes import auth_bp
    from frontend.customer.routes import customer_bp
    from frontend.dashboard.routes import dashboard_bp
    from frontend.dispatch.routes import dispatch_bp
    from frontend.order.routes import order_bp
    from frontend.payment.routes import payment_bp
    from frontend.tracking.routes import tracking_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(dispatch_bp)
    app.register_blueprint(tracking_bp)
    app.add_template_filter(format_datetime, "format_datetime")
    app.add_template_filter(format_number, "format_number")
    app.add_template_filter(status_label, "status_label")
    app.jinja_env.globals["csrf_token"] = get_csrf_token
    app.jinja_env.globals["is_authenticated"] = is_authenticated
    app.jinja_env.globals["get_current_user"] = _jinja_current_user
    app.jinja_env.globals["gogoduk_api_key"] = app.config.get("GOGODUK_API_KEY", "")

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        if isinstance(error, HTTPException):
            return error
        app.logger.exception("Unhandled frontend error")
        return render_template("error.html"), 500

    return app
