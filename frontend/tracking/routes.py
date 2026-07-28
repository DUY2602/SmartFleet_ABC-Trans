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


@tracking_bp.route("/<int:order_id>")
def view_tracking(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return (
            render_template(
                "tracking/tracking.html",
                order=None,
                shipment=None,
                error_message="Order not found.",
            ),
            404,
        )

    order = order_result.data
    tracking_result = api.get(f"/api/v1/trackings/shipments/{order_id}")
    shipment_data = None
    error_message = None
    if tracking_result.success and isinstance(tracking_result.data, dict):
        tracking = tracking_result.data.get("tracking")
        if tracking and tracking.get("points"):
            shipment_data = {
                "stream_status": tracking.get("stream_status"),
                "points": tracking.get("points", []),
            }
    elif tracking_result.error_code != "TRACKING_NOT_FOUND":
        error_message = _safe_error_message(tracking_result)

    return render_template(
        "tracking/tracking.html",
        order=order,
        shipment=shipment_data,
        error_message=error_message,
    )


@tracking_bp.route("/<int:order_id>/pod", methods=["GET", "POST"])
def proof_of_delivery(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return render_template("error.html", message="Order not found."), 404

    order = order_result.data

    existing_pod_result = api.get(f"/api/v1/trackings/shipments/{order_id}/pod")
    existing_pod = None
    if existing_pod_result.success and isinstance(existing_pod_result.data, dict):
        existing_pod = existing_pod_result.data.get("pod")

    if request.method == "GET":
        return render_template(
            "tracking/pod.html",
            order=order,
            pod=existing_pod,
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    signature = values.get("recipient_signature", "").strip()
    photo_url = values.get("photo_evidence_url", "").strip()

    if not signature or not photo_url:
        err = ApiResult(
            False, 422, None,
            "Both signature and photo URL are required.",
            "VALIDATION_ERROR",
        )
        return (
            render_template(
                "tracking/pod.html",
                order=order,
                pod=existing_pod,
                api_error=err,
                api_error_message="Both signature and photo URL are required.",
            ),
            422,
        )

    result = api.post(
        f"/api/v1/trackings/shipments/{order_id}/pod",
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
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            503,
        )

    flash("Proof of delivery recorded successfully.", "success")
    return redirect(url_for("tracking.view_tracking", order_id=order_id))
