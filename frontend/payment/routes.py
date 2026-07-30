from typing import Any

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

payment_bp = Blueprint("payments", __name__, url_prefix="/payments")


@payment_bp.before_request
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


def _field_errors(result: ApiResult) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    if result.error_code != "VALIDATION_ERROR" or not isinstance(result.data, list):
        return errors
    for detail in result.data:
        if not isinstance(detail, dict):
            continue
        location = detail.get("loc")
        message = detail.get("msg")
        if isinstance(location, list) and location and isinstance(message, str):
            field = str(location[-1])
            errors.setdefault(field, []).append(message)
    return errors


@payment_bp.route("/<int:order_id>/setup", methods=["GET", "POST"])
def setup_payment(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return (
            render_template(
                "payment/setup_payment.html",
                order=None,
                method=None,
                api_error=order_result,
                api_error_message=_safe_error_message(order_result),
            ),
            503 if order_result.error_code == "DATABASE_ERROR" else 404,
        )

    if request.method == "GET":
        existing = api.get(f"/api/v1/payments/methods/order/{order_id}")
        method = (
            existing.data
            if existing.success and isinstance(existing.data, dict)
            else None
        )
        return render_template(
            "payment/setup_payment.html",
            order=order_result.data,
            method=method,
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    method_type = values.get("method_type", "").strip().upper()

    if method_type not in {"GATEWAY", "COD", "POSTPAID"}:
        return (
            render_template(
                "payment/setup_payment.html",
                order=order_result.data,
                method=None,
                api_error=ApiResult(
                    False, 422, None,
                    "Select a valid payment method.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Select a valid payment method.",
                form_values=values,
            ),
            422,
        )

    payload: dict[str, Any] = {
        "order_id": order_id,
        "method_type": method_type,
    }
    if method_type == "GATEWAY":
        payload["gateway_detail"] = {"provider": "stripe"}
    elif method_type == "POSTPAID":
        payload["postpaid_detail"] = {"terms": "net30"}

    result = api.post("/api/v1/payments/methods", json=payload)
    if not result.success:
        if result.error_code == "PAYMENT_METHOD_ALREADY_EXISTS":
            flash("Payment method already configured. You can proceed.", "info")
            return redirect(url_for("payments.process_payment", order_id=order_id))
        return (
            render_template(
                "payment/setup_payment.html",
                order=order_result.data,
                method=None,
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
            ),
            422 if result.status_code == 422 else 503,
        )

    flash("Payment method set successfully.", "success")
    return redirect(url_for("payments.process_payment", order_id=order_id))


@payment_bp.route("/<int:order_id>/process", methods=["GET", "POST"])
def process_payment(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return render_template("error.html", message="Order not found."), 404

    method_result = api.get(f"/api/v1/payments/methods/order/{order_id}")
    method = (
        method_result.data
        if method_result.success and isinstance(method_result.data, dict)
        else None
    )
    if method is None:
        flash("Please set up a payment method first.", "warning")
        return redirect(url_for("payments.setup_payment", order_id=order_id))

    existing_result = api.get(f"/api/v1/payments/{order_id}")
    existing = (
        existing_result.data
        if existing_result.success and isinstance(existing_result.data, dict)
        else None
    )

    assessment_result = api.get(f"/api/v1/orders/{order_id}/assessment")
    assessed_amount = None
    if assessment_result.success and isinstance(assessment_result.data, dict):
        price = assessment_result.data.get("estimated_price")
        if price is not None:
            assessed_amount = float(price)

    if request.method == "GET":
        return render_template(
            "payment/process_payment.html",
            order=order_result.data,
            method=method,
            payment=existing,
            assessed_amount=assessed_amount,
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    if existing:
        flash("Payment already exists for this order.", "info")
        return redirect(url_for("payments.view_receipt", order_id=order_id))

    values = request.form.to_dict()
    try:
        amount = float(values.get("amount", "0"))
        if amount <= 0:
            raise ValueError
    except ValueError:
        return (
            render_template(
                "payment/process_payment.html",
                order=order_result.data,
                method=method,
                payment=None,
                assessed_amount=assessed_amount,
                api_error=ApiResult(
                    False, 422, None,
                    "Enter a valid payment amount.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Enter a valid payment amount.",
                form_values=values,
            ),
            422,
        )

    payload = {
        "order_id": order_id,
        "method_id": method["method_id"],
        "amount": amount,
        "status": "PENDING",
    }
    result = api.post("/api/v1/payments", json=payload)
    if not result.success:
        return (
            render_template(
                "payment/process_payment.html",
                order=order_result.data,
                method=method,
                payment=None,
                assessed_amount=assessed_amount,
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
            ),
            422 if result.status_code == 422 else 503,
        )

    flash("Payment recorded successfully.", "success")
    return redirect(url_for("payments.view_receipt", order_id=order_id))


@payment_bp.route("/<int:order_id>/receipt", methods=["GET", "POST"])
def view_receipt(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    order = (
        order_result.data
        if order_result.success and isinstance(order_result.data, dict)
        else None
    )

    payment_result = api.get(f"/api/v1/orders/{order_id}/payment")
    payment_data = payment_result.data if isinstance(payment_result.data, dict) and payment_result.success else None
    payment = payment_data.get("payment") if payment_data else None
    if payment is None:
        flash("No payment found for this order.", "warning")
        return redirect(url_for("payments.setup_payment", order_id=order_id))

    payment_id = payment["payment_id"]
    receipt_result = api.get(f"/api/v1/payments/{payment_id}/receipt")
    receipt = (
        receipt_result.data
        if receipt_result.success and isinstance(receipt_result.data, dict)
        else None
    )

    method_result = api.get(f"/api/v1/payments/methods/order/{order_id}")
    method = (
        method_result.data
        if method_result.success and isinstance(method_result.data, dict)
        else None
    )

    if request.method == "GET":
        return render_template(
            "payment/receipt.html",
            order=order,
            payment=payment,
            method=method,
            receipt=receipt,
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    if receipt:
        flash("Receipt already exists.", "info")
        return redirect(url_for("payments.view_receipt", order_id=order_id))

    values = request.form.to_dict()
    receipt_ref = values.get("receipt_reference", "").strip()
    if not receipt_ref:
        return (
            render_template(
                "payment/receipt.html",
                order=order,
                payment=payment,
                method=method,
                receipt=None,
                api_error=ApiResult(
                    False, 422, None,
                    "Enter a receipt reference.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Enter a receipt reference.",
            ),
            422,
        )

    result = api.post(
        f"/api/v1/payments/{payment_id}/receipt",
        json={"payment_id": payment_id, "receipt_reference": receipt_ref},
    )
    if not result.success:
        return (
            render_template(
                "payment/receipt.html",
                order=order,
                payment=payment,
                method=method,
                receipt=None,
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            503,
        )

    flash("Receipt issued successfully.", "success")
    return redirect(url_for("payments.view_receipt", order_id=order_id))


@payment_bp.route("/<int:order_id>/confirm-cod", methods=["POST"])
def confirm_cod(order_id: int):
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    api = _api()
    payment_info = api.get(f"/api/v1/orders/{order_id}/payment")
    if not payment_info.success or not isinstance(payment_info.data, dict):
        flash("No payment found for this order.", "warning")
        return redirect(url_for("orders.view_order", order_id=order_id))
    payment_data = payment_info.data.get("payment")
    if not payment_data or not isinstance(payment_data, dict):
        flash("No payment recorded yet.", "warning")
        return redirect(url_for("orders.view_order", order_id=order_id))
    payment_id = payment_data.get("payment_id")
    if not payment_id:
        flash("No payment recorded yet.", "warning")
        return redirect(url_for("orders.view_order", order_id=order_id))
    result = api.patch(
        f"/api/v1/payments/{payment_id}/status",
        json={"status": "PAID"},
    )
    if not result.success:
        flash("Failed to confirm COD payment.", "error")
        return redirect(url_for("orders.view_order", order_id=order_id))
    flash("COD payment confirmed. Order is now confirmed for dispatch.", "success")
    return redirect(url_for("orders.view_order", order_id=order_id))
