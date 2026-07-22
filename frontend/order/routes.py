from typing import Any

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from frontend.api_client import ApiClient, ApiResult
from frontend.security import csrf_is_valid

order_bp = Blueprint("orders", __name__, url_prefix="/orders")


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _customer_choices() -> list[dict[str, Any]]:
    combined: dict[int, dict[str, Any]] = {
        int(customer["customer_id"]): dict(customer)
        for customer in current_app.config["SEEDED_CUSTOMERS"]
    }
    for customer in session.get("created_customers", []):
        if isinstance(customer, dict) and isinstance(customer.get("customer_id"), int):
            combined[customer["customer_id"]] = {
                "customer_id": customer["customer_id"],
                "name": str(customer.get("name", "Customer")),
                "account_class": str(customer.get("account_class", "")),
            }
    return [combined[customer_id] for customer_id in sorted(combined)]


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


def _safe_error_message(result: ApiResult) -> str:
    if result.error_code in {"DATABASE_ERROR", "INTERNAL_SERVER_ERROR"}:
        return "The service could not complete this request. Please try again later."
    return result.message


def _failure_status(result: ApiResult, *, recoverable_form: bool = False) -> int:
    if recoverable_form and result.status_code == 422:
        return 422
    if result.status_code is not None and 400 <= result.status_code < 500:
        return result.status_code
    return 503


def _branches() -> tuple[list[dict[str, Any]], ApiResult | None]:
    result = _api().get("/api/v1/branches")
    if not result.success:
        return [], result
    if not isinstance(result.data, dict) or not isinstance(result.data.get("branches"), list):
        invalid = ApiResult(
            False,
            result.status_code,
            None,
            "The backend returned an invalid response. Please try again later.",
            "INVALID_BACKEND_RESPONSE",
        )
        return [], invalid
    return result.data["branches"], None


def _render_order_form(
    *,
    form_values: dict[str, Any] | None = None,
    field_errors: dict[str, list[str]] | None = None,
    api_error: ApiResult | None = None,
    status_code: int = 200,
):
    branches, branch_error = _branches()
    visible_error = api_error or branch_error
    selected_customer_id = request.args.get("customer_id")
    if form_values and form_values.get("customer_id"):
        selected_customer_id = str(form_values["customer_id"])
    return (
        render_template(
            "order/search.html",
            customers=_customer_choices(),
            branches=branches,
            form_values=form_values or {},
            field_errors=field_errors or {},
            api_error=visible_error,
            api_error_message=_safe_error_message(visible_error) if visible_error else None,
            selected_customer_id=selected_customer_id,
            form_enabled=bool(branches),
        ),
        status_code
        if api_error
        else (_failure_status(branch_error) if branch_error else status_code),
    )


@order_bp.route("/new", methods=["GET", "POST"])
def new_order():
    if request.method == "GET":
        return _render_order_form()
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    local_errors: dict[str, list[str]] = {}
    try:
        customer_id = int(values.get("customer_id", ""))
    except ValueError:
        customer_id = 0
        local_errors["customer_id"] = ["Select a valid customer."]
    try:
        branch_id = int(values.get("origin_branch_id", ""))
    except ValueError:
        branch_id = 0
        local_errors["origin_branch_id"] = ["Select a valid branch."]
    numeric_values: dict[str, float] = {}
    for field in ("weight_kg", "volume_m3"):
        try:
            numeric_values[field] = float(values.get(field, ""))
        except ValueError:
            local_errors[field] = ["Enter a valid number."]

    if local_errors:
        return _render_order_form(
            form_values=values,
            field_errors=local_errors,
            status_code=422,
        )

    service_type = values.get("service_type", "").strip() or None
    payload = {
        "customer_id": customer_id,
        "origin_branch_id": branch_id,
        "search_criteria": {
            "pickup_location": values.get("pickup_location", ""),
            "dropoff_location": values.get("dropoff_location", ""),
            "weight_kg": numeric_values["weight_kg"],
            "volume_m3": numeric_values["volume_m3"],
            "service_type": service_type,
        },
    }
    result = _api().post("/api/v1/orders", json=payload)
    if not result.success:
        return _render_order_form(
            form_values=values,
            field_errors=_field_errors(result),
            api_error=result,
            status_code=_failure_status(result, recoverable_form=True),
        )
    if not isinstance(result.data, dict) or not isinstance(result.data.get("order_id"), int):
        invalid = ApiResult(
            False,
            result.status_code,
            None,
            "The backend returned an invalid response. Please try again later.",
            "INVALID_BACKEND_RESPONSE",
        )
        return _render_order_form(
            form_values=values,
            api_error=invalid,
            status_code=503,
        )
    return redirect(url_for("orders.order_created", order_id=result.data["order_id"]))


@order_bp.get("/<int:order_id>/created")
def order_created(order_id: int):
    result = _api().get(f"/api/v1/orders/{order_id}")
    if not result.success or not isinstance(result.data, dict):
        return (
            render_template(
                "order/order_created.html",
                order=None,
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            _failure_status(result),
        )
    return render_template("order/order_created.html", order=result.data, api_error=None)


@order_bp.post("/<int:order_id>/assess")
def assess_order(order_id: int):
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    result = _api().post(f"/api/v1/orders/{order_id}/assess")
    if result.success:
        return redirect(url_for("orders.assessment_result", order_id=order_id))
    order_result = _api().get(f"/api/v1/orders/{order_id}")
    order = (
        order_result.data
        if order_result.success and isinstance(order_result.data, dict)
        else None
    )
    return (
        render_template(
            "order/order_created.html",
            order=order,
            api_error=result,
            api_error_message=_safe_error_message(result),
        ),
        _failure_status(result),
    )


@order_bp.get("/<int:order_id>/assessment")
def assessment_result(order_id: int):
    order_result = _api().get(f"/api/v1/orders/{order_id}")
    if not order_result.success or not isinstance(order_result.data, dict):
        return (
            render_template(
                "order/assessment_result.html",
                order=None,
                assessment=None,
                api_error=order_result,
                api_error_message=_safe_error_message(order_result),
            ),
            _failure_status(order_result),
        )

    assessment = _api().get(f"/api/v1/orders/{order_id}/assessment")
    missing_assessment = assessment.error_code == "ASSESSMENT_NOT_FOUND"
    if not assessment.success and not missing_assessment:
        return (
            render_template(
                "order/assessment_result.html",
                order=order_result.data,
                assessment=None,
                api_error=assessment,
                api_error_message=_safe_error_message(assessment),
            ),
            _failure_status(assessment),
        )
    assessment_data = assessment.data if isinstance(assessment.data, dict) else None
    return render_template(
        "order/assessment_result.html",
        order=order_result.data,
        assessment=assessment_data,
        missing_assessment=missing_assessment,
        api_error=None,
    )


@order_bp.get("")
def recent_orders():
    params: dict[str, Any] = {}
    filter_error = None
    customer_id = request.args.get("customer_id", "").strip()
    status_filter = request.args.get("status", "").strip()
    if customer_id:
        try:
            parsed_customer_id = int(customer_id)
            if parsed_customer_id <= 0:
                raise ValueError
            params["customer_id"] = parsed_customer_id
        except ValueError:
            filter_error = "Customer filter must be a positive integer."
    if status_filter:
        if status_filter in current_app.config["ORDER_STATUSES"]:
            params["status"] = status_filter
        else:
            filter_error = "Select a valid order status."

    result = _api().get("/api/v1/orders", params=params or None)
    orders = []
    if result.success and isinstance(result.data, dict):
        candidate_orders = result.data.get("orders")
        if isinstance(candidate_orders, list):
            orders = candidate_orders
        else:
            result = ApiResult(
                False,
                result.status_code,
                None,
                "The backend returned an invalid response. Please try again later.",
                "INVALID_BACKEND_RESPONSE",
            )
    return (
        render_template(
            "order/orders.html",
            orders=orders,
            customers=_customer_choices(),
            statuses=current_app.config["ORDER_STATUSES"],
            selected_customer_id=customer_id,
            selected_status=status_filter,
            filter_error=filter_error,
            api_error=None if result.success else result,
            api_error_message=None if result.success else _safe_error_message(result),
        ),
        200 if result.success else _failure_status(result),
    )


@order_bp.route("/customers/new", methods=["GET", "POST"])
def new_customer():
    if request.method == "GET":
        return render_template("order/customer_form.html", form_values={}, field_errors={})
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    try:
        credit_limit = float(values.get("credit_limit", "0"))
    except ValueError:
        return (
            render_template(
                "order/customer_form.html",
                form_values=values,
                field_errors={"credit_limit": ["Enter a valid number."]},
            ),
            422,
        )
    result = _api().post(
        "/api/v1/customers",
        json={
            "name": values.get("name", ""),
            "account_class": values.get("account_class", ""),
            "credit_limit": credit_limit,
        },
    )
    if not result.success:
        return (
            render_template(
                "order/customer_form.html",
                form_values=values,
                field_errors=_field_errors(result),
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            _failure_status(result, recoverable_form=True),
        )
    if not isinstance(result.data, dict) or not isinstance(result.data.get("customer_id"), int):
        return render_template("error.html"), 503

    minimal_customer = {
        "customer_id": result.data["customer_id"],
        "name": str(result.data.get("name", "Customer")),
        "account_class": str(result.data.get("account_class", "")),
    }
    created = [
        customer
        for customer in session.get("created_customers", [])
        if customer.get("customer_id") != minimal_customer["customer_id"]
    ]
    session["created_customers"] = (created + [minimal_customer])[-10:]
    flash("Customer created successfully.", "success")
    return redirect(
        url_for("orders.new_order", customer_id=minimal_customer["customer_id"])
    )
