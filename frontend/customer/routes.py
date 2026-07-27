from typing import Any

from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

from frontend.api_client import ApiClient
from frontend.security import get_current_user, is_authenticated

customer_bp = Blueprint("customer", __name__, url_prefix="/account")


@customer_bp.before_request
def require_auth():
    if is_authenticated():
        return None
    return redirect(url_for("auth.login", next=request.full_path))


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _find_customer_email(customer_id: int) -> str:
    for c in current_app.config.get("SEEDED_CUSTOMERS", ()):
        if c.get("customer_id") == customer_id:
            return c.get("email", "")
    for c in session.get("created_customers", []):
        if isinstance(c, dict) and c.get("customer_id") == customer_id:
            return c.get("email", "")
    return ""


@customer_bp.get("/")
def index():
    user = get_current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    customer_id = user["user_id"]
    email = _find_customer_email(customer_id)

    api = _api()
    customer = None
    api_error = None

    result = api.get(f"/api/v1/customers/{customer_id}")
    if result.success and isinstance(result.data, dict):
        customer = result.data
    else:
        api_error = result

    orders_result = api.get("/api/v1/orders", params={"customer_id": customer_id})
    orders = []
    if orders_result.success and isinstance(orders_result.data, dict):
        orders_list = orders_result.data.get("orders", [])
        if isinstance(orders_list, list):
            orders = orders_list[:10]

    return render_template(
        "customer/account.html",
        user=user,
        email=email,
        customer=customer,
        orders=orders,
        api_error=api_error,
    )
