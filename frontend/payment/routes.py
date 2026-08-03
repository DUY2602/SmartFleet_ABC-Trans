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
from frontend.lifecycle import build_lifecycle_timeline, build_payment_attempts
from frontend.security import csrf_is_valid, get_current_user, is_authenticated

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


def _failure_status(result: ApiResult) -> int:
    if result.status_code is not None and 400 <= result.status_code < 500:
        return result.status_code
    return 503


def _load_payment_lifecycle(order_id: int) -> ApiResult:
    aggregate = _api().get(f"/api/v1/order-lifecycles/{order_id}")
    if aggregate.success or aggregate.error_code != "NOT_FOUND":
        return aggregate

    order_result = _api().get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return order_result
    method_result = _api().get(f"/api/v1/payments/methods/order/{order_id}")
    method = (
        method_result.data
        if method_result.success and isinstance(method_result.data, dict)
        else None
    )
    if method is None:
        return ApiResult(
            True,
            200,
            {
                "order": order_result.data,
                "assessment": None,
                "payment": {"method": None, "payment": None, "receipt": None},
                "dispatch": {},
                "tracking": {},
            },
            "Compatibility lifecycle loaded",
            None,
        )
    payment_result = _api().get(f"/api/v1/orders/{order_id}/payment")
    if not payment_result.success or not isinstance(payment_result.data, dict):
        return payment_result
    assessment_result = _api().get(f"/api/v1/orders/{order_id}/assessment")
    assessment = (
        assessment_result.data
        if assessment_result.success and isinstance(assessment_result.data, dict)
        else None
    )
    return ApiResult(
        True,
        200,
        {
            "order": order_result.data,
            "assessment": assessment,
            "payment": {**payment_result.data, "method": method},
            "dispatch": {},
            "tracking": {},
        },
        "Compatibility lifecycle loaded",
        None,
    )


def _assessed_amount(order_id: int) -> float | None:
    """Best-effort assessed price so the customer can see what they are paying for."""
    result = _api().get(f"/api/v1/orders/{order_id}/assessment")
    if not result.success or not isinstance(result.data, dict):
        return None
    price = result.data.get("estimated_price")
    if price is None:
        return None
    try:
        return float(price)
    except (TypeError, ValueError):
        return None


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


def _can_manage_customer_payment(order: dict[str, Any]) -> bool:
    user = get_current_user() or {}
    return user.get("role") == "customer" and user.get("user_id") == order.get("customer_id")


def _driver_is_assigned(order_id: int) -> bool:
    user = get_current_user() or {}
    if user.get("role") != "driver" or not isinstance(user.get("driver_id"), int):
        return False
    result = _api().get(f"/api/v1/orders/{order_id}/dispatch")
    if not result.success or not isinstance(result.data, dict):
        return False
    driver = result.data.get("driver")
    return isinstance(driver, dict) and driver.get("driver_id") == user.get("driver_id")


def _can_view_operational_payment(order: dict[str, Any]) -> bool:
    user = get_current_user() or {}
    if user.get("role") == "admin":
        return True
    if _can_manage_customer_payment(order):
        return True
    return _driver_is_assigned(int(order["order_id"]))


def _post_payment_redirect(order_id: int):
    user = get_current_user() or {}
    if user.get("role") == "driver":
        return redirect(url_for("tracking.view_tracking", order_id=order_id))
    return redirect(url_for("orders.view_order", order_id=order_id))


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
                assessed_amount=None,
                form_values={},
                api_error=order_result,
                api_error_message=_safe_error_message(order_result),
            ),
            _failure_status(order_result),
        )
    if not _can_manage_customer_payment(order_result.data):
        return render_template("error.html", message="You cannot access this payment."), 403
    if order_result.data.get("status") != "APPROVED_PENDING_PAYMENT":
        flash(
            "Payment setup is locked because this order is not awaiting payment.",
            "warning",
        )
        return redirect(url_for("orders.view_order", order_id=order_id))

    if request.method == "GET":
        existing = api.get(f"/api/v1/payments/methods/order/{order_id}")
        method = existing.data if existing.success and isinstance(existing.data, dict) else None
        api_error = None
        if not existing.success and existing.error_code != "PAYMENT_METHOD_NOT_FOUND":
            api_error = existing
        return (
            render_template(
                "payment/setup_payment.html",
                order=order_result.data,
                method=method,
                assessed_amount=_assessed_amount(order_id),
                api_error=api_error,
                api_error_message=_safe_error_message(api_error) if api_error else None,
                form_values={},
            ),
            _failure_status(api_error) if api_error else 200,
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
                assessed_amount=_assessed_amount(order_id),
                api_error=ApiResult(
                    False,
                    422,
                    None,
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
                assessed_amount=_assessed_amount(order_id),
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
            ),
            _failure_status(result),
        )

    flash("Payment method set successfully.", "success")
    return redirect(url_for("payments.process_payment", order_id=order_id))


@payment_bp.route("/<int:order_id>/process", methods=["GET", "POST"])
def process_payment(order_id: int):
    api = _api()
    lifecycle_result = _load_payment_lifecycle(order_id)
    if not lifecycle_result.success or not isinstance(lifecycle_result.data, dict):
        return (
            render_template("error.html", message=_safe_error_message(lifecycle_result)),
            _failure_status(lifecycle_result),
        )
    lifecycle = lifecycle_result.data
    order = lifecycle.get("order") or {}
    if not _can_manage_customer_payment(order):
        return render_template("error.html", message="You cannot access this payment."), 403

    payment_context = lifecycle.get("payment") or {}
    method = payment_context.get("method")
    if method is None:
        flash("Please set up a payment method first.", "warning")
        return redirect(url_for("payments.setup_payment", order_id=order_id))

    existing = payment_context.get("payment")
    assessed_amount = None
    assessment = lifecycle.get("assessment") or {}
    if assessment:
        price = assessment.get("estimated_price")
        if price is not None:
            assessed_amount = float(price)

    if request.method == "GET":
        return render_template(
            "payment/process_payment.html",
            order=order,
            method=method,
            payment=existing,
            assessed_amount=assessed_amount,
            timeline=build_lifecycle_timeline(lifecycle),
            payment_attempts=build_payment_attempts(existing),
            api_error=None,
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    method_type = method["method_type"]
    if (
        existing
        and existing.get("status") == "PENDING"
        and method_type == "GATEWAY"
        and existing.get("payment_id")
    ):
        payment_status = "FAILED" if request.form.get("simulate_failure") == "yes" else "PAID"
        result = api.patch(
            f"/api/v1/payments/{existing['payment_id']}/status",
            json={"status": payment_status},
        )
        if not result.success:
            flash(_safe_error_message(result), "error")
            return redirect(url_for("payments.process_payment", order_id=order_id))
        if payment_status == "PAID":
            flash("Payment authorization completed. The order is ready for dispatch.", "success")
            return redirect(url_for("payments.view_receipt", order_id=order_id))
        flash("Gateway authorization failed. Correct the issue and retry.", "error")
        return redirect(url_for("payments.process_payment", order_id=order_id))

    if existing and existing.get("status") != "FAILED":
        flash("Payment already exists for this order.", "info")
        return redirect(url_for("orders.view_order", order_id=order_id))
    if (
        existing
        and existing.get("status") == "FAILED"
        and int(existing.get("attempt_count", 0)) >= 3
    ):
        flash("The maximum of three gateway attempts has been reached.", "error")
        return redirect(url_for("orders.view_order", order_id=order_id))

    values = request.form.to_dict()
    try:
        amount = float(values.get("amount", "0"))
        if amount <= 0:
            raise ValueError
    except ValueError:
        return (
            render_template(
                "payment/process_payment.html",
                order=order,
                method=method,
                payment=None,
                assessed_amount=assessed_amount,
                timeline=build_lifecycle_timeline(lifecycle),
                payment_attempts=build_payment_attempts(existing),
                api_error=ApiResult(
                    False,
                    422,
                    None,
                    "Enter a valid payment amount.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Enter a valid payment amount.",
                form_values=values,
            ),
            422,
        )

    payment_status = "PENDING"
    if method_type == "GATEWAY":
        payment_status = "FAILED" if values.get("simulate_failure") == "yes" else "PAID"

    payload = {
        "order_id": order_id,
        "method_id": method["method_id"],
        "amount": amount,
        "status": payment_status,
    }
    result = api.post("/api/v1/payments", json=payload)
    if not result.success:
        return (
            render_template(
                "payment/process_payment.html",
                order=order,
                method=method,
                payment=None,
                assessed_amount=assessed_amount,
                timeline=build_lifecycle_timeline(lifecycle),
                payment_attempts=build_payment_attempts(existing),
                api_error=result,
                api_error_message=_safe_error_message(result),
                form_values=values,
            ),
            _failure_status(result),
        )

    if payment_status == "FAILED":
        attempt_count = result.data.get("attempt_count", 0) if isinstance(result.data, dict) else 0
        if isinstance(attempt_count, int) and attempt_count >= 3:
            flash(
                "The third gateway attempt failed. The order is rejected and cannot be retried.",
                "error",
            )
        else:
            flash(
                f"Gateway attempt {attempt_count or 1} of 3 failed. Correct the issue and retry.",
                "error",
            )
        return redirect(url_for("payments.process_payment", order_id=order_id))
    if payment_status == "PAID":
        flash("Payment processed successfully.", "success")
        return redirect(url_for("payments.view_receipt", order_id=order_id))

    flash(f"{method_type} payment recorded for deferred settlement.", "success")
    return redirect(url_for("orders.view_order", order_id=order_id))


@payment_bp.route("/<int:order_id>/receipt", methods=["GET", "POST"])
def view_receipt(order_id: int):
    api = _api()
    order_result = api.get(f"/api/v1/orders/{order_id}")
    order = (
        order_result.data if order_result.success and isinstance(order_result.data, dict) else None
    )
    if order is None:
        return (
            render_template("error.html", message=_safe_error_message(order_result)),
            _failure_status(order_result),
        )
    user = get_current_user() or {}
    if not _can_view_operational_payment(order):
        return render_template("error.html", message="You cannot access this payment."), 403

    payment_result = api.get(f"/api/v1/orders/{order_id}/payment")
    payment_data = (
        payment_result.data
        if isinstance(payment_result.data, dict) and payment_result.success
        else None
    )
    payment = payment_data.get("payment") if payment_data else None
    if payment is None:
        flash("No payment found for this order.", "warning")
        if user.get("role") == "customer":
            return redirect(url_for("payments.setup_payment", order_id=order_id))
        return _post_payment_redirect(order_id)

    payment_id = payment["payment_id"]
    receipt_result = api.get(f"/api/v1/payments/{payment_id}/receipt")
    receipt = (
        receipt_result.data
        if receipt_result.success and isinstance(receipt_result.data, dict)
        else None
    )
    receipt_error = None
    if not receipt_result.success and receipt_result.error_code not in {
        "RECEIPT_NOT_FOUND",
        "PAYMENT_RECEIPT_NOT_FOUND",
    }:
        receipt_error = receipt_result

    method_result = api.get(f"/api/v1/payments/methods/order/{order_id}")
    method = (
        method_result.data
        if method_result.success and isinstance(method_result.data, dict)
        else None
    )
    method_error = None if method_result.success else method_result
    load_error = receipt_error or method_error
    if load_error is not None:
        return (
            render_template(
                "payment/receipt.html",
                order=order,
                payment=payment,
                method=method,
                receipt=receipt,
                api_error=load_error,
                api_error_message=_safe_error_message(load_error),
                can_issue_receipt=False,
            ),
            _failure_status(load_error),
        )

    if request.method == "GET":
        return render_template(
            "payment/receipt.html",
            order=order,
            payment=payment,
            method=method,
            receipt=receipt,
            api_error=None,
            can_issue_receipt=user.get("role") in {"admin", "customer"},
        )

    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    if user.get("role") not in {"admin", "customer"}:
        return render_template("error.html", message="This action is not permitted."), 403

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
                    False,
                    422,
                    None,
                    "Enter a receipt reference.",
                    "VALIDATION_ERROR",
                ),
                api_error_message="Enter a receipt reference.",
                can_issue_receipt=True,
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
                can_issue_receipt=True,
            ),
            _failure_status(result),
        )

    flash("Receipt issued successfully.", "success")
    return redirect(url_for("payments.view_receipt", order_id=order_id))


@payment_bp.route("/<int:order_id>/confirm-cod", methods=["POST"])
def confirm_cod(order_id: int):
    user = get_current_user() or {}
    if user.get("role") == "driver" and not _driver_is_assigned(order_id):
        return render_template("error.html", message="You cannot access this payment."), 403
    if user.get("role") not in {"admin", "driver"}:
        return render_template("error.html", message="This action is not permitted."), 403
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    api = _api()
    payment_info = api.get(f"/api/v1/orders/{order_id}/payment")
    if not payment_info.success or not isinstance(payment_info.data, dict):
        flash("No payment found for this order.", "warning")
        return _post_payment_redirect(order_id)
    method_data = payment_info.data.get("method")
    payment_data = payment_info.data.get("payment")
    if not isinstance(method_data, dict) or method_data.get("method_type") != "COD":
        flash("Only cash-on-delivery payments can be confirmed here.", "error")
        return _post_payment_redirect(order_id)
    if not payment_data or not isinstance(payment_data, dict):
        flash("No payment recorded yet.", "warning")
        return _post_payment_redirect(order_id)
    payment_id = payment_data.get("payment_id")
    if not payment_id:
        flash("No payment recorded yet.", "warning")
        return _post_payment_redirect(order_id)
    if payment_data.get("status") == "PAID":
        flash("Cash-on-delivery payment is already confirmed.", "info")
        return _post_payment_redirect(order_id)
    if payment_data.get("status") != "PENDING":
        flash("This cash-on-delivery payment cannot be confirmed in its current state.", "error")
        return _post_payment_redirect(order_id)
    result = api.patch(
        f"/api/v1/payments/{payment_id}/status",
        json={"status": "PAID"},
    )
    if not result.success:
        flash(_safe_error_message(result), "error")
        return _post_payment_redirect(order_id)
    flash("Cash-on-delivery payment confirmed. The order status has been refreshed.", "success")
    return _post_payment_redirect(order_id)
