from typing import Any
from urllib.parse import urlparse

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
from frontend.lifecycle import (
    build_lifecycle_timeline,
    build_tracking_events,
    build_tracking_visual,
)
from frontend.security import csrf_is_valid, get_current_user, is_authenticated

tracking_bp = Blueprint("tracking", __name__, url_prefix="/tracking")


@tracking_bp.before_request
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


def _load_lifecycle(
    order_id: int, *, include_payment: bool = True
) -> tuple[dict[str, Any], ApiResult | None]:
    result = _api().get(f"/api/v1/order-lifecycles/{order_id}")
    if result.success and isinstance(result.data, dict):
        return result.data, None
    if result.error_code != "NOT_FOUND":
        return {}, result

    order_result = _api().get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return {}, order_result
    dispatch_data: dict[str, Any] = {}
    user = get_current_user() or {}
    if user.get("role") == "driver":
        dispatch_result = _api().get(f"/api/v1/orders/{order_id}/dispatch")
        if dispatch_result.success and isinstance(dispatch_result.data, dict):
            dispatch_data = dispatch_result.data
    tracking_result = _api().get(f"/api/v1/orders/{order_id}/tracking")
    if not tracking_result.success or not isinstance(tracking_result.data, dict):
        return {}, tracking_result
    payment_data: dict[str, Any] = {}
    if include_payment:
        payment_result = _api().get(f"/api/v1/orders/{order_id}/payment")
        if payment_result.success and isinstance(payment_result.data, dict):
            payment_data = payment_result.data
    shipment = tracking_result.data.get("shipment")
    if not dispatch_data and shipment:
        dispatch_data = {"shipment": shipment}
    return {
        "order": order_result.data,
        "assessment": None,
        "payment": payment_data,
        "dispatch": dispatch_data,
        "tracking": tracking_result.data,
    }, None


def _can_access_lifecycle(lifecycle: dict[str, Any]) -> tuple[bool, bool]:
    user = get_current_user() or {}
    order = lifecycle.get("order") or {}
    role = user.get("role")
    if role == "admin":
        return True, True
    if role == "customer":
        return user.get("user_id") == order.get("customer_id"), False
    if role == "driver":
        dispatch_data = lifecycle.get("dispatch") or {}
        driver = dispatch_data.get("driver") or {}
        assigned = driver.get("driver_id") == user.get("driver_id")
        return assigned, assigned
    return False, False


@tracking_bp.route("/<int:order_id>", methods=["GET", "POST"])
def view_tracking(order_id: int):
    lifecycle, lifecycle_error = _load_lifecycle(order_id)
    order = lifecycle.get("order") if lifecycle else None
    if not isinstance(order, dict):
        return (
            render_template(
                "error.html",
                message=(
                    _safe_error_message(lifecycle_error) if lifecycle_error else "Order not found."
                ),
            ),
            404 if lifecycle_error and lifecycle_error.status_code == 404 else 503,
        )

    can_access, can_manage = _can_access_lifecycle(lifecycle)
    if not can_access:
        return render_template("error.html", message="You cannot access this shipment."), 403

    tracking_data = lifecycle.get("tracking") or {}
    context_error = None
    shipment = tracking_data.get("shipment")
    tracking = tracking_data.get("tracking")
    pod = tracking_data.get("pod")
    payment_info = lifecycle.get("payment") or {}

    if request.method == "POST":
        if not can_manage:
            return render_template("error.html", message="This action is not permitted."), 403
        if not csrf_is_valid():
            return render_template("error.html", message="The form expired. Please try again."), 400
        if not isinstance(shipment, dict) or not shipment.get("shipment_id"):
            flash("No shipment exists for this order yet.", "warning")
            return redirect(url_for("tracking.view_tracking", order_id=order_id))

        action = request.form.get("action", "").strip()
        shipment_id = shipment["shipment_id"]
        result: ApiResult

        if action == "create_tracking":
            result = _api().post(f"/api/v1/trackings/shipments/{shipment_id}", json={})
        elif action == "add_point":
            if not isinstance(tracking, dict) or not tracking.get("tracking_id"):
                flash("Create the tracking stream before adding a point.", "warning")
                return redirect(url_for("tracking.view_tracking", order_id=order_id))
            try:
                latitude = float(request.form.get("latitude", ""))
                longitude = float(request.form.get("longitude", ""))
                if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                    raise ValueError
            except (TypeError, ValueError):
                values = request.form.to_dict()
                return (
                    render_template(
                        "tracking/tracking.html",
                        order=order,
                        shipment=shipment,
                        tracking=tracking,
                        pod=pod,
                        payment_info=payment_info,
                        can_manage=can_manage,
                        timeline=build_lifecycle_timeline(lifecycle),
                        route_visual=build_tracking_visual((tracking or {}).get("points")),
                        tracking_events=build_tracking_events(shipment, bool(pod)),
                        error_message=None,
                        form_values=values,
                        field_errors={
                            "coordinates": [
                                "Latitude must be between −90 and 90; longitude must be "
                                "between −180 and 180. The point was not added."
                            ]
                        },
                    ),
                    422,
                )
            result = _api().post(
                f"/api/v1/trackings/{tracking['tracking_id']}/points",
                json={"latitude": latitude, "longitude": longitude},
            )
        elif action == "update_milestone":
            milestone = request.form.get("milestone", "").strip().upper()
            if milestone not in {"IN_TRANSIT", "DELIVERED", "DELIVERY_FAILED"}:
                flash("Select a valid shipment milestone.", "error")
                return redirect(url_for("tracking.view_tracking", order_id=order_id))
            result = _api().patch(
                f"/api/v1/trackings/shipments/{shipment_id}/milestone",
                json={"milestone": milestone},
            )
        else:
            flash("Unknown tracking action.", "error")
            return redirect(url_for("tracking.view_tracking", order_id=order_id))

        if result.success:
            flash(result.message, "success")
        else:
            flash(_safe_error_message(result), "error")
        return redirect(url_for("tracking.view_tracking", order_id=order_id))

    return render_template(
        "tracking/tracking.html",
        order=order,
        shipment=shipment,
        tracking=tracking,
        pod=pod,
        payment_info=payment_info,
        can_manage=can_manage,
        timeline=build_lifecycle_timeline(lifecycle),
        route_visual=build_tracking_visual((tracking or {}).get("points")),
        tracking_events=build_tracking_events(shipment, bool(pod)),
        error_message=_safe_error_message(context_error) if context_error else None,
        form_values={},
        field_errors={},
    ), (503 if context_error else 200)


@tracking_bp.route("/<int:order_id>/pod", methods=["GET", "POST"])
def proof_of_delivery(order_id: int):
    lifecycle, lifecycle_error = _load_lifecycle(order_id, include_payment=False)
    order = lifecycle.get("order") if lifecycle else None
    if not isinstance(order, dict):
        return (
            render_template(
                "error.html",
                message=(
                    _safe_error_message(lifecycle_error) if lifecycle_error else "Order not found."
                ),
            ),
            404 if lifecycle_error and lifecycle_error.status_code == 404 else 503,
        )

    can_access, can_manage = _can_access_lifecycle(lifecycle)
    if not can_access:
        return render_template("error.html", message="You cannot access this shipment."), 403

    tracking_data = lifecycle.get("tracking") or {}
    shipment = tracking_data.get("shipment")
    existing_pod = tracking_data.get("pod")

    if request.method == "GET":
        return render_template(
            "tracking/pod.html",
            order=order,
            pod=existing_pod,
            shipment=shipment,
            can_manage=can_manage,
            api_error=None,
        )

    if not can_manage:
        return render_template("error.html", message="This action is not permitted."), 403
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    if not isinstance(shipment, dict) or not shipment.get("shipment_id"):
        return render_template("error.html", message="Shipment not found."), 404
    if shipment.get("current_milestone") != "DELIVERED":
        err = ApiResult(
            False,
            409,
            None,
            "Proof of delivery can only be recorded after the shipment is marked delivered.",
            "SHIPMENT_NOT_DELIVERED",
        )
        return (
            render_template(
                "tracking/pod.html",
                order=order,
                pod=existing_pod,
                shipment=shipment,
                can_manage=can_manage,
                api_error=err,
                api_error_message=err.message,
                form_values=request.form.to_dict(),
            ),
            409,
        )

    values = request.form.to_dict()
    signature = values.get("recipient_signature", "").strip()
    photo_url = values.get("photo_evidence_url", "").strip()
    parsed_photo_url = urlparse(photo_url)

    field_errors: dict[str, list[str]] = {}
    if not signature:
        field_errors["recipient_signature"] = ["Enter the name of the recipient."]
    if (
        not photo_url
        or parsed_photo_url.scheme not in {"http", "https"}
        or not parsed_photo_url.netloc
    ):
        field_errors["photo_evidence_url"] = [
            "Enter a complete photo link beginning with http:// or https://."
        ]

    if field_errors:
        err = ApiResult(
            False,
            422,
            None,
            "Enter a recipient name and a valid HTTP or HTTPS photo URL.",
            "VALIDATION_ERROR",
        )
        return (
            render_template(
                "tracking/pod.html",
                order=order,
                pod=existing_pod,
                shipment=shipment,
                can_manage=can_manage,
                api_error=err,
                api_error_message="Enter a recipient name and a valid HTTP or HTTPS photo URL.",
                form_values=values,
                field_errors=field_errors,
            ),
            422,
        )

    result = _api().post(
        f"/api/v1/trackings/shipments/{shipment['shipment_id']}/pod",
        json={
            "recipient_signature": signature,
            "photo_evidence_url": photo_url,
        },
    )
    if not result.success:
        return (
            render_template(
                "tracking/pod.html",
                order=order,
                pod=existing_pod,
                shipment=shipment,
                can_manage=can_manage,
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
            ),
            422 if result.status_code in {409, 422} else 503,
        )

    flash(
        "Proof of delivery recorded. Fully paid orders are completed automatically.",
        "success",
    )
    return redirect(url_for("tracking.view_tracking", order_id=order_id))
