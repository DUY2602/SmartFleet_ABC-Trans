from typing import Any

from flask import Flask, render_template
from werkzeug.exceptions import HTTPException

from frontend.api_client import ApiClient
from frontend.config import DEVELOPMENT_SECRET_KEY, Config
from frontend.filters import format_datetime, format_number, status_label
from frontend.routes import main_bp
from frontend.security import get_csrf_token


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

    from frontend.order.routes import order_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(order_bp)
    app.add_template_filter(format_datetime, "format_datetime")
    app.add_template_filter(format_number, "format_number")
    app.add_template_filter(status_label, "status_label")
    app.jinja_env.globals["csrf_token"] = get_csrf_token

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        if isinstance(error, HTTPException):
            return error
        app.logger.exception("Unhandled frontend error")
        return render_template("error.html"), 500

    return app
