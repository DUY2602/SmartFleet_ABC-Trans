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
    result = api.get("/api/v1/orders")
    orders = []
    if result.success and isinstance(result.data, dict):
        orders_list = result.data.get("orders", [])
        if isinstance(orders_list, list):
            orders = orders_list[:5]

    return render_template("dashboard.html", user=user, orders=orders)
