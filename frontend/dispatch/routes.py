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
from frontend.lifecycle import build_lifecycle_timeline
from frontend.security import csrf_is_valid, is_admin, is_authenticated

dispatch_bp = Blueprint("dispatch", __name__, url_prefix="/dispatch")


@dispatch_bp.before_request
def require_auth():
    if not is_authenticated():
        return redirect(url_for("auth.login", next=request.full_path))
    if not is_admin():
        return render_template("error.html", message="This action is not permitted."), 403
    return None


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _safe_error_message(result: ApiResult) -> str:
    if result.error_code in {"DATABASE_ERROR", "INTERNAL_SERVER_ERROR"}:
        return "The service could not complete this request. Please try again later."
    return result.message


def _failure_status(result: ApiResult) -> int:
    if result.status_code is not None and 400 <= result.status_code < 500:
        return result.status_code
    return 503


def _resource_view(vehicles: list[dict], drivers: list[dict]) -> dict[str, list[dict]]:
    def remaining_capacity(vehicle: dict) -> tuple[float, str]:
        try:
            spare = float(vehicle.get("remaining_capacity_volume", float("inf")))
        except (TypeError, ValueError):
            spare = float("inf")
        return spare, str(vehicle.get("plate_number", ""))

    eligible_vehicles = sorted(
        [vehicle for vehicle in vehicles if vehicle.get("eligible") is True],
        key=remaining_capacity,
    )
    eligible_drivers = sorted(
        [driver for driver in drivers if driver.get("eligible") is True],
        key=lambda driver: str(driver.get("full_name", "")),
    )
    return {
        "eligible_vehicles": eligible_vehicles,
        "ineligible_vehicles": [
            vehicle for vehicle in vehicles if vehicle.get("eligible") is not True
        ],
        "eligible_drivers": eligible_drivers,
        "ineligible_drivers": [driver for driver in drivers if driver.get("eligible") is not True],
    }


@dispatch_bp.route("/<int:order_id>/assign", methods=["GET", "POST"])
def assign(order_id: int):
    api = _api()
    intelligence_result = api.get(
        "/api/v1/dispatches/resource-intelligence",
        params={"order_id": order_id},
    )
    if not intelligence_result.success or not isinstance(intelligence_result.data, dict):
        return (
            render_template(
                "dispatch/assign.html",
                order=None,
                vehicles=[],
                drivers=[],
                intelligence=None,
                api_error=intelligence_result,
                api_error_message=_safe_error_message(intelligence_result),
            ),
            _failure_status(intelligence_result),
        )

    intelligence = intelligence_result.data
    order = intelligence.get("order") or {}
    vehicles = intelligence.get("vehicles") or []
    drivers = intelligence.get("drivers") or []
    if not isinstance(vehicles, list) or not isinstance(drivers, list) or not order:
        invalid = ApiResult(
            False,
            502,
            None,
            "Resource data could not be loaded. Please try again later.",
            "INVALID_BACKEND_RESPONSE",
        )
        return render_template(
            "dispatch/assign.html",
            order=order or None,
            vehicles=[],
            drivers=[],
            intelligence=None,
            api_error=invalid,
            api_error_message=invalid.message,
        ), 503

    resource_view = _resource_view(vehicles, drivers)
    dispatch_ready = intelligence.get("dispatch_ready")
    if not isinstance(dispatch_ready, bool):
        dispatch_ready = order.get("status") == "CONFIRMED_FOR_DISPATCH"
    dispatch_blockers = intelligence.get("dispatch_blockers")
    if not isinstance(dispatch_blockers, list):
        dispatch_blockers = []

    if request.method == "GET":
        return (
            render_template(
                "dispatch/assign.html",
                order=order,
                vehicles=vehicles,
                drivers=drivers,
                intelligence=intelligence,
                api_error=None,
                api_error_message=None,
                form_values={},
                dispatch_ready=dispatch_ready,
                dispatch_blockers=dispatch_blockers,
                **resource_view,
            ),
            200,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    if not dispatch_ready:
        return (
            render_template(
                "dispatch/assign.html",
                order=order,
                vehicles=vehicles,
                drivers=drivers,
                intelligence=intelligence,
                api_error=None,
                api_error_message=None,
                form_values=request.form.to_dict(),
                dispatch_ready=False,
                dispatch_blockers=dispatch_blockers,
                **resource_view,
            ),
            409,
        )

    values = request.form.to_dict()
    try:
        vehicle_id = int(values.get("vehicle_id", ""))
    except ValueError:
        vehicle_id = 0
    try:
        driver_id = int(values.get("driver_id", ""))
    except ValueError:
        driver_id = 0

    available_vehicle_ids = {
        vehicle.get("vehicle_id")
        for vehicle in vehicles
        if isinstance(vehicle, dict) and vehicle.get("eligible") is True
    }
    available_driver_ids = {
        driver.get("driver_id")
        for driver in drivers
        if isinstance(driver, dict) and driver.get("eligible") is True
    }
    if (
        not vehicle_id
        or not driver_id
        or vehicle_id not in available_vehicle_ids
        or driver_id not in available_driver_ids
    ):
        return (
            render_template(
                "dispatch/assign.html",
                order=order,
                vehicles=vehicles,
                drivers=drivers,
                intelligence=intelligence,
                api_error=ApiResult(
                    False,
                    422,
                    None,
                    "Select both a vehicle and a driver.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Select both a vehicle and a driver.",
                form_values=values,
                dispatch_ready=dispatch_ready,
                dispatch_blockers=dispatch_blockers,
                **resource_view,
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
                intelligence=intelligence,
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
                dispatch_ready=dispatch_ready,
                dispatch_blockers=dispatch_blockers,
                **resource_view,
            ),
            _failure_status(result),
        )

    flash("Dispatch assignment created successfully.", "success")
    return redirect(url_for("dispatch.confirmation", order_id=order_id))


@dispatch_bp.route("/<int:order_id>/confirmation")
def confirmation(order_id: int):
    api = _api()
    lifecycle_result = api.get(f"/api/v1/order-lifecycles/{order_id}")
    lifecycle = (
        lifecycle_result.data
        if lifecycle_result.success and isinstance(lifecycle_result.data, dict)
        else None
    )
    order = lifecycle.get("order") if lifecycle else None
    dispatch = lifecycle.get("dispatch") if lifecycle else None
    api_error = None
    if order is None:
        api_error = lifecycle_result
    elif not dispatch or not dispatch.get("assignment") or not dispatch.get("shipment"):
        api_error = ApiResult(
            False,
            404,
            None,
            "No dispatch assignment was found for this order.",
            "DISPATCH_NOT_FOUND",
        )
    return (
        render_template(
            "dispatch/confirmation.html",
            order=order,
            dispatch=dispatch,
            timeline=build_lifecycle_timeline(lifecycle) if lifecycle else [],
            api_error=api_error,
            api_error_message=_safe_error_message(api_error) if api_error else None,
        ),
        _failure_status(api_error) if api_error else 200,
    )
