import pytest
from fastapi.testclient import TestClient

from backend.tests.fakes.fake_supabase import FakeSupabase


def valid_order_payload(
    *, customer_id: int = 1, branch_id: int = 1, volume: float = 8, service_type="STANDARD"
) -> dict:
    return {
        "customer_id": customer_id,
        "origin_branch_id": branch_id,
        "search_criteria": {
            "pickup_location": "  District 1, Ho Chi Minh City  ",
            "dropoff_location": "  Thu Duc City  ",
            "weight_kg": 120,
            "volume_m3": volume,
            "service_type": service_type,
        },
    }


def test_pending_order_can_be_updated(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.add_order(order_id=41, status="PENDING_APPROVAL")
    payload = valid_order_payload(customer_id=2, branch_id=2, volume=4, service_type="EXPRESS")
    payload["search_criteria"]["pickup_location"] = "Updated pickup"

    response = api_client.patch("/api/v1/orders/41", json=payload)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["customer_id"] == 2
    assert data["origin_branch_id"] == 2
    assert data["search_criteria_snapshot"]["pickup_location"] == "Updated pickup"
    assert data["status"] == "PENDING_APPROVAL"


def test_processed_order_cannot_be_updated(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.add_order(order_id=42, status="APPROVED_PENDING_PAYMENT")

    response = api_client.patch("/api/v1/orders/42", json=valid_order_payload())

    assert response.status_code == 409
    assert response.json()["error_code"] == "ORDER_NOT_EDITABLE"


def test_pending_order_can_be_deleted(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.add_order(order_id=43, status="PENDING_APPROVAL")

    response = api_client.delete("/api/v1/orders/43")

    assert response.status_code == 200
    assert response.json()["data"] == {"order_id": 43, "deleted": True}
    assert fake_supabase.find("orders", "order_id", 43) is None


def test_order_with_workflow_history_cannot_be_deleted(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.add_order(order_id=44, status="PENDING_APPROVAL")
    fake_supabase.tables["order_assessments"].append(
        {
            "assessment_id": 1,
            "order_id": 44,
            "outcome": "APPROVED",
            "reason": None,
            "estimated_price": 100,
            "created_at": fake_supabase.timestamp(),
        }
    )

    response = api_client.delete("/api/v1/orders/44")

    assert response.status_code == 409
    assert response.json()["error_code"] == "ORDER_HAS_WORKFLOW_RECORDS"
    assert fake_supabase.find("orders", "order_id", 44) is not None


def test_processed_order_cannot_be_deleted(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.add_order(order_id=45, status="REJECTED")

    response = api_client.delete("/api/v1/orders/45")

    assert response.status_code == 409
    assert response.json()["error_code"] == "ORDER_NOT_DELETABLE"


def test_customer_creation_returns_201_envelope(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    response = api_client.post(
        "/api/v1/customers",
        json={
            "name": "  Example Customer  ",
            "email": "test@example.vn",
            "password": "password",
            "account_class": "INDIVIDUAL",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "success"
    assert body["message"] == "Customer created successfully"
    assert body["error_code"] is None
    assert body["data"]["name"] == "Example Customer"
    assert body["data"]["credit_limit"] == 0
    assert len(fake_supabase.tables["profiles"]) == 6


def test_branch_list_is_sorted(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/branches")

    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "Branches retrieved successfully"
    assert [branch["branch_id"] for branch in body["data"]["branches"]] == [1, 2, 3]


def test_empty_branch_list_returns_empty_array(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    fake_supabase.tables["branches"] = []

    response = api_client.get("/api/v1/branches")

    assert response.status_code == 200
    assert response.json()["data"] == {"branches": []}


def test_valid_order_creation_persists_normalized_fields(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    response = api_client.post("/api/v1/orders", json=valid_order_payload(service_type="express"))

    assert response.status_code == 201
    body = response.json()
    assert body["message"] == "Order created successfully"
    assert body["data"]["status"] == "PENDING_APPROVAL"
    assert body["data"]["pickup_location_extracted"] == "District 1, Ho Chi Minh City"
    assert body["data"]["search_criteria_snapshot"] == {
        "pickup_location": "District 1, Ho Chi Minh City",
        "dropoff_location": "Thu Duc City",
        "weight_kg": 120.0,
        "volume_m3": 8.0,
        "service_type": "EXPRESS",
        "goods_type": None,
    }
    assert fake_supabase.tables["orders"][0]["status"] == "PENDING_APPROVAL"


@pytest.mark.parametrize(
    ("payload", "error_code"),
    [
        (valid_order_payload(customer_id=999), "CUSTOMER_NOT_FOUND"),
        (valid_order_payload(branch_id=999), "BRANCH_NOT_FOUND"),
    ],
)
def test_order_creation_checks_foreign_records(
    api_client: TestClient, payload: dict, error_code: str
) -> None:
    response = api_client.post("/api/v1/orders", json=payload)

    assert response.status_code == 404
    assert response.json()["error_code"] == error_code


def test_invalid_order_body_uses_validation_envelope(api_client: TestClient) -> None:
    response = api_client.post("/api/v1/orders", json=valid_order_payload(volume=0))

    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def test_get_existing_order(api_client: TestClient, fake_supabase: FakeSupabase) -> None:
    order = fake_supabase.add_order(order_id=10)

    response = api_client.get("/api/v1/orders/10")

    assert response.status_code == 200
    assert response.json()["message"] == "Order retrieved successfully"
    assert response.json()["data"]["order_id"] == order["order_id"]


def test_get_missing_order(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/orders/999")

    assert response.status_code == 404
    assert response.json()["error_code"] == "ORDER_NOT_FOUND"


def test_non_positive_path_order_id_is_validation_error(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/orders/0")

    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"


def seed_list_orders(fake_supabase: FakeSupabase) -> None:
    fake_supabase.add_order(order_id=1, customer_id=1, status="PENDING_APPROVAL", created_offset=1)
    fake_supabase.add_order(order_id=2, customer_id=2, status="REJECTED", created_offset=3)
    fake_supabase.add_order(order_id=3, customer_id=1, status="REJECTED", created_offset=3)


def test_list_orders_uses_stable_newest_first_ordering(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    seed_list_orders(fake_supabase)

    response = api_client.get("/api/v1/orders")

    assert response.status_code == 200
    assert [row["order_id"] for row in response.json()["data"]["orders"]] == [3, 2, 1]


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("customer_id=1", [3, 1]),
        ("status=REJECTED", [3, 2]),
        ("customer_id=1&status=REJECTED", [3]),
        ("customer_id=2&status=PENDING_APPROVAL", []),
    ],
)
def test_list_order_filters(
    api_client: TestClient,
    fake_supabase: FakeSupabase,
    query: str,
    expected_ids: list[int],
) -> None:
    seed_list_orders(fake_supabase)

    response = api_client.get(f"/api/v1/orders?{query}")

    assert response.status_code == 200
    assert [row["order_id"] for row in response.json()["data"]["orders"]] == expected_ids


@pytest.mark.parametrize(
    ("service_type", "volume", "outcome", "message", "resulting_status"),
    [
        ("STANDARD", 8, "APPROVED", "Order approved", "APPROVED_PENDING_PAYMENT"),
        ("STANDARD", 31, "REJECTED", "Order rejected", "REJECTED"),
        (None, 8, "CLARIFICATION", "Order requires clarification", "PENDING_CLARIFICATION"),
    ],
)
def test_assessment_api_outcomes(
    api_client: TestClient,
    fake_supabase: FakeSupabase,
    service_type: str | None,
    volume: float,
    outcome: str,
    message: str,
    resulting_status: str,
) -> None:
    order = fake_supabase.add_order(service_type=service_type, volume_m3=volume)

    response = api_client.post(f"/api/v1/orders/{order['order_id']}/assess")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["message"] == message
    assert body["data"]["outcome"] == outcome
    assert body["data"]["order_status_after"] == resulting_status


def test_get_existing_assessment(api_client: TestClient, fake_supabase: FakeSupabase) -> None:
    order = fake_supabase.add_order()
    api_client.post(f"/api/v1/orders/{order['order_id']}/assess")

    response = api_client.get(f"/api/v1/orders/{order['order_id']}/assessment")

    assert response.status_code == 200
    assert response.json()["message"] == "Assessment retrieved successfully"
    assert response.json()["data"]["outcome"] == "APPROVED"


def test_get_missing_assessment(api_client: TestClient, fake_supabase: FakeSupabase) -> None:
    order = fake_supabase.add_order()

    response = api_client.get(f"/api/v1/orders/{order['order_id']}/assessment")

    assert response.status_code == 404
    assert response.json()["error_code"] == "ASSESSMENT_NOT_FOUND"


def add_completion_records(
    fake_supabase: FakeSupabase,
    order_id: int,
    *,
    milestone: str | None,
    payment_status: str | None,
) -> None:
    if milestone is not None:
        fake_supabase.tables["shipments"].append(
            {"shipment_id": 1, "order_id": order_id, "current_milestone": milestone}
        )
    if payment_status is not None:
        fake_supabase.tables["payments"].append(
            {"payment_id": 1, "order_id": order_id, "status": payment_status}
        )


def test_delivered_and_paid_completes_order(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    order = fake_supabase.add_order(status="DISPATCHED")
    add_completion_records(
        fake_supabase,
        order["order_id"],
        milestone="DELIVERED",
        payment_status="PAID",
    )

    response = api_client.patch(f"/api/v1/orders/{order['order_id']}/complete")

    assert response.status_code == 200
    assert response.json()["message"] == "Order completed successfully"
    assert response.json()["data"] == {"order_id": order["order_id"], "status": "COMPLETED"}


@pytest.mark.parametrize(
    ("milestone", "payment_status"),
    [
        ("DELIVERED", "PENDING"),
        ("IN_TRANSIT", "PAID"),
        (None, "PAID"),
        ("DELIVERED", None),
    ],
)
def test_incomplete_delivery_or_payment_returns_409(
    api_client: TestClient,
    fake_supabase: FakeSupabase,
    milestone: str | None,
    payment_status: str | None,
) -> None:
    order = fake_supabase.add_order(status="DISPATCHED")
    add_completion_records(
        fake_supabase,
        order["order_id"],
        milestone=milestone,
        payment_status=payment_status,
    )

    response = api_client.patch(f"/api/v1/orders/{order['order_id']}/complete")

    assert response.status_code == 409
    body = response.json()
    assert body["error_code"] == "ORDER_NOT_READY_TO_COMPLETE"
    assert body["data"] is None
    assert "shipment_milestone" not in body
    assert "payment_status" not in body


def test_complete_missing_order_returns_404(api_client: TestClient) -> None:
    response = api_client.patch("/api/v1/orders/999/complete")

    assert response.status_code == 404
    assert response.json()["error_code"] == "ORDER_NOT_FOUND"


def test_already_completed_order_is_idempotent(
    api_client: TestClient, fake_supabase: FakeSupabase
) -> None:
    order = fake_supabase.add_order(status="COMPLETED")
    fake_supabase.fail_rpc_names.add("complete_order_if_ready")

    response = api_client.patch(f"/api/v1/orders/{order['order_id']}/complete")

    assert response.status_code == 200
    assert response.json()["data"] == {"order_id": order["order_id"], "status": "COMPLETED"}
