from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from frontend.api_client import ApiClient, ApiResult
from frontend.security import csrf_is_valid, is_authenticated

dispatch_bp = Blueprint("dispatch", __name__, url_prefix="/dispatch")


@dispatch_bp.before_request
def require_auth():
    if is_authenticated():
        return None
    return redirect(url_for("auth.login", next=request.full_path))


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _safe_error_message(result: ApiResult) -> str:
    if result.error_code in {"DATABASE_ERROR", "INTERNAL_SERVER_ERROR"}:
        return "The service could not complete this request. Please try again later."
    return result.message


@dispatch_bp.route("/<int:order_id>/assign", methods=["GET", "POST"])
def assign(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return (
            render_template(
                "dispatch/assign.html",
                order=None,
                vehicles=[],
                drivers=[],
                api_error=order_result,
                api_error_message=_safe_error_message(order_result),
            ),
            404,
        )

    order = order_result.data
    branch_id = order.get("origin_branch_id")

    vehicles_result = api.get(
        "/api/v1/dispatches/vehicles/available",
        params={"branch_id": branch_id},
    )
    vehicles = []
    if vehicles_result.success and isinstance(vehicles_result.data, dict):
        vehicles = vehicles_result.data.get("vehicles", [])

    drivers_result = api.get(
        "/api/v1/dispatches/drivers/available",
        params={"branch_id": branch_id},
    )
    drivers = []
    if drivers_result.success and isinstance(drivers_result.data, dict):
        drivers = drivers_result.data.get("drivers", [])

    if request.method == "GET":
        return render_template(
            "dispatch/assign.html",
            order=order,
            vehicles=vehicles,
            drivers=drivers,
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    try:
        vehicle_id = int(values.get("vehicle_id", ""))
    except ValueError:
        vehicle_id = 0
    try:
        driver_id = int(values.get("driver_id", ""))
    except ValueError:
        driver_id = 0

    if not vehicle_id or not driver_id:
        return (
            render_template(
                "dispatch/assign.html",
                order=order,
                vehicles=vehicles,
                drivers=drivers,
                api_error=ApiResult(
                    False, 422, None,
                    "Select both a vehicle and a driver.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Select both a vehicle and a driver.",
            ),
            422,
        )

    payload = {"order_id": order_id, "vehicle_id": vehicle_id, "driver_id": driver_id}
    result = api.post("/api/v1/dispatches", json=payload)
    if not result.success:
        return (
            render_template(
                "dispatch/assign.html",
                order=order,
                vehicles=vehicles,
                drivers=drivers,
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            422 if result.status_code == 422 else 503,
        )

    flash("Dispatch assignment created successfully.", "success")
    return redirect(url_for("dispatch.confirmation", order_id=order_id))


@dispatch_bp.route("/<int:order_id>/confirmation")
def confirmation(order_id: int):
    order_result = _api().get(f"/api/v1/orders/{order_id}")
    order = (
        order_result.data
        if order_result.success and isinstance(order_result.data, dict)
        else None
    )
    return render_template(
        "dispatch/confirmation.html",
        order=order,
        api_error=None,
    )
