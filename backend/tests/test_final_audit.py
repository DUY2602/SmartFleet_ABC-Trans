import pytest
from fastapi.testclient import TestClient

from backend.app.core.exceptions import BusinessError
from backend.app.main import app
from backend.app.schemas.order_schema import CustomerCreateRequest
from backend.app.services.order_service import (
    assess_order,
    complete_order,
    create_customer,
    list_branches,
)
from backend.tests.fakes.fake_supabase import FakeSupabase


def test_empty_insert_result_becomes_safe_database_error() -> None:
    client = FakeSupabase()
    client.table_response_overrides["profiles"] = []
    request = CustomerCreateRequest(
        name="Audit Customer",
        email="audit@example.vn",
        password="password",
        account_class="INDIVIDUAL",
        credit_limit=0,
    )

    with pytest.raises(BusinessError) as error:
        create_customer(client, request)

    assert error.value.status_code == 500
    assert error.value.error_code == "DATABASE_ERROR"


def test_malformed_supabase_response_becomes_safe_database_error() -> None:
    client = FakeSupabase()
    client.table_response_overrides["branches"] = "not-a-row-collection"

    with pytest.raises(BusinessError) as error:
        list_branches(client)

    assert error.value.status_code == 500
    assert error.value.error_code == "DATABASE_ERROR"
    assert "not-a-row-collection" not in error.value.message


def test_unexpected_assessment_rpc_result_becomes_database_error() -> None:
    client = FakeSupabase.seeded()
    order = client.add_order()
    client.rpc_response_overrides["record_order_assessment_and_update_status"] = {
        "unexpected": True
    }

    with pytest.raises(BusinessError) as error:
        assess_order(client, order["order_id"])

    assert error.value.error_code == "DATABASE_ERROR"


def test_completion_rpc_failure_becomes_safe_database_error() -> None:
    client = FakeSupabase.seeded()
    order = client.add_order(status="DISPATCHED")
    client.fail_rpc_names.add("complete_order_if_ready")

    with pytest.raises(BusinessError) as error:
        complete_order(client, order["order_id"])

    assert error.value.status_code == 500
    assert error.value.error_code == "DATABASE_ERROR"
    assert "simulated" not in error.value.message


def test_openapi_keeps_area_a1_response_schemas() -> None:
    schema = app.openapi()
    expected_operations = {
        ("/api/v1/customers", "post"),
        ("/api/v1/branches", "get"),
        ("/api/v1/orders", "post"),
        ("/api/v1/orders", "get"),
        ("/api/v1/orders/{order_id}", "get"),
        ("/api/v1/orders/{order_id}/assess", "post"),
        ("/api/v1/orders/{order_id}/assessment", "get"),
        ("/api/v1/orders/{order_id}/complete", "patch"),
    }

    for path, method in expected_operations:
        operation = schema["paths"][path][method]
        success_code = (
            "201"
            if method == "post"
            and path
            in {
                "/api/v1/customers",
                "/api/v1/orders",
            }
            else "200"
        )
        content = operation["responses"][success_code]["content"]
        assert "schema" in content["application/json"]


def test_cors_allows_only_configured_frontend_origin() -> None:
    client = TestClient(app)
    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://127.0.0.1:5000",
            "Access-Control-Request-Method": "GET",
        },
    )
    rejected = client.options(
        "/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5000"
    assert "access-control-allow-origin" not in rejected.headers
