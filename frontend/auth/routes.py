import logging

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from frontend.api_client import ApiClient
from frontend.security import csrf_is_valid, is_authenticated, login_user, logout_user

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)
ALLOWED_ROLES = {"admin", "customer", "driver"}


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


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
            return render_template("auth/login.html", error=error, email=email)

        result = _api().post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )
        if not result.success:
            if result.error_code == "ACCOUNT_NOT_FOUND":
                error = "Account not found. Please register first."
            elif result.error_code == "INVALID_CREDENTIALS":
                error = "Incorrect password."
            else:
                error = "The service could not complete this request. Please try again later."
            return render_template("auth/login.html", error=error, email=email)

        if not isinstance(result.data, dict):
            error = "The service returned an invalid response. Please try again later."
            return render_template("auth/login.html", error=error, email=email)

        user_id = result.data.get("user_id")
        name = result.data.get("name")
        role = result.data.get("role")
        driver_id = result.data.get("driver_id")
        valid_driver = role != "driver" or isinstance(driver_id, int)
        if (
            not isinstance(user_id, int)
            or user_id <= 0
            or not isinstance(name, str)
            or not name.strip()
            or role not in ALLOWED_ROLES
            or not valid_driver
        ):
            error = "The service returned an invalid response. Please try again later."
            return render_template("auth/login.html", error=error, email=email), 503

        login_user(user_id, name, role, driver_id=driver_id)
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

    password = values.get("password", "").strip()
    if len(password) < 4:
        field_errors["password"] = ["Password must be at least 4 characters."]

    if field_errors:
        return (
            render_template("auth/register.html", form_values=values, field_errors=field_errors),
            422,
        )

    result = _api().post(
        "/api/v1/customers",
        json={
            "name": name,
            "email": email,
            "password": password,
            "account_class": "INDIVIDUAL",
            "credit_limit": 0,
        },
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
            field_errors["name"] = [
                "The service could not create the account. Please try again later."
                if result.error_code in {"DATABASE_ERROR", "INTERNAL_SERVER_ERROR"}
                else result.message
            ]
        return (
            render_template("auth/register.html", form_values=values, field_errors=field_errors),
            422,
        )

    flash("Account created. You can now log in.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
