import shutil
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.core.supabase_client import get_supabase_client
from backend.app.main import app as fastapi_app
from backend.tests.fakes.fake_supabase import FakeSupabase
from frontend import create_app
from frontend.api_client import ApiResult


class FastApiAdapter:
    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.calls: list[dict[str, Any]] = []

    def get(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        return self._request("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._request("POST", path, json=json)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> ApiResult:
        return self._request("PATCH", path, json=json)

    def _request(self, method: str, path: str, **kwargs: Any) -> ApiResult:
        self.calls.append({"method": method, "path": path, **kwargs})
        response = self.client.request(method, path, **kwargs)
        payload = response.json()
        return ApiResult(
            success=payload.get("status") == "success" and response.is_success,
            status_code=response.status_code,
            data=payload.get("data"),
            message=payload.get("message", "The service returned an invalid response."),
            error_code=payload.get("error_code"),
        )


@pytest.fixture
def integrated_ui():
    database = FakeSupabase.seeded()
    upload_dir = Path(__file__).parents[2] / "instance" / "test-pod-uploads" / uuid4().hex
    fastapi_app.dependency_overrides[get_supabase_client] = lambda: database
    with TestClient(fastapi_app) as api_client:
        adapter = FastApiAdapter(api_client)
        flask_app = create_app(
            {
                "TESTING": True,
                "APP_ENV": "testing",
                "SECRET_KEY": "ui-integration-key",
                "CSRF_ENABLED": False,
                "API_CLIENT": adapter,
                "POD_UPLOAD_DIR": str(upload_dir),
            }
        )
        yield flask_app.test_client(), database, adapter
    fastapi_app.dependency_overrides.pop(get_supabase_client, None)
    shutil.rmtree(upload_dir, ignore_errors=True)


def login_as(client, *, user_id, name, role, driver_id=None):
    with client.session_transaction() as browser_session:
        browser_session.clear()
        browser_session.update(
            {
                "user_id": user_id,
                "user_name": name,
                "user_role": role,
            }
        )
        if driver_id is not None:
            browser_session["driver_id"] = driver_id


def create_order_through_ui(client):
    login_as(client, user_id=1, name="Nguyen Minh Anh", role="customer")
    response = client.post(
        "/orders/new",
        data={
            "customer_id": "1",
            "origin_branch_id": "1",
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "weight_kg": "500",
            "volume_m3": "8",
            "service_type": "STANDARD",
            "goods_type": "OTHER",
        },
    )
    assert response.status_code == 302
    return int(response.headers["Location"].split("/")[-2])


def assess_through_ui(client, order_id):
    login_as(client, user_id=100, name="System Admin", role="admin")
    response = client.post(f"/orders/{order_id}/assess")
    assert response.status_code == 302


def test_ui_cod_dispatch_tracking_pod_and_completion_flow(integrated_ui):
    client, database, _ = integrated_ui
    order_id = create_order_through_ui(client)
    assess_through_ui(client, order_id)
    assert database.find("orders", "order_id", order_id)["status"] == "APPROVED_PENDING_PAYMENT"

    login_as(client, user_id=1, name="Nguyen Minh Anh", role="customer")
    setup = client.post(
        f"/payments/{order_id}/setup",
        data={"method_type": "COD"},
    )
    assert setup.status_code == 302
    payment = client.post(
        f"/payments/{order_id}/process",
        data={"amount": "512000"},
    )
    assert payment.status_code == 302
    assert database.find("payments", "order_id", order_id)["status"] == "PENDING"
    assert database.find("orders", "order_id", order_id)["status"] == "CONFIRMED_FOR_DISPATCH"

    login_as(client, user_id=100, name="System Admin", role="admin")
    assigned = client.post(
        f"/dispatch/{order_id}/assign",
        data={"vehicle_id": "1", "driver_id": "1"},
    )
    assert assigned.status_code == 302
    shipment = database.find("shipments", "order_id", order_id)
    assert shipment is not None
    shipment_id = shipment["shipment_id"]
    assert database.find("orders", "order_id", order_id)["status"] == "DISPATCHED"

    login_as(
        client,
        user_id=1,
        name="Tran Van A",
        role="driver",
        driver_id=1,
    )
    started = client.post(f"/tracking/{order_id}", data={"action": "create_tracking"})
    assert started.status_code == 302
    tracking = database.find("trackings", "shipment_id", shipment_id)
    point = client.post(
        f"/tracking/{order_id}",
        data={"action": "add_point", "latitude": "10.8231", "longitude": "106.6297"},
    )
    assert point.status_code == 302
    assert database.find("tracking_points", "tracking_id", tracking["tracking_id"]) is not None

    in_transit = client.post(
        f"/tracking/{order_id}",
        data={"action": "update_milestone", "milestone": "IN_TRANSIT"},
    )
    delivered = client.post(
        f"/tracking/{order_id}",
        data={"action": "update_milestone", "milestone": "DELIVERED"},
    )
    assert in_transit.status_code == 302
    assert delivered.status_code == 302
    assert (
        database.find("shipments", "shipment_id", shipment_id)["current_milestone"] == "DELIVERED"
    )

    pod = client.post(
        f"/tracking/{order_id}/pod",
        data={
            "recipient_signature": "Nguyen Van A",
            "photo_evidence": (
                BytesIO(b"\x89PNG\r\n\x1a\nproof-of-delivery"),
                "handover.png",
            ),
        },
        content_type="multipart/form-data",
    )
    assert pod.status_code == 302
    assert database.find("proof_of_deliveries", "shipment_id", shipment_id) is not None
    assert database.find("orders", "order_id", order_id)["status"] == "DISPATCHED"

    cod = client.post(f"/payments/{order_id}/confirm-cod")
    assert cod.status_code == 302
    assert database.find("payments", "order_id", order_id)["status"] == "PAID"
    assert database.find("orders", "order_id", order_id)["status"] == "COMPLETED"
    assert database.find("vehicles", "vehicle_id", 1)["status"] == "AVAILABLE"
    assert database.find("drivers", "driver_id", 1)["status"] == "AVAILABLE"


def test_ui_gateway_success_and_three_failure_limit(integrated_ui):
    client, database, _ = integrated_ui
    paid_order_id = create_order_through_ui(client)
    assess_through_ui(client, paid_order_id)
    login_as(client, user_id=1, name="Nguyen Minh Anh", role="customer")
    client.post(
        f"/payments/{paid_order_id}/setup",
        data={"method_type": "GATEWAY"},
    )
    paid = client.post(
        f"/payments/{paid_order_id}/process",
        data={"amount": "512000"},
    )
    assert paid.status_code == 302
    assert database.find("payments", "order_id", paid_order_id)["status"] == "PAID"
    assert database.find("orders", "order_id", paid_order_id)["status"] == (
        "CONFIRMED_FOR_DISPATCH"
    )

    failed_order_id = create_order_through_ui(client)
    assess_through_ui(client, failed_order_id)
    login_as(client, user_id=1, name="Nguyen Minh Anh", role="customer")
    client.post(
        f"/payments/{failed_order_id}/setup",
        data={"method_type": "GATEWAY"},
    )
    for expected_attempt in range(1, 4):
        failed = client.post(
            f"/payments/{failed_order_id}/process",
            data={"amount": "512000", "simulate_failure": "yes"},
        )
        assert failed.status_code == 302
        assert database.find("payments", "order_id", failed_order_id)["attempt_count"] == (
            expected_attempt
        )

    assert database.find("orders", "order_id", failed_order_id)["status"] == "REJECTED"
    terminal_page = client.get(f"/payments/{failed_order_id}/process")
    assert terminal_page.status_code == 200
    assert b"Three gateway attempts have failed" in terminal_page.data
    calls_before = len(database.tables["payments"])
    blocked = client.post(
        f"/payments/{failed_order_id}/process",
        data={"amount": "512000"},
    )
    assert blocked.status_code == 302
    assert len(database.tables["payments"]) == calls_before


def test_ui_ownership_guards_stop_cross_customer_aggregate_reads(integrated_ui):
    client, database, adapter = integrated_ui
    order = database.add_order(order_id=44, customer_id=1, status="DISPATCHED")
    login_as(client, user_id=2, name="Tran Gia Bao", role="customer")

    tracking = client.get(f"/tracking/{order['order_id']}")
    payment = client.get(f"/payments/{order['order_id']}/setup")
    detail = client.get(f"/orders/{order['order_id']}/detail")

    assert tracking.status_code == 403
    assert payment.status_code == 403
    assert detail.status_code == 403
    forbidden_paths = [call["path"] for call in adapter.calls]
    assert f"/api/v1/orders/{order['order_id']}/tracking" not in forbidden_paths
    assert f"/api/v1/orders/{order['order_id']}/payment" not in forbidden_paths
