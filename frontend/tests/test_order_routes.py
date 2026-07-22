from typing import Any

import pytest

from frontend.api_client import ApiResult


def success(data: Any, status: int = 200, message: str = "OK") -> ApiResult:
    return ApiResult(True, status, data, message, None)


def failure(status: int | None, code: str, message: str, data: Any = None) -> ApiResult:
    return ApiResult(False, status, data, message, code)


def order_data(
    *,
    order_id: int = 1,
    status: str = "PENDING_APPROVAL",
    service_type: str | None = "STANDARD",
) -> dict[str, Any]:
    return {
        "order_id": order_id,
        "customer_id": 1,
        "origin_branch_id": 1,
        "status": status,
        "search_criteria_snapshot": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "weight_kg": 120,
            "volume_m3": 8.5,
            "service_type": service_type,
        },
        "pickup_location_extracted": "District 1",
        "created_at": "2026-07-22T08:00:00+00:00",
        "updated_at": "2026-07-22T08:00:00+00:00",
    }


def assessment_data(outcome: str, reason: str | None = None) -> dict[str, Any]:
    return {
        "assessment_id": 1,
        "order_id": 1,
        "outcome": outcome,
        "reason": reason,
        "created_at": "2026-07-22T08:01:00+00:00",
    }


def valid_order_form() -> dict[str, str]:
    return {
        "customer_id": "1",
        "origin_branch_id": "1",
        "pickup_location": "District 1",
        "dropoff_location": "Thu Duc",
        "weight_kg": "120",
        "volume_m3": "8.5",
        "service_type": "STANDARD",
    }


def test_new_order_page_loads_branches_and_seeded_customers(
    flask_client, stub_api, branches_result
) -> None:
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.get("/orders/new")

    assert response.status_code == 200
    assert b"Ho Chi Minh Central" in response.data
    assert b"Nguyen Minh Anh" in response.data
    assert b"Mekong Foods Distribution" in response.data


def test_session_customer_is_displayed(flask_client, stub_api, branches_result) -> None:
    with flask_client.session_transaction() as browser_session:
        browser_session["created_customers"] = [
            {"customer_id": 12, "name": "Session Customer", "account_class": "B2B"}
        ]
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.get("/orders/new?customer_id=12")

    assert b"Session Customer" in response.data
    assert b'value="12"' in response.data


def test_branch_backend_failure_disables_form(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/branches",
        failure(None, "BACKEND_UNAVAILABLE", "The backend service is unavailable."),
    )

    response = flask_client.get("/orders/new")

    assert response.status_code == 503
    assert b"Branches could not be loaded" in response.data
    assert b"Create order" in response.data
    assert b"disabled" in response.data


def test_valid_form_creates_order_and_uses_prg(flask_client, stub_api) -> None:
    stub_api.queue("POST", "/api/v1/orders", success(order_data(order_id=9), 201))

    response = flask_client.post("/orders/new", data=valid_order_form())

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/9/created")
    call = stub_api.calls[0]
    assert call["json"]["search_criteria"]["volume_m3"] == 8.5


def test_clarification_choice_sends_null_service_type(flask_client, stub_api) -> None:
    form = valid_order_form()
    form["service_type"] = ""
    stub_api.queue("POST", "/api/v1/orders", success(order_data(), 201))

    flask_client.post("/orders/new", data=form)

    assert stub_api.calls[0]["json"]["search_criteria"]["service_type"] is None


def test_invalid_numeric_form_does_not_crash_and_preserves_value(
    flask_client, stub_api, branches_result
) -> None:
    form = valid_order_form()
    form["volume_m3"] = "not-a-number"
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.post("/orders/new", data=form)

    assert response.status_code == 422
    assert b"Enter a valid number" in response.data
    assert b"not-a-number" in response.data


def test_backend_validation_preserves_fields(flask_client, stub_api, branches_result) -> None:
    details = [{"loc": ["body", "search_criteria", "pickup_location"], "msg": "Must not be blank"}]
    stub_api.queue(
        "POST",
        "/api/v1/orders",
        failure(422, "VALIDATION_ERROR", "Validation failed", details),
    )
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    form = valid_order_form()
    form["pickup_location"] = "Saved input"

    response = flask_client.post("/orders/new", data=form)

    assert response.status_code == 422
    assert b"Must not be blank" in response.data
    assert b"Saved input" in response.data


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("CUSTOMER_NOT_FOUND", "Customer not found"),
        ("BRANCH_NOT_FOUND", "Branch not found"),
    ],
)
def test_missing_reference_errors_are_displayed(
    flask_client, stub_api, branches_result, code: str, message: str
) -> None:
    stub_api.queue("POST", "/api/v1/orders", failure(404, code, message))
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.post("/orders/new", data=valid_order_form())

    assert response.status_code == 404
    assert message.encode() in response.data
    assert code.encode() in response.data


def test_created_page_has_post_assessment_action(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))

    response = flask_client.get("/orders/1/created")

    assert response.status_code == 200
    assert b'action="/orders/1/assess"' in response.data
    assert b'method="post"' in response.data


def test_assessment_post_calls_backend_and_redirects(flask_client, stub_api) -> None:
    stub_api.queue("POST", "/api/v1/orders/1/assess", success(assessment_data("APPROVED")))

    response = flask_client.post("/orders/1/assess")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/1/assessment")
    assert stub_api.calls[0]["path"] == "/api/v1/orders/1/assess"


def test_assessment_failure_is_rendered_safely(flask_client, stub_api) -> None:
    stub_api.queue(
        "POST",
        "/api/v1/orders/1/assess",
        failure(409, "ORDER_NOT_ASSESSABLE", "Order is not assessable"),
    )
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data(status="REJECTED")))

    response = flask_client.post("/orders/1/assess")

    assert response.status_code == 409
    assert b"ORDER_NOT_ASSESSABLE" in response.data


@pytest.mark.parametrize(
    ("outcome", "reason", "expected"),
    [
        ("APPROVED", None, b"Ready for payment"),
        ("REJECTED", "Insufficient vehicle capacity", b"Insufficient vehicle capacity"),
        ("CLARIFICATION", "Service type requires clarification", b"More information required"),
    ],
)
def test_assessment_result_presentations(
    flask_client, stub_api, outcome: str, reason: str | None, expected: bytes
) -> None:
    status = {
        "APPROVED": "APPROVED_PENDING_PAYMENT",
        "REJECTED": "REJECTED",
        "CLARIFICATION": "PENDING_CLARIFICATION",
    }[outcome]
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data(status=status)))
    stub_api.queue(
        "GET", "/api/v1/orders/1/assessment", success(assessment_data(outcome, reason))
    )

    response = flask_client.get("/orders/1/assessment")

    assert response.status_code == 200
    assert expected in response.data


def test_missing_assessment_shows_post_action(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/orders/1/assessment",
        failure(404, "ASSESSMENT_NOT_FOUND", "Assessment not found"),
    )

    response = flask_client.get("/orders/1/assessment")

    assert response.status_code == 200
    assert b"This order has not been assessed" in response.data
    assert b'action="/orders/1/assess"' in response.data


def test_recent_orders_displays_rows(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": [order_data()]}))

    response = flask_client.get("/orders")

    assert response.status_code == 200
    assert b"District 1" in response.data
    assert b"Pending assessment" in response.data


def test_recent_orders_empty_state(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    response = flask_client.get("/orders")

    assert b"No orders found" in response.data


@pytest.mark.parametrize(
    ("query", "expected_params"),
    [
        ("customer_id=3", {"customer_id": 3}),
        ("status=REJECTED", {"status": "REJECTED"}),
        ("customer_id=3&status=REJECTED", {"customer_id": 3, "status": "REJECTED"}),
    ],
)
def test_recent_order_filters_are_passed_to_backend(
    flask_client, stub_api, query: str, expected_params: dict[str, Any]
) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    flask_client.get(f"/orders?{query}")

    assert stub_api.calls[0]["params"] == expected_params


def test_new_customer_success_stores_minimal_session_choice(flask_client, stub_api) -> None:
    stub_api.queue(
        "POST",
        "/api/v1/customers",
        success(
            {
                "customer_id": 12,
                "name": "New Customer",
                "account_class": "B2B",
                "credit_limit": 1000,
                "created_at": "2026-07-22T00:00:00+00:00",
                "updated_at": "2026-07-22T00:00:00+00:00",
            },
            201,
        ),
    )

    response = flask_client.post(
        "/orders/customers/new",
        data={"name": "New Customer", "account_class": "B2B", "credit_limit": "1000"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/new?customer_id=12")
    with flask_client.session_transaction() as browser_session:
        assert browser_session["created_customers"] == [
            {"customer_id": 12, "name": "New Customer", "account_class": "B2B"}
        ]


def test_new_customer_validation_preserves_values(flask_client, stub_api) -> None:
    details = [{"loc": ["body", "name"], "msg": "Customer name must not be blank"}]
    stub_api.queue(
        "POST",
        "/api/v1/customers",
        failure(422, "VALIDATION_ERROR", "Validation failed", details),
    )

    response = flask_client.post(
        "/orders/customers/new",
        data={"name": "Original value", "account_class": "B2B", "credit_limit": "10"},
    )

    assert response.status_code == 422
    assert b"Original value" in response.data
    assert b"Customer name must not be blank" in response.data


def test_backend_unavailable_does_not_expose_exception_text(
    flask_client, stub_api, branches_result
) -> None:
    stub_api.queue(
        "POST",
        "/api/v1/orders",
        failure(None, "BACKEND_UNAVAILABLE", "The backend service is currently unavailable."),
    )
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.post("/orders/new", data=valid_order_form())

    assert response.status_code == 503
    assert b"private host detail" not in response.data
    assert b"BACKEND_UNAVAILABLE" in response.data


def test_order_form_has_accessible_labels_and_works_without_javascript(
    flask_client, stub_api, branches_result
) -> None:
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.get("/orders/new")

    for field_id in (
        "customer_id",
        "origin_branch_id",
        "pickup_location",
        "dropoff_location",
        "weight_kg",
        "volume_m3",
        "service_type",
    ):
        assert f'for="{field_id}"'.encode() in response.data
    assert b"Create order" in response.data


def test_recent_orders_never_exposes_complete_action(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        success({"orders": [order_data(status="APPROVED_PENDING_PAYMENT")]}),
    )

    response = flask_client.get("/orders")

    assert b"/complete" not in response.data
