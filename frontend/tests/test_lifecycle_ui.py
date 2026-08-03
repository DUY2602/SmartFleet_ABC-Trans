from frontend.api_client import ApiResult
from frontend.lifecycle import (
    build_lifecycle_timeline,
    build_payment_attempts,
    build_tracking_events,
    build_tracking_visual,
)


def success(data, status=200):
    return ApiResult(True, status, data, "OK", None)


def lifecycle(status="DISPATCHED", milestone="IN_TRANSIT"):
    shipment = {
        "shipment_id": 12,
        "order_id": 7,
        "assignment_id": 4,
        "current_milestone": milestone,
        "created_at": "2026-07-20T01:00:00+00:00",
        "updated_at": "2026-07-20T02:00:00+00:00",
    }
    return {
        "order": {
            "order_id": 7,
            "customer_id": 1,
            "origin_branch_id": 1,
            "status": status,
            "search_criteria_snapshot": {
                "pickup_location": "District 1",
                "dropoff_location": "Thu Duc",
                "weight_kg": 100,
                "volume_m3": 4,
                "service_type": "STANDARD",
            },
            "created_at": "2026-07-20T00:00:00+00:00",
            "updated_at": "2026-07-20T02:00:00+00:00",
        },
        "assessment": {
            "outcome": "APPROVED",
            "created_at": "2026-07-20T00:30:00+00:00",
        },
        "payment": {
            "method": {"method_type": "GATEWAY"},
            "payment": {
                "payment_id": 9,
                "status": "PAID",
                "attempt_count": 1,
                "updated_at": "2026-07-20T00:45:00+00:00",
            },
            "receipt": None,
        },
        "dispatch": {
            "assignment": {"assignment_timestamp": "2026-07-20T01:00:00+00:00"},
            "shipment": shipment,
            "vehicle": {},
            "driver": {},
        },
        "tracking": {"shipment": shipment, "tracking": None, "pod": None},
    }


def test_timeline_preserves_domain_identifiers_and_states():
    stages = build_lifecycle_timeline(lifecycle())

    assert [stage["label"] for stage in stages] == [
        "Order",
        "Assessment",
        "Payment",
        "Dispatch",
        "Tracking",
        "POD",
        "Completion",
    ]
    assert stages[0]["identifier"] == "ORD-7"
    assert stages[2]["identifier"] == "PAY-9"
    assert stages[3]["identifier"] == "SHP-12"
    assert stages[4]["state"] == "current"


def test_timeline_surfaces_failure_reason_without_technical_detail():
    data = lifecycle(status="PENDING_CLARIFICATION", milestone="")
    data["assessment"] = {"outcome": "CLARIFICATION", "reason": "Confirm cargo dimensions"}
    data["payment"] = {"method": None, "payment": None, "receipt": None}
    data["dispatch"] = {}
    data["tracking"] = {}

    stages = build_lifecycle_timeline(data)

    assert stages[1]["state"] == "blocked"
    assert stages[1]["detail"] == "Confirm cargo dimensions"
    assert stages[2]["state"] == "blocked"


def test_tracking_visual_excludes_invalid_coordinates_and_marks_last_update():
    visual = build_tracking_visual(
        [
            {"point_id": 1, "latitude": 10.7, "longitude": 106.6, "timestamp": "t1"},
            {"point_id": 2, "latitude": 999, "longitude": 106.7, "timestamp": "bad"},
            {"point_id": 4, "latitude": 50, "longitude": 50, "timestamp": "outside-vn"},
            {"point_id": 3, "latitude": 10.8, "longitude": 106.8, "timestamp": "t3"},
        ]
    )

    assert len(visual["points"]) == 2
    assert visual["invalid_count"] == 2
    assert visual["last_updated"] == "t3"
    assert visual["polyline"]


def test_event_history_includes_delivery_failed_branch():
    events = build_tracking_events(
        {"current_milestone": "DELIVERY_FAILED", "created_at": "t1", "updated_at": "t2"},
        False,
    )

    assert events[-1] == {"label": "DELIVERY_FAILED", "state": "current", "timestamp": "t2"}
    assert next(event for event in events if event["label"] == "DELIVERED")["state"] == "blocked"


def test_payment_attempt_ledger_caps_at_three():
    attempts = build_payment_attempts({"attempt_count": 3, "status": "FAILED"})

    assert len(attempts) == 3
    assert attempts[-1]["state"] == "failed"
    assert all(attempt["state"] != "available" for attempt in attempts)


def test_successful_payment_marks_first_attempt_used_when_counter_is_zero():
    attempts = build_payment_attempts({"attempt_count": 0, "status": "PAID"})

    assert attempts[0]["state"] == "used"


def test_customer_action_centre_exposes_linked_correction(customer_client, stub_api):
    data = lifecycle(status="PENDING_CLARIFICATION", milestone="")
    data["assessment"] = {"outcome": "CLARIFICATION", "reason": "Confirm cargo"}
    data["dispatch"] = {}
    data["tracking"] = {}
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": [data]}))

    response = customer_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Clarification required" in response.data
    assert b"Create correction" in response.data
    assert b"/orders/new?corrected_from=7" in response.data


def test_dispatch_ui_shows_ineligible_reason_but_only_selects_eligible(flask_client, stub_api):
    data = lifecycle(status="CONFIRMED_FOR_DISPATCH", milestone="")
    intelligence = {
        "order": data["order"],
        "order_id": 7,
        "origin_branch_id": 1,
        "origin_branch_name": "Central",
        "cargo_weight_kg": 100,
        "cargo_volume_m3": 4,
        "vehicles": [
            {
                "vehicle_id": 1,
                "plate_number": "OK-1",
                "capacity_volume": 10,
                "remaining_capacity_volume": 6,
                "status": "AVAILABLE",
                "branch_id": 1,
                "branch_name": "Central",
                "eligible": True,
                "reasons": [],
            },
            {
                "vehicle_id": 2,
                "plate_number": "NO-2",
                "capacity_volume": 2,
                "remaining_capacity_volume": 0,
                "status": "AVAILABLE",
                "branch_id": 1,
                "branch_name": "Central",
                "eligible": False,
                "reasons": ["Needs 4 m³; capacity is 2 m³"],
            },
        ],
        "drivers": [
            {
                "driver_id": 1,
                "full_name": "Driver One",
                "license_class": "C",
                "status": "AVAILABLE",
                "branch_id": 1,
                "branch_name": "Central",
                "eligible": True,
                "reasons": [],
            }
        ],
    }
    stub_api.queue("GET", "/api/v1/dispatches/resource-intelligence", success(intelligence))

    response = flask_client.get("/dispatch/7/assign")

    assert response.status_code == 200
    assert "Needs 4 m³; capacity is 2 m³".encode() in response.data
    assert b'name="vehicle_id" value="1"' in response.data
    assert b"OK-1" in response.data
    assert b'name="vehicle_id" value="2"' not in response.data


def test_tracking_page_renders_route_markers_and_invalid_state(flask_client, stub_api):
    data = lifecycle()
    data["tracking"]["tracking"] = {
        "tracking_id": 3,
        "stream_status": "LIVE",
        "points": [
            {
                "point_id": 1,
                "latitude": 10.7,
                "longitude": 106.6,
                "timestamp": "2026-07-20T01:00:00+00:00",
            },
            {
                "point_id": 2,
                "latitude": 999,
                "longitude": 106.7,
                "timestamp": "2026-07-20T02:00:00+00:00",
            },
            {
                "point_id": 3,
                "latitude": 10.8,
                "longitude": 106.8,
                "timestamp": "2026-07-20T03:00:00+00:00",
            },
        ],
    }
    stub_api.queue("GET", "/api/v1/order-lifecycles/7", success(data))

    response = flask_client.get("/tracking/7")

    assert response.status_code == 200
    assert b"FIRST POSITION" in response.data
    assert b"LATEST POSITION" in response.data
    assert b"1 invalid or out-of-service-area coordinate record was excluded" in response.data
    assert b"Picked up" in response.data
