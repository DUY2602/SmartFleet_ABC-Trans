from flask import Blueprint, current_app, redirect, render_template, request, url_for

from frontend.api_client import ApiClient
from frontend.security import get_current_user, is_authenticated

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.before_request
def require_auth():
    if is_authenticated():
        return None
    return redirect(url_for("auth.login", next=request.full_path))


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


@dashboard_bp.get("/")
def index():
    user = get_current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    api = _api()
    role = user.get("role")

    if role == "driver":
        driver_id = user.get("driver_id")
        assignments = []
        if driver_id:
            result = api.get(f"/api/v1/dispatches/driver/{driver_id}/assignments")
            if result.success and isinstance(result.data, list):
                assignments = result.data
        return render_template("dashboard.html", user=user, assignments=assignments, orders=[])

    params = {}
    if role != "admin":
        params["customer_id"] = user["user_id"]
    result = api.get("/api/v1/orders", params=params)
    orders = []
    if result.success and isinstance(result.data, dict):
        orders_list = result.data.get("orders", [])
        if isinstance(orders_list, list):
            orders = orders_list[:5]

    return render_template("dashboard.html", user=user, orders=orders, assignments=[])
