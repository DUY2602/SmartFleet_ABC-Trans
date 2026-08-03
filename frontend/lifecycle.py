from __future__ import annotations

from typing import Any


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def build_lifecycle_timeline(lifecycle: dict[str, Any]) -> list[dict[str, Any]]:
    order = _dict(lifecycle.get("order"))
    assessment = _dict(lifecycle.get("assessment"))
    payment_context = _dict(lifecycle.get("payment"))
    payment = _dict(payment_context.get("payment"))
    dispatch = _dict(lifecycle.get("dispatch"))
    shipment = _dict(dispatch.get("shipment"))
    tracking_context = _dict(lifecycle.get("tracking"))
    tracking = _dict(tracking_context.get("tracking"))
    pod = _dict(tracking_context.get("pod"))
    order_status = str(order.get("status", ""))
    outcome = str(assessment.get("outcome", ""))
    payment_status = str(payment.get("status", ""))
    milestone = str(shipment.get("current_milestone", ""))

    stages: list[dict[str, Any]] = [
        {
            "key": "order",
            "label": "Order",
            "identifier": f"ORD-{order.get('order_id')}",
            "state": "completed",
            "timestamp": order.get("created_at"),
            "detail": "Request recorded as an immutable audit entry.",
        }
    ]

    # The order status is authoritative. A stale assessment row must not report a
    # decision the order itself has not moved on from.
    if order_status == "PENDING_APPROVAL":
        assessment_state, assessment_detail = "current", "Awaiting administrator assessment."
    elif outcome == "APPROVED":
        assessment_state, assessment_detail = "completed", "Assessment approved."
    elif outcome in {"CLARIFICATION", "REJECTED"}:
        assessment_state = "blocked"
        assessment_detail = assessment.get("reason") or (
            "Customer clarification is required."
            if outcome == "CLARIFICATION"
            else "The request was rejected."
        )
    else:
        assessment_state, assessment_detail = "current", "Awaiting administrator assessment."
    stages.append(
        {
            "key": "assessment",
            "label": "Assessment",
            "identifier": f"ORD-{order.get('order_id')}",
            "state": assessment_state,
            "timestamp": assessment.get("created_at"),
            "detail": assessment_detail,
        }
    )

    payment_identifier = (
        f"PAY-{payment.get('payment_id')}" if payment.get("payment_id") else "PAY—pending"
    )
    if payment_status == "FAILED":
        payment_state, payment_detail = "blocked", "Payment failed; a retry may be available."
    elif payment_status == "PAID" or order_status in {
        "CONFIRMED_FOR_DISPATCH",
        "DISPATCHED",
        "COMPLETED",
    }:
        payment_state = "completed"
        payment_detail = (
            "Settlement confirmed."
            if payment_status == "PAID"
            else "Dispatch confirmed; settlement follows the selected deferred method."
        )
    elif order_status == "APPROVED_PENDING_PAYMENT":
        payment_state, payment_detail = "current", "Payment setup or confirmation is required."
    else:
        payment_state, payment_detail = "blocked", "Assessment must be approved first."
    stages.append(
        {
            "key": "payment",
            "label": "Payment",
            "identifier": payment_identifier,
            "state": payment_state,
            "timestamp": payment.get("updated_at") or payment.get("created_at"),
            "detail": payment_detail,
        }
    )

    shipment_identifier = (
        f"SHP-{shipment.get('shipment_id')}" if shipment.get("shipment_id") else "SHP—pending"
    )
    if shipment:
        dispatch_state, dispatch_detail = "completed", "Vehicle and driver assigned."
    elif order_status == "CONFIRMED_FOR_DISPATCH":
        dispatch_state, dispatch_detail = "current", "Ready for an eligible resource assignment."
    else:
        dispatch_state, dispatch_detail = "blocked", "Payment stage must confirm dispatch first."
    stages.append(
        {
            "key": "dispatch",
            "label": "Dispatch",
            "identifier": shipment_identifier,
            "state": dispatch_state,
            "timestamp": _dict(dispatch.get("assignment")).get("assignment_timestamp"),
            "detail": dispatch_detail,
        }
    )

    if milestone == "DELIVERY_FAILED":
        tracking_state, tracking_detail = (
            "blocked",
            "Delivery failed; operational recovery required.",
        )
    elif milestone in {"PICKED_UP", "IN_TRANSIT"}:
        tracking_state, tracking_detail = "current", milestone.replace("_", " ").title()
    elif milestone == "DELIVERED":
        tracking_state, tracking_detail = "completed", "Shipment marked delivered."
    else:
        tracking_state, tracking_detail = "blocked", "Dispatch must create the shipment first."
    stages.append(
        {
            "key": "tracking",
            "label": "Tracking",
            "identifier": shipment_identifier,
            "state": tracking_state,
            "timestamp": tracking.get("updated_at") or shipment.get("updated_at"),
            "detail": tracking_detail,
        }
    )

    if pod:
        pod_state, pod_detail = "completed", "Proof of delivery recorded."
    elif milestone == "DELIVERED":
        pod_state, pod_detail = "current", "Awaiting recipient evidence."
    else:
        pod_state, pod_detail = "blocked", "Available after delivery is recorded."
    stages.append(
        {
            "key": "pod",
            "label": "POD",
            "identifier": shipment_identifier,
            "state": pod_state,
            "timestamp": pod.get("timestamp"),
            "detail": pod_detail,
        }
    )

    if order_status == "COMPLETED":
        completion_state, completion_detail = "completed", "Order lifecycle complete."
    elif pod:
        completion_state = "current"
        completion_detail = "Waiting for the existing payment and delivery completion guards."
    elif milestone == "DELIVERY_FAILED" or payment_status == "FAILED":
        completion_state, completion_detail = "blocked", "Resolve the blocked stage first."
    else:
        completion_state, completion_detail = "blocked", "POD and payment guards are not complete."
    stages.append(
        {
            "key": "completion",
            "label": "Completion",
            "identifier": f"ORD-{order.get('order_id')}",
            "state": completion_state,
            "timestamp": order.get("updated_at") if order_status == "COMPLETED" else None,
            "detail": completion_detail,
        }
    )
    return stages


def build_payment_attempts(payment: dict[str, Any] | None) -> list[dict[str, Any]]:
    data = _dict(payment)
    used = max(0, min(int(data.get("attempt_count") or 0), 3))
    status = str(data.get("status", ""))
    if status == "PAID" and used == 0:
        used = 1
    attempts = []
    for number in range(1, 4):
        if number < used:
            state = "used"
        elif number == used and used:
            if status == "FAILED":
                state = "failed"
            elif status == "PAID":
                state = "used"
            else:
                state = "current"
        elif number == used + 1 and status == "FAILED" and used < 3:
            state = "available"
        else:
            state = "locked"
        attempts.append({"number": number, "state": state})
    return attempts


def build_tracking_visual(points: Any) -> dict[str, Any]:
    vietnam_latitude_range = (8.0, 24.0)
    vietnam_longitude_range = (102.0, 110.0)
    valid: list[dict[str, Any]] = []
    invalid_count = 0
    for raw in points if isinstance(points, list) else []:
        if not isinstance(raw, dict):
            invalid_count += 1
            continue
        try:
            latitude = float(raw.get("latitude"))
            longitude = float(raw.get("longitude"))
        except (TypeError, ValueError):
            invalid_count += 1
            continue
        if not (
            vietnam_latitude_range[0] <= latitude <= vietnam_latitude_range[1]
            and vietnam_longitude_range[0] <= longitude <= vietnam_longitude_range[1]
        ):
            invalid_count += 1
            continue
        valid.append({**raw, "latitude": latitude, "longitude": longitude})

    if not valid:
        return {"points": [], "polyline": "", "invalid_count": invalid_count, "last_updated": None}

    latitudes = [point["latitude"] for point in valid]
    longitudes = [point["longitude"] for point in valid]
    lat_span = max(latitudes) - min(latitudes)
    lon_span = max(longitudes) - min(longitudes)
    plotted = []
    for index, point in enumerate(valid):
        if len(valid) == 1:
            x = y = 50.0
        else:
            x = 8 + (point["longitude"] - min(longitudes)) / (lon_span or 1) * 84
            y = 92 - (point["latitude"] - min(latitudes)) / (lat_span or 1) * 84
            if lon_span == 0:
                x = 8 + index / (len(valid) - 1) * 84
            if lat_span == 0:
                y = 50.0
        plotted.append({**point, "x": round(x, 2), "y": round(y, 2), "sequence": index + 1})
    return {
        "points": plotted,
        "polyline": " ".join(f"{point['x']},{point['y']}" for point in plotted),
        "invalid_count": invalid_count,
        "last_updated": valid[-1].get("timestamp"),
    }


def build_tracking_events(shipment: dict[str, Any] | None, has_pod: bool) -> list[dict[str, Any]]:
    data = _dict(shipment)
    current = str(data.get("current_milestone", ""))
    normal_order = ["PICKED_UP", "IN_TRANSIT", "DELIVERED"]
    events = []
    for index, event in enumerate(normal_order):
        current_index = normal_order.index(current) if current in normal_order else -1
        if current == "DELIVERY_FAILED":
            state = "completed" if event == "PICKED_UP" else "blocked"
        elif current_index > index or (event == "DELIVERED" and current == "DELIVERED" and has_pod):
            state = "completed"
        elif current_index == index:
            state = "current"
        else:
            state = "blocked"
        timestamp = None
        if event == "PICKED_UP" and current:
            timestamp = data.get("created_at")
        elif event == current:
            timestamp = data.get("updated_at")
        events.append({"label": event, "state": state, "timestamp": timestamp})
    if current == "DELIVERY_FAILED":
        events.append(
            {
                "label": "DELIVERY_FAILED",
                "state": "current",
                "timestamp": data.get("updated_at"),
            }
        )
    return events


__all__ = [
    "build_lifecycle_timeline",
    "build_payment_attempts",
    "build_tracking_events",
    "build_tracking_visual",
]
