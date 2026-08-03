from typing import Any

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from frontend import directory
from frontend.api_client import ApiClient, ApiResult
from frontend.lifecycle import build_lifecycle_timeline, build_payment_attempts
from frontend.location_service import GeocodingError, GoGoDukGeocoder
from frontend.security import csrf_is_valid, get_current_user, is_admin, is_authenticated

order_bp = Blueprint("orders", __name__, url_prefix="/orders")


@order_bp.before_request
def require_auth():
    if not is_authenticated():
        return redirect(url_for("auth.login", next=request.full_path))
    user = get_current_user() or {}
    if user.get("role") not in {"admin", "customer"}:
        return render_template("error.html", message="This action is not permitted."), 403
    return None


def _api() -> ApiClient:
    return current_app.extensions["api_client"]


def _address_geocoder() -> GoGoDukGeocoder | None:
    geocoder = current_app.extensions.get("gogoduk_order_geocoder")
    if geocoder is not None:
        return geocoder
    api_key = str(current_app.config.get("GOGODUK_API_KEY") or "").strip()
    if not api_key:
        return None
    geocoder = GoGoDukGeocoder(api_key)
    current_app.extensions["gogoduk_order_geocoder"] = geocoder
    return geocoder


@order_bp.get("/address-suggestions")
def address_suggestions():
    query = " ".join(request.args.get("q", "").split())
    if len(query) < 3:
        return jsonify({"suggestions": []})
    geocoder = _address_geocoder()
    if geocoder is None:
        return jsonify({"suggestions": [], "fallback": True})
    try:
        suggestions = geocoder.suggest(query)
    except GeocodingError:
        return jsonify({"suggestions": [], "fallback": True})
    return jsonify(
        {
            "suggestions": [
                {
                    "place_id": item.place_id,
                    "label": item.label,
                    "primary_text": item.primary_text,
                    "secondary_text": item.secondary_text,
                }
                for item in suggestions
            ]
        }
    )


@order_bp.get("/address-resolve")
def address_resolve():
    place_id = request.args.get("place_id", "").strip()
    fallback_address = request.args.get("fallback", "").strip()
    if not place_id:
        return jsonify({"message": "Choose an address suggestion first."}), 400
    geocoder = _address_geocoder()
    if geocoder is None:
        return jsonify({"message": "Address lookup is temporarily unavailable."}), 503
    try:
        location = geocoder.resolve_place(place_id, fallback_address=fallback_address)
    except GeocodingError as exc:
        status = 422 if exc.code in {"INVALID_PLACE_ID", "OUTSIDE_SERVICE_AREA"} else 503
        return (
            jsonify({"message": "That address could not be resolved. Try a fuller address."}),
            status,
        )
    return jsonify(
        {
            "location": {
                "address": location.address,
                "latitude": location.latitude,
                "longitude": location.longitude,
            }
        }
    )


def _cached_directory(key: str, loader: Any) -> Any:
    """Directory lookup with a short cross-request cache.

    Disabled under TESTING so stubbed API queues stay deterministic; the cache
    itself is covered directly in test_directory_cache.py.
    """
    if current_app.config.get("TESTING"):
        return loader()
    return directory.cached(key, loader)


def _customer_choices() -> list[dict[str, Any]]:
    """Directory lookup, memoised for the current request.

    The order list needs this twice (name column and the admin filter select);
    without the cache each render costs an extra backend round-trip.
    """
    cached = g.get("_sf_customer_choices")
    if cached is not None:
        return cached

    def load() -> list[dict[str, Any]]:
        result = _api().get("/api/v1/customers")
        if not result.success or not isinstance(result.data, dict):
            return []
        candidates = result.data.get("customers", [])
        if not isinstance(candidates, list):
            return []
        return sorted(candidates, key=lambda c: c.get("customer_id", 0))

    customers = _cached_directory("customers", load)
    g._sf_customer_choices = customers
    return customers


def _directory() -> tuple[dict[int, str], dict[int, str]]:
    """Best-effort id -> name maps so operational screens show people, not row ids.

    Customers are only enumerated for an administrator; a customer already knows
    their own name and must not read the rest of the customer table.
    """
    customer_names: dict[int, str] = {}
    branch_names: dict[int, str] = {}

    user = get_current_user() or {}
    if user.get("role") == "admin":
        for customer in _customer_choices():
            identifier = customer.get("customer_id")
            if isinstance(identifier, int) and customer.get("name"):
                customer_names[identifier] = str(customer["name"])
    elif isinstance(user.get("user_id"), int) and user.get("name"):
        customer_names[user["user_id"]] = str(user["name"])

    branches, _ = _branches()
    for branch in branches:
        identifier = branch.get("branch_id")
        if isinstance(identifier, int) and branch.get("branch_name"):
            branch_names[identifier] = str(branch["branch_name"])

    return customer_names, branch_names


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


def _load_order_lifecycle(order_id: int) -> ApiResult:
    aggregate = _api().get(f"/api/v1/order-lifecycles/{order_id}")
    if aggregate.success or aggregate.error_code != "NOT_FOUND":
        return aggregate
    order = _api().get(f"/api/v1/orders/{order_id}")
    if not order.success or not isinstance(order.data, dict):
        return order
    assessment = _api().get(f"/api/v1/orders/{order_id}/assessment")
    if not assessment.success and assessment.error_code != "ASSESSMENT_NOT_FOUND":
        return assessment
    payment = _api().get(f"/api/v1/orders/{order_id}/payment")
    dispatch = _api().get(f"/api/v1/orders/{order_id}/dispatch")
    tracking = _api().get(f"/api/v1/orders/{order_id}/tracking")
    for section in (payment, dispatch, tracking):
        if not section.success:
            return section
    return ApiResult(
        True,
        200,
        {
            "order": order.data,
            "assessment": assessment.data if assessment.success else None,
            "payment": payment.data if isinstance(payment.data, dict) else {},
            "dispatch": dispatch.data if isinstance(dispatch.data, dict) else {},
            "tracking": tracking.data if isinstance(tracking.data, dict) else {},
        },
        "Compatibility lifecycle loaded",
        None,
    )


def _role_templates() -> dict[str, str]:
    user = get_current_user()
    if user and user.get("role") == "admin":
        return {
            "list": "admin/orders/list.html",
            "detail": "admin/orders/detail.html",
            "created": "admin/orders/created.html",
        }
    return {
        "list": "customer/orders/list.html",
        "detail": "customer/orders/detail.html",
        "created": "customer/orders/created.html",
    }


def _branches() -> tuple[list[dict[str, Any]], ApiResult | None]:
    cached = g.get("_sf_branches")
    if cached is not None:
        return cached

    value = _cached_directory("branches", _branches_uncached)
    g._sf_branches = value
    return value


def _branches_uncached() -> tuple[list[dict[str, Any]], ApiResult | None]:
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
    form_mode: str = "create",
    order: dict[str, Any] | None = None,
):
    branches, branch_error = _branches()
    visible_error = api_error or branch_error
    selected_customer_id = request.args.get("customer_id")
    if form_values and form_values.get("customer_id"):
        selected_customer_id = str(form_values["customer_id"])
    user = get_current_user()
    is_self = user is not None and user.get("role") == "customer"
    if is_self and selected_customer_id is None:
        selected_customer_id = str(user["user_id"])
    if is_self:
        return (
            render_template(
                "order/customer_order.html",
                form_values=form_values or {},
                field_errors=field_errors or {},
                api_error=visible_error,
                api_error_message=_safe_error_message(visible_error) if visible_error else None,
                selected_customer_id=selected_customer_id,
                default_branch_id=branches[0].get("branch_id") if branches else None,
                form_enabled=bool(branches),
            ),
            status_code
            if api_error
            else (_failure_status(branch_error) if branch_error else status_code),
        )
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
            form_mode=form_mode,
            order=order,
        ),
        status_code
        if api_error
        else (_failure_status(branch_error) if branch_error else status_code),
    )


def _order_payload_from_form(
    values: dict[str, str],
    *,
    customer_id_override: int | None = None,
) -> tuple[dict[str, Any] | None, dict[str, list[str]]]:
    errors: dict[str, list[str]] = {}
    try:
        customer_id = int(values.get("customer_id", ""))
    except ValueError:
        customer_id = 0
        errors["customer_id"] = ["Select a valid customer."]
    if customer_id_override is not None:
        customer_id = customer_id_override
        errors.pop("customer_id", None)

    try:
        branch_id = int(values.get("origin_branch_id", ""))
    except ValueError:
        branch_id = 0
        errors["origin_branch_id"] = ["Select a valid branch."]

    numeric_values: dict[str, float] = {}
    for field in ("weight_kg", "volume_m3"):
        try:
            numeric_values[field] = float(values.get(field, ""))
        except ValueError:
            errors[field] = ["Enter a valid number."]

    route_coordinates: dict[str, float] = {}
    coordinate_fields = (
        "pickup_latitude",
        "pickup_longitude",
        "dropoff_latitude",
        "dropoff_longitude",
    )
    supplied_coordinate_fields = [
        field for field in coordinate_fields if values.get(field, "").strip()
    ]
    addresses_changed = any(
        values.get(original_field)
        and values.get(current_field, "").strip() != values[original_field].strip()
        for original_field, current_field in (
            ("original_pickup_location", "pickup_location"),
            ("original_dropoff_location", "dropoff_location"),
        )
    )
    if supplied_coordinate_fields and not addresses_changed:
        if len(supplied_coordinate_fields) != len(coordinate_fields):
            errors["route_coordinates"] = [
                "Select both addresses again so the complete route can be located."
            ]
        else:
            try:
                route_coordinates = {field: float(values[field]) for field in coordinate_fields}
            except ValueError:
                errors["route_coordinates"] = [
                    "The route coordinates are invalid. Select both addresses again."
                ]

    corrected_from_id = None
    if values.get("corrected_from_order_id"):
        try:
            corrected_from_id = int(values["corrected_from_order_id"])
        except ValueError:
            errors["corrected_from_order_id"] = ["The correction source is invalid."]

    if errors:
        return None, errors

    service_type = values.get("service_type", "").strip() or None
    goods_type = values.get("goods_type", "").strip() or None
    return (
        {
            "customer_id": customer_id,
            "origin_branch_id": branch_id,
            "search_criteria": {
                "pickup_location": values.get("pickup_location", ""),
                "dropoff_location": values.get("dropoff_location", ""),
                **route_coordinates,
                "weight_kg": numeric_values["weight_kg"],
                "volume_m3": numeric_values["volume_m3"],
                "service_type": service_type,
                "goods_type": goods_type,
                "corrected_from_order_id": corrected_from_id,
            },
        },
        {},
    )


@order_bp.route("/new", methods=["GET", "POST"])
def new_order():
    if request.method == "GET":
        corrected_from = request.args.get("corrected_from", type=int)
        if corrected_from:
            source_result = _api().get(f"/api/v1/order-lifecycles/{corrected_from}")
            if not source_result.success or not isinstance(source_result.data, dict):
                return render_template(
                    "error.html",
                    message=(
                        "The clarification source could not be loaded. "
                        "Return to your orders and try again."
                    ),
                ), _failure_status(source_result)
            source_order = source_result.data.get("order") or {}
            user = get_current_user() or {}
            if user.get("role") != "customer" or source_order.get("customer_id") != user.get(
                "user_id"
            ):
                return render_template(
                    "error.html", message="You cannot create a correction for this order."
                ), 403
            if source_order.get("status") != "PENDING_CLARIFICATION":
                return render_template(
                    "error.html",
                    message="Only an order requiring clarification can start a corrected request.",
                ), 409
            snapshot = source_order.get("search_criteria_snapshot") or {}
            return _render_order_form(
                form_values={
                    **snapshot,
                    "customer_id": source_order.get("customer_id"),
                    "origin_branch_id": source_order.get("origin_branch_id"),
                    "corrected_from_order_id": corrected_from,
                }
            )
        return _render_order_form()
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    user = get_current_user()
    customer_id_override = (
        int(user["user_id"]) if user and user.get("role") == "customer" else None
    )
    payload, local_errors = _order_payload_from_form(
        values,
        customer_id_override=customer_id_override,
    )
    if local_errors:
        return _render_order_form(
            form_values=values,
            field_errors=local_errors,
            status_code=422,
        )
    assert payload is not None
    corrected_from_id = payload["search_criteria"].get("corrected_from_order_id")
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
    return redirect(
        url_for(
            "orders.order_created",
            order_id=result.data["order_id"],
            corrected_from=corrected_from_id,
        )
    )


@order_bp.get("/<int:order_id>/created")
def order_created(order_id: int):
    result = _api().get(f"/api/v1/orders/{order_id}")
    templates = _role_templates()
    if not result.success or not isinstance(result.data, dict):
        return (
            render_template(
                templates["created"],
                order=None,
                api_error=result,
                api_error_message=_safe_error_message(result),
            ),
            _failure_status(result),
        )
    user = get_current_user()
    if (
        user
        and user.get("role") != "admin"
        and result.data.get("customer_id") != user.get("user_id")
    ):
        return render_template("error.html", message="You cannot access this order."), 403
    return render_template(templates["created"], order=result.data, api_error=None)


def _load_editable_admin_order(order_id: int):
    if not is_admin():
        return None, (render_template("error.html", message="This action is not permitted."), 403)
    result = _api().get(f"/api/v1/orders/{order_id}")
    if not result.success or not isinstance(result.data, dict):
        return None, (
            render_template("error.html", message=_safe_error_message(result)),
            _failure_status(result),
        )
    if result.data.get("status") != "PENDING_APPROVAL":
        return None, (
            render_template(
                "error.html",
                message=(
                    "This order is locked because assessment or downstream processing has begun. "
                    "Only orders awaiting assessment can be changed."
                ),
            ),
            409,
        )
    return result.data, None


@order_bp.route("/<int:order_id>/edit", methods=["GET", "POST"])
def edit_order(order_id: int):
    order, error_response = _load_editable_admin_order(order_id)
    if error_response:
        return error_response
    assert order is not None
    snapshot = order.get("search_criteria_snapshot") or {}
    initial_values = {
        **snapshot,
        "customer_id": str(order.get("customer_id", "")),
        "origin_branch_id": str(order.get("origin_branch_id", "")),
    }

    if request.method == "GET":
        return _render_order_form(
            form_values=initial_values,
            form_mode="edit",
            order=order,
        )
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400

    values = request.form.to_dict()
    payload, local_errors = _order_payload_from_form(values)
    if local_errors:
        return _render_order_form(
            form_values=values,
            field_errors=local_errors,
            status_code=422,
            form_mode="edit",
            order=order,
        )
    assert payload is not None
    result = _api().patch(f"/api/v1/orders/{order_id}", json=payload)
    if not result.success:
        return _render_order_form(
            form_values=values,
            field_errors=_field_errors(result),
            api_error=result,
            status_code=_failure_status(result, recoverable_form=True),
            form_mode="edit",
            order=order,
        )

    flash(f"Order ORD-{order_id} was updated.", "success")
    return redirect(url_for("orders.view_order", order_id=order_id))


@order_bp.route("/<int:order_id>/delete", methods=["GET", "POST"])
def delete_order(order_id: int):
    order, error_response = _load_editable_admin_order(order_id)
    if error_response:
        return error_response
    assert order is not None

    if request.method == "POST":
        if not csrf_is_valid():
            return render_template("error.html", message="The form expired. Please try again."), 400
        result = _api().delete(f"/api/v1/orders/{order_id}")
        if result.success:
            flash(f"Order ORD-{order_id} was deleted.", "success")
            return redirect(url_for("orders.recent_orders"))
        customer_names, branch_names = _directory()
        return (
            render_template(
                "admin/orders/delete.html",
                order=order,
                customer_names=customer_names,
                branch_names=branch_names,
                api_error_message=_safe_error_message(result),
            ),
            _failure_status(result),
        )

    customer_names, branch_names = _directory()
    return render_template(
        "admin/orders/delete.html",
        order=order,
        customer_names=customer_names,
        branch_names=branch_names,
        api_error_message=None,
    )


@order_bp.post("/<int:order_id>/complete")
def complete_order(order_id: int):
    if not is_admin():
        return render_template("error.html", message="This action is not permitted."), 403
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    result = _api().patch(f"/api/v1/orders/{order_id}/complete")
    if result.success:
        flash(f"Order ORD-{order_id} is now closed.", "success")
    else:
        flash(_safe_error_message(result), "error")
    return redirect(url_for("orders.view_order", order_id=order_id))


@order_bp.post("/<int:order_id>/assess")
def assess_order(order_id: int):
    if not is_admin():
        return render_template("error.html", message="This action is not permitted."), 403
    if not csrf_is_valid():
        return render_template("error.html", message="The form expired. Please try again."), 400
    result = _api().post(f"/api/v1/orders/{order_id}/assess")
    if result.success:
        return redirect(url_for("orders.view_order", order_id=order_id))
    order_result = _api().get(f"/api/v1/orders/{order_id}")
    order = (
        order_result.data if order_result.success and isinstance(order_result.data, dict) else None
    )
    templates = _role_templates()
    return (
        render_template(
            templates["created"],
            order=order,
            api_error=result,
            api_error_message=_safe_error_message(result),
        ),
        _failure_status(result),
    )


@order_bp.get("/<int:order_id>/assessment")
def assessment_result(order_id: int):
    return view_order(order_id)


@order_bp.get("/<int:order_id>/detail")
def view_order(order_id: int):
    user = get_current_user()
    templates = _role_templates()
    lifecycle_result = _load_order_lifecycle(order_id)
    if not lifecycle_result.success or not isinstance(lifecycle_result.data, dict):
        return (
            render_template(
                templates["detail"],
                order=None,
                assessment=None,
                payment=None,
                dispatch=None,
                tracking=None,
                lifecycle=None,
                timeline=[],
                payment_attempts=[],
                api_error=lifecycle_result,
                api_error_message=_safe_error_message(lifecycle_result),
            ),
            _failure_status(lifecycle_result),
        )

    lifecycle = lifecycle_result.data
    order_data = lifecycle.get("order") or {}
    if user and user.get("role") != "admin" and order_data.get("customer_id") != user["user_id"]:
        return render_template(
            templates["detail"],
            order=None,
            assessment=None,
            payment=None,
            dispatch=None,
            tracking=None,
            api_error_message="You do not have permission to view this order.",
            api_error=type("obj", (object,), {"error_code": "FORBIDDEN"})(),
        ), 403

    assessment_data = lifecycle.get("assessment")
    payment_data = lifecycle.get("payment") or {}
    dispatch_data = lifecycle.get("dispatch") or {}
    tracking_data = lifecycle.get("tracking") or {}
    shipment_data = dispatch_data.get("shipment") or {}
    payment_record = payment_data.get("payment") or {}
    ready_to_close = (
        order_data.get("status") == "DISPATCHED"
        and shipment_data.get("current_milestone") == "DELIVERED"
        and payment_record.get("status") == "PAID"
    )
    customer_names, branch_names = _directory()

    return render_template(
        templates["detail"],
        customer_names=customer_names,
        branch_names=branch_names,
        order=order_data,
        assessment=assessment_data,
        missing_assessment=not assessment_data,
        payment=payment_data,
        dispatch=dispatch_data,
        tracking=tracking_data,
        lifecycle=lifecycle,
        timeline=build_lifecycle_timeline(lifecycle),
        payment_attempts=build_payment_attempts(payment_data.get("payment")),
        ready_to_close=ready_to_close,
        section_errors=[],
        api_error=None,
    )


@order_bp.get("")
def recent_orders():
    params: dict[str, Any] = {}
    filter_error = None

    user = get_current_user()
    if user and user.get("role") != "admin":
        params["customer_id"] = user["user_id"]

    customer_id = request.args.get("customer_id", "").strip()
    status_filter = request.args.get("status", "").strip()
    if customer_id and is_admin():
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
    templates = _role_templates()
    user = get_current_user()
    is_admin_user = user is not None and user.get("role") == "admin"
    tmpl_kwargs: dict[str, Any] = dict(
        orders=orders,
        statuses=current_app.config["ORDER_STATUSES"],
        selected_status=status_filter,
        filter_error=filter_error,
        api_error=None if result.success else result,
        api_error_message=None if result.success else _safe_error_message(result),
    )
    customer_names, branch_names = _directory()
    tmpl_kwargs["customer_names"] = customer_names
    tmpl_kwargs["branch_names"] = branch_names
    if is_admin_user:
        tmpl_kwargs["customers"] = _customer_choices()
        tmpl_kwargs["selected_customer_id"] = customer_id
    return (
        render_template(templates["list"], **tmpl_kwargs),
        200 if result.success else _failure_status(result),
    )
