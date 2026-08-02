from flask import Blueprint, redirect, render_template, request, url_for

from frontend.api_client import ApiClient
from frontend.security import get_current_user, is_authenticated

customer_bp = Blueprint("customer", __name__, url_prefix="/account")


@customer_bp.before_request
def require_auth():
    if not is_authenticated():
        return redirect(url_for("auth.login", next=request.full_path))
    user = get_current_user() or {}
    if user.get("role") != "customer":
        return render_template("error.html", message="This action is not permitted."), 403
    return None


def _api() -> ApiClient:
    from flask import current_app

    return current_app.extensions["api_client"]


@customer_bp.get("/")
def index():
    user = get_current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    customer_id = user["user_id"]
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
    elif api_error is None:
        api_error = orders_result

    email = customer.get("email", "") if customer else ""

    return render_template(
        "customer/account.html",
        user=user,
        email=email,
        customer=customer,
        orders=orders,
        api_error=api_error,
    )
