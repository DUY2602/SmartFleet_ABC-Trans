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
    order_result = _api().get(f"/api/v1/orders/{order_id}")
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
    msg = (
        "Tracking API endpoints are being integrated. "
        "Shipment data will appear here once tracking routes are connected."
    )
    return render_template(
        "tracking/tracking.html",
        order=order,
        shipment=None,
        error_message=msg,
    )


@tracking_bp.route("/<int:order_id>/pod", methods=["GET", "POST"])
def proof_of_delivery(order_id: int):
    order_result = _api().get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return render_template("error.html", message="Order not found."), 404

    if request.method == "GET":
        return render_template(
            "tracking/pod.html",
            order=order_result.data,
            pod=None,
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
                order=order_result.data,
                pod=None,
                api_error=err,
                api_error_message="Both signature and photo URL are required.",
            ),
            422,
        )

    flash("Proof of delivery recorded (offline — API integration pending).", "info")
    return redirect(url_for("tracking.view_tracking", order_id=order_id))
