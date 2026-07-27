import logging
import secrets
from urllib.parse import urlencode

import requests as http_requests

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from frontend.api_client import ApiClient
from frontend.security import (
    csrf_is_valid,
    is_authenticated,
    login_user,
    logout_user,
    register_user_password,
    verify_user_password,
)

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _send_confirm_email(email: str, password: str, redirect_to: str) -> None:
    url = current_app.config.get("SUPABASE_URL", "")
    key = current_app.config.get("SUPABASE_KEY", "")
    if not url or not key:
        logger.warning("Supabase Auth not configured; skipping confirmation email")
        return
    try:
        http_requests.post(
            f"{url}/auth/v1/signup",
            params={"redirect_to": redirect_to},
            json={"email": email, "password": password, "redirect_to": redirect_to},
            headers={"apikey": key, "Content-Type": "application/json"},
            timeout=10,
        )
    except Exception:
        logger.exception("Supabase confirmation email failed for %s", email)


def _find_account(email: str) -> tuple[dict, str] | None:
    email_lower = email.strip().lower()
    for a in current_app.config.get("SEEDED_ADMINS", ()):
        if a.get("email", "").lower() == email_lower:
            return a, "admin"
    for c in current_app.config.get("SEEDED_CUSTOMERS", ()):
        if c.get("email", "").lower() == email_lower:
            return c, "customer"
    for c in session.get("created_customers", []):
        if c.get("email", "").lower() == email_lower:
            return c, "customer"
    return None


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))

    error = None
    if request.method == "POST":
        if not csrf_is_valid():
            return render_template("error.html", message="The form expired. Please try again."), 400

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            error = "Email and password are required."
            return render_template("auth/login.html", error=error)

        account = _find_account(email)
        if account is None:
            error = "Account not found. Please register first."
            return render_template("auth/login.html", error=error)

        account_data, role = account
        user_id = account_data.get("user_id") or account_data.get("customer_id")
        name = account_data.get("name", "")

        if user_id is None or not verify_user_password(user_id, password):
            error = "Incorrect password."
            return render_template("auth/login.html", error=error)

        login_user(user_id, name, role)
        flash(f"Welcome back, {name}.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))

    if request.method == "GET":
        return render_template("auth/register.html", form_values={}, field_errors={})

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    field_errors: dict[str, list[str]] = {}

    name = values.get("name", "").strip()
    if not name:
        field_errors["name"] = ["Full name is required."]

    email = values.get("email", "").strip()
    if not email or "@" not in email:
        field_errors["email"] = ["A valid email is required."]

    if field_errors:
        return (
            render_template("auth/register.html", form_values=values, field_errors=field_errors),
            422,
        )

    temp_password = secrets.token_urlsafe(32)
    set_pw_url = url_for("auth.set_password", email=email, _external=True)

    result = _api().post(
        "/api/v1/customers",
        json={"name": name, "account_class": "INDIVIDUAL", "credit_limit": 0},
    )
    if not result.success:
        if result.error_code == "VALIDATION_ERROR" and isinstance(result.data, list):
            for detail in result.data:
                if isinstance(detail, dict):
                    loc = detail.get("loc")
                    msg = detail.get("msg")
                    if isinstance(loc, list) and loc and isinstance(msg, str):
                        field_errors.setdefault(str(loc[-1]), []).append(msg)
        if not field_errors:
            field_errors["name"] = [result.message]
        return (
            render_template("auth/register.html", form_values=values, field_errors=field_errors),
            422,
        )

    if not isinstance(result.data, dict) or not isinstance(result.data.get("customer_id"), int):
        return render_template("error.html"), 503

    customer_id = result.data["customer_id"]
    register_user_password(customer_id, temp_password)

    _send_confirm_email(email, temp_password, redirect_to=set_pw_url)

    created = [
        c for c in session.get("created_customers", [])
        if c.get("customer_id") != customer_id
    ]
    minimal = {
        "customer_id": customer_id,
        "name": name,
        "account_class": "INDIVIDUAL",
        "email": email,
    }
    session["created_customers"] = (created + [minimal])[-10:]

    flash("Account created. Check your email to confirm, then set your password.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/set-password", methods=["GET", "POST"])
def set_password():
    if is_authenticated():
        return redirect(url_for("dashboard.index"))

    email = (request.form.get("email") or request.args.get("email", "")).strip().lower()

    if request.method == "GET":
        if not email:
            return redirect(url_for("auth.login"))
        return render_template("auth/set_password.html", email=email, error=None)

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    password = request.form.get("password", "")
    if len(password) < 4:
        return render_template("auth/set_password.html", email=email,
                               error="Password must be at least 4 characters.")

    account = _find_account(email)
    if account is None:
        return render_template("auth/set_password.html", email=email,
                               error="Account not found. Please register first.")

    account_data, role = account
    user_id = account_data.get("user_id") or account_data.get("customer_id")
    name = account_data.get("name", "")

    register_user_password(user_id, password)

    login_user(user_id, name, role)
    flash(f"Welcome, {name}. Your account is active.", "success")
    return redirect(url_for("dashboard.index"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
