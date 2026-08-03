from fastapi.testclient import TestClient

from backend.tests.fakes.fake_supabase import FakeSupabase


def add_order(
    fake: FakeSupabase,
    *,
    order_id: int = 90,
    customer_id: int = 1,
    status: str = "CONFIRMED_FOR_DISPATCH",
    volume: float = 8,
) -> dict:
    return fake.insert_row(
        "orders",
        {
            "order_id": order_id,
            "customer_id": customer_id,
            "origin_branch_id": 1,
            "status": status,
            "search_criteria_snapshot": {
                "pickup_location": "District 1",
                "dropoff_location": "Thu Duc",
                "weight_kg": 120,
                "volume_m3": volume,
                "service_type": "STANDARD",
                "goods_type": "OTHER",
            },
        },
    )


def test_lifecycle_aggregate_returns_connected_identifiers(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase)
    assessment = fake_supabase.insert_row(
        "order_assessments",
        {
            "order_id": 90,
            "outcome": "APPROVED",
            "reason": None,
            "estimated_price": 500,
        },
    )
    method = fake_supabase.insert_row(
        "payment_methods",
        {"order_id": 90, "method_type": "GATEWAY", "gateway_detail": {}, "postpaid_detail": None},
    )
    payment = fake_supabase.insert_row(
        "payments",
        {
            "order_id": 90,
            "method_id": method["method_id"],
            "amount": 500,
            "status": "PAID",
            "attempt_count": 1,
        },
    )
    fake_supabase.insert_row(
        "receipts",
        {"payment_id": payment["payment_id"], "receipt_reference": "RCP-90"},
    )
    assignment = fake_supabase.insert_row(
        "dispatch_assignments", {"order_id": 90, "vehicle_id": 1, "driver_id": 1}
    )
    shipment = fake_supabase.insert_row(
        "shipments",
        {
            "order_id": 90,
            "assignment_id": assignment["assignment_id"],
            "current_milestone": "IN_TRANSIT",
            "estimated_eta": None,
        },
    )
    tracking = fake_supabase.insert_row(
        "trackings", {"shipment_id": shipment["shipment_id"], "stream_status": "LIVE"}
    )
    fake_supabase.insert_row(
        "tracking_points",
        {"tracking_id": tracking["tracking_id"], "latitude": 10.77, "longitude": 106.69},
    )

    response = api_client.get("/api/v1/order-lifecycles/90")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["order"]["order_id"] == 90
    assert data["assessment"]["assessment_id"] == assessment["assessment_id"]
    assert data["payment"]["payment"]["payment_id"] == payment["payment_id"]
    assert data["dispatch"]["shipment"]["shipment_id"] == shipment["shipment_id"]
    assert len(data["tracking"]["tracking"]["points"]) == 1


def test_lifecycle_list_filters_customer_and_driver(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase, order_id=91, customer_id=1)
    add_order(fake_supabase, order_id=92, customer_id=2)
    assignment = fake_supabase.insert_row(
        "dispatch_assignments", {"order_id": 91, "vehicle_id": 1, "driver_id": 1}
    )
    fake_supabase.insert_row(
        "shipments",
        {
            "order_id": 91,
            "assignment_id": assignment["assignment_id"],
            "current_milestone": "PICKED_UP",
            "estimated_eta": None,
        },
    )

    customer = api_client.get("/api/v1/order-lifecycles", params={"customer_id": 2})
    driver = api_client.get("/api/v1/order-lifecycles", params={"driver_id": 1})

    assert [item["order"]["order_id"] for item in customer.json()["data"]["lifecycles"]] == [92]
    assert [item["order"]["order_id"] for item in driver.json()["data"]["lifecycles"]] == [91]


def test_lifecycle_surfaces_cross_order_active_resource_conflict(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase, order_id=94, customer_id=1, status="DISPATCHED")
    add_order(fake_supabase, order_id=95, customer_id=2, status="DISPATCHED")
    first = fake_supabase.insert_row(
        "dispatch_assignments", {"order_id": 94, "vehicle_id": 1, "driver_id": 1}
    )
    second = fake_supabase.insert_row(
        "dispatch_assignments", {"order_id": 95, "vehicle_id": 2, "driver_id": 1}
    )
    fake_supabase.add_shipment(
        order_id=94, assignment_id=first["assignment_id"], milestone="IN_TRANSIT"
    )
    fake_supabase.add_shipment(
        order_id=95, assignment_id=second["assignment_id"], milestone="PICKED_UP"
    )

    response = api_client.get("/api/v1/order-lifecycles/94")

    assert response.status_code == 200
    conflicts = response.json()["data"]["dispatch"]["resource_conflicts"]
    assert conflicts == ["Driver is also reserved by ORD-95"]


def test_lifecycle_database_failure_is_friendly(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase)
    fake_supabase.fail_tables.add("payments")

    response = api_client.get("/api/v1/order-lifecycles/90")

    assert response.status_code == 500
    assert "simulated failure" not in response.text
    assert response.json()["error_code"] == "DATABASE_ERROR"


def test_dispatch_resource_intelligence_explains_eligibility(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase, volume=8)

    response = api_client.get("/api/v1/dispatches/resource-intelligence", params={"order_id": 90})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["cargo_weight_kg"] == "120"
    assert data["cargo_volume_m3"] == "8"
    assert next(v for v in data["vehicles"] if v["vehicle_id"] == 1)["eligible"] is True
    in_use = next(v for v in data["vehicles"] if v["vehicle_id"] == 3)
    assert in_use["eligible"] is False
    assert "Status is In Use" in in_use["reasons"]
    wrong_branch = next(d for d in data["drivers"] if d["driver_id"] == 5)
    assert "Assigned to a different branch" in wrong_branch["reasons"]


def test_corrected_request_persists_non_destructive_trace(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase, order_id=93, status="PENDING_CLARIFICATION")
    payload = {
        "customer_id": 1,
        "origin_branch_id": 1,
        "search_criteria": {
            "pickup_location": "District 1 corrected",
            "dropoff_location": "Thu Duc",
            "weight_kg": 100,
            "volume_m3": 4,
            "service_type": "STANDARD",
            "goods_type": "OTHER",
            "corrected_from_order_id": 93,
        },
    }

    response = api_client.post("/api/v1/orders", json=payload)

    assert response.status_code == 201
    assert response.json()["data"]["search_criteria_snapshot"]["corrected_from_order_id"] == 93
    assert (
        next(row for row in fake_supabase.tables["orders"] if row["order_id"] == 93)["status"]
        == "PENDING_CLARIFICATION"
    )


def test_correction_trace_rejects_wrong_customer_or_state(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    add_order(fake_supabase, order_id=94, customer_id=2, status="PENDING_CLARIFICATION")
    add_order(fake_supabase, order_id=95, customer_id=1, status="APPROVED_PENDING_PAYMENT")
    base = {
        "customer_id": 1,
        "origin_branch_id": 1,
        "search_criteria": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "weight_kg": 100,
            "volume_m3": 4,
            "service_type": "STANDARD",
            "goods_type": "OTHER",
        },
    }
    base["search_criteria"]["corrected_from_order_id"] = 94
    wrong_customer = api_client.post("/api/v1/orders", json=base)
    base["search_criteria"]["corrected_from_order_id"] = 95
    wrong_state = api_client.post("/api/v1/orders", json=base)

    assert wrong_customer.status_code == 403
    assert wrong_state.status_code == 409
