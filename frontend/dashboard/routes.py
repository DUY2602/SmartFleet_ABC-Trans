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


def _action_item(lifecycle, *, label, href, description):
    order = lifecycle.get("order") or {}
    shipment = (lifecycle.get("dispatch") or {}).get("shipment") or {}
    return {
        "identifier": (
            f"SHP-{shipment['shipment_id']}"
            if shipment.get("shipment_id")
            else f"ORD-{order.get('order_id')}"
        ),
        "route": (
            f"{order.get('search_criteria_snapshot', {}).get('pickup_location', 'Pickup')} → "
            f"{order.get('search_criteria_snapshot', {}).get('dropoff_location', 'Drop-off')}"
        ),
        "status": order.get("status"),
        "label": label,
        "href": href,
        "description": description,
    }


PIPELINE_SPECS = [
    (
        "A1",
        "Order & assessment",
        {"PENDING_APPROVAL", "PENDING_CLARIFICATION"},
        "awaiting a decision",
    ),
    ("A2", "Payment", {"APPROVED_PENDING_PAYMENT"}, "awaiting settlement"),
    ("A3", "Dispatch", {"CONFIRMED_FOR_DISPATCH"}, "awaiting resources"),
    ("A4", "Tracking & POD", {"DISPATCHED"}, "in delivery"),
]


def _build_pipeline(lifecycles):
    """Count records sitting at each A1-A4 stage within the caller's own scope.

    The dashboard covers many shipments at once, so no single stage can be "current"
    the way it can on a one-order page. Each stage reports how much work it holds.
    """
    statuses = [str((lifecycle.get("order") or {}).get("status", "")) for lifecycle in lifecycles]
    pipeline = []
    for code, label, matching, caption in PIPELINE_SPECS:
        count = sum(1 for status in statuses if status in matching)
        pipeline.append(
            {
                "code": code,
                "label": label,
                "count": count,
                "caption": caption if count else "queue clear",
            }
        )
    return pipeline


def _build_action_groups(role, lifecycles):
    groups = []
    if role == "admin":
        specs = [
            ("Ready to close", "Delivered and paid orders ready for final closure", "close"),
            ("Assessment queue", "New requests awaiting an A1 decision", "assessment"),
            ("Payment attention", "Approved or failed A2 records needing review", "payment"),
            ("Ready for dispatch", "Orders eligible for A3 resource assignment", "dispatch"),
            ("Active shipments", "A4 shipments moving through the network", "active"),
            ("Awaiting POD", "Delivered shipments missing recipient evidence", "pod"),
        ]
    elif role == "customer":
        specs = [
            (
                "Clarification required",
                "Create a corrected request without changing the original",
                "clarification",
            ),
            ("Payment required", "Approved orders ready for an A2 method", "payment"),
            ("Active shipment", "Dispatched orders with live A4 context", "active"),
            ("Completed orders", "Finished journeys with preserved identifiers", "completed"),
        ]
    else:
        specs = [
            ("Upload POD", "Delivered shipments awaiting recipient evidence", "pod"),
            ("Update milestone", "Active shipments ready for the next event", "milestone"),
            ("Start tracking", "Shipments that need a tracking stream", "start"),
            ("Assigned deliveries", "Completed and closed assigned deliveries", "assigned"),
        ]

    for title, empty_copy, key in specs:
        items = []
        for lifecycle in lifecycles:
            order = lifecycle.get("order") or {}
            payment = (lifecycle.get("payment") or {}).get("payment") or {}
            dispatch = lifecycle.get("dispatch") or {}
            shipment = dispatch.get("shipment") or {}
            tracking_context = lifecycle.get("tracking") or {}
            tracking = tracking_context.get("tracking") or {}
            pod = tracking_context.get("pod") or {}
            order_id = order.get("order_id")
            status = order.get("status")
            milestone = shipment.get("current_milestone")
            matches = False
            label = "Open record"
            href = url_for("orders.view_order", order_id=order_id)
            description = "Review the connected lifecycle."

            if role == "admin":
                if (
                    key == "close"
                    and status == "DISPATCHED"
                    and milestone == "DELIVERED"
                    and payment.get("status") == "PAID"
                ):
                    matches, label = True, "Close completed order"
                    description = (
                        "Delivery and payment are confirmed. Close the workflow and preserve "
                        "the final record."
                    )
                elif key == "assessment" and status == "PENDING_APPROVAL":
                    matches, label, description = (
                        True,
                        "Assess order",
                        "Open the A1 assessment decision.",
                    )
                elif key == "payment" and status == "APPROVED_PENDING_PAYMENT":
                    matches = True
                    label = "Review payment"
                    description = (
                        "Gateway payment failed; customer retry is available."
                        if payment.get("status") == "FAILED"
                        else "Customer payment or authorization is still required."
                    )
                elif key == "dispatch" and status == "CONFIRMED_FOR_DISPATCH":
                    matches, label = True, "Assign resources"
                    href = url_for("dispatch.assign", order_id=order_id)
                    description = "Compare eligible vehicle and driver resources."
                elif (
                    key == "active"
                    and status == "DISPATCHED"
                    and milestone
                    not in {
                        "DELIVERED",
                        "DELIVERY_FAILED",
                    }
                ):
                    matches, label = True, "Monitor shipment"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Review the current route and milestone."
                elif key == "pod" and milestone == "DELIVERED" and not pod:
                    matches, label = True, "Review POD state"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Shipment is delivered but evidence is pending."
            elif role == "customer":
                if key == "clarification" and status == "PENDING_CLARIFICATION":
                    matches, label = True, "Create correction"
                    href = url_for("orders.new_order", corrected_from=order_id)
                    description = (
                        "Start a linked corrected request; the original remains unchanged."
                    )
                elif key == "payment" and status == "APPROVED_PENDING_PAYMENT":
                    matches = True
                    method = (lifecycle.get("payment") or {}).get("method") or {}
                    if method:
                        label = (
                            "Retry payment"
                            if payment.get("status") == "FAILED"
                            else "Complete payment"
                        )
                        href = url_for("payments.process_payment", order_id=order_id)
                        description = (
                            "Resolve the failed gateway attempt."
                            if payment.get("status") == "FAILED"
                            else "Finish the existing payment authorization."
                        )
                    else:
                        label = "Set up payment"
                        href = url_for("payments.setup_payment", order_id=order_id)
                        description = "Choose the supported A2 method."
                elif key == "active" and status == "DISPATCHED":
                    matches, label = True, "Track shipment"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Follow the latest GPS and event state."
                elif key == "completed" and status == "COMPLETED":
                    matches, label, description = (
                        True,
                        "View completed order",
                        "Review final POD and identifiers.",
                    )
            else:
                if (
                    key == "assigned"
                    and shipment
                    and (
                        status == "COMPLETED"
                        or milestone == "DELIVERY_FAILED"
                        or (milestone == "DELIVERED" and pod)
                    )
                ):
                    matches, label = True, "Open assignment"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Review this assigned delivery record."
                elif (
                    key == "start"
                    and status == "DISPATCHED"
                    and shipment
                    and milestone in {"PICKED_UP", "IN_TRANSIT"}
                    and not tracking
                ):
                    matches, label = True, "Open assignment — start tracking"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Create the A4 tracking stream."
                elif (
                    key == "milestone"
                    and tracking
                    and milestone
                    not in {
                        "DELIVERED",
                        "DELIVERY_FAILED",
                    }
                ):
                    matches, label = True, "Open assignment — update milestone"
                    href = url_for("tracking.view_tracking", order_id=order_id)
                    description = "Record the next allowed shipment event."
                elif key == "pod" and milestone == "DELIVERED" and not pod:
                    matches, label = True, "Upload POD"
                    href = url_for("tracking.proof_of_delivery", order_id=order_id)
                    description = "Capture recipient name and evidence."
            if matches:
                items.append(
                    _action_item(
                        lifecycle,
                        label=label,
                        href=href,
                        description=description,
                    )
                )
        groups.append({"title": title, "empty_copy": empty_copy, "items": items})
    return groups


def _dashboard_focus(role, groups):
    """Return one dominant action and remove its duplicate from supporting queues."""
    priorities = {
        "admin": [
            "Ready to close",
            "Assessment queue",
            "Payment attention",
            "Ready for dispatch",
            "Awaiting POD",
            "Active shipments",
        ],
        "customer": [
            "Clarification required",
            "Payment required",
            "Active shipment",
            "Completed orders",
        ],
        "driver": ["Upload POD", "Update milestone", "Start tracking", "Assigned deliveries"],
    }
    featured = None
    for title in priorities.get(role, []):
        group = next((item for item in groups if item["title"] == title), None)
        if group and group["items"]:
            featured = {**group["items"][0], "group_title": group["title"]}
            break

    if featured is None:
        return None, groups

    supporting = []
    removed = False
    for group in groups:
        items = []
        for item in group["items"]:
            is_featured = (
                not removed
                and group["title"] == featured["group_title"]
                and item["identifier"] == featured["identifier"]
                and item["href"] == featured["href"]
            )
            if is_featured:
                removed = True
            else:
                items.append(item)
        supporting.append({**group, "items": items})
    return featured, supporting


@dashboard_bp.get("/")
def index():
    user = get_current_user()
    if user is None:
        return redirect(url_for("auth.login"))

    api = _api()
    role = user.get("role")
    if role not in {"admin", "customer", "driver"}:
        return render_template("error.html", message="This account role is not supported."), 403

    params = {}
    if role == "customer":
        params["customer_id"] = user["user_id"]
    elif role == "driver":
        driver_id = user.get("driver_id")
        if not isinstance(driver_id, int) or driver_id <= 0:
            return render_template(
                "dashboard.html",
                user=user,
                lifecycles=[],
                action_groups=_build_action_groups(role, []),
                pipeline=_build_pipeline([]),
                dashboard_error=(
                    "This driver account is not linked to a driver record. "
                    "Contact an administrator."
                ),
            )
        params["driver_id"] = driver_id
    result = api.get("/api/v1/order-lifecycles", params=params)
    lifecycles = []
    dashboard_error = None
    if result.success and isinstance(result.data, dict):
        lifecycle_list = result.data.get("lifecycles", [])
        if isinstance(lifecycle_list, list):
            lifecycles = lifecycle_list
        else:
            dashboard_error = "Action Centre data could not be loaded. Please try again later."
    elif result.error_code in {"DATABASE_ERROR", "INTERNAL_SERVER_ERROR"}:
        dashboard_error = "Action Centre is temporarily unavailable. Please try again later."
    else:
        dashboard_error = result.message

    action_groups = _build_action_groups(role, lifecycles)
    featured_action, supporting_groups = _dashboard_focus(role, action_groups)
    return render_template(
        "dashboard.html",
        user=user,
        lifecycles=lifecycles,
        action_groups=action_groups,
        supporting_groups=supporting_groups,
        featured_action=featured_action,
        pipeline=_build_pipeline(lifecycles),
        dashboard_error=dashboard_error,
    )
