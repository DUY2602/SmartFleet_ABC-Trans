from typing import Any

import pytest

from frontend.api_client import ApiResult
from frontend.location_service import AddressSuggestion, ResolvedLocation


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
        "estimated_price": None,
        "created_at": "2026-07-22T08:01:00+00:00",
    }


def lifecycle_data(order: dict[str, Any], assessment: dict[str, Any] | None = None):
    return {
        "order": order,
        "assessment": assessment,
        "payment": {"method": None, "payment": None, "receipt": None},
        "dispatch": {"assignment": None, "vehicle": None, "driver": None, "shipment": None},
        "tracking": {"shipment": None, "tracking": None, "pod": None},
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
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.get("/orders/new")

    assert response.status_code == 200
    assert b"Ho Chi Minh Central" in response.data
    assert b"Nguyen Minh Anh" in response.data
    assert b"Mekong Foods Distribution" in response.data


def test_query_customer_id_preselects_option(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.get("/orders/new?customer_id=4")

    assert b"Mekong Foods Distribution" in response.data
    assert b'value="4"' in response.data
    assert b"selected" in response.data


def test_branch_backend_failure_disables_form(flask_client, stub_api, customers_result) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/branches",
        failure(None, "BACKEND_UNAVAILABLE", "The backend service is unavailable."),
    )
    stub_api.queue("GET", "/api/v1/customers", customers_result)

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


def test_order_form_sends_planned_route_coordinates(flask_client, stub_api) -> None:
    form = valid_order_form()
    form.update(
        {
            "pickup_latitude": "10.776900",
            "pickup_longitude": "106.700900",
            "dropoff_latitude": "10.823100",
            "dropoff_longitude": "106.629700",
        }
    )
    stub_api.queue("POST", "/api/v1/orders", success(order_data(order_id=9), 201))

    response = flask_client.post("/orders/new", data=form)

    assert response.status_code == 302
    criteria = stub_api.calls[0]["json"]["search_criteria"]
    assert criteria["pickup_latitude"] == 10.7769
    assert criteria["dropoff_longitude"] == 106.6297


def test_clarification_choice_sends_null_service_type(flask_client, stub_api) -> None:
    form = valid_order_form()
    form["service_type"] = ""
    stub_api.queue("POST", "/api/v1/orders", success(order_data(), 201))

    flask_client.post("/orders/new", data=form)

    assert stub_api.calls[0]["json"]["search_criteria"]["service_type"] is None


def test_invalid_numeric_form_does_not_crash_and_preserves_value(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    form = valid_order_form()
    form["volume_m3"] = "not-a-number"
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.post("/orders/new", data=form)

    assert response.status_code == 422
    assert b"Enter a valid number" in response.data
    assert b"not-a-number" in response.data


def test_backend_validation_preserves_fields(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    details = [{"loc": ["body", "search_criteria", "pickup_location"], "msg": "Must not be blank"}]
    stub_api.queue(
        "POST",
        "/api/v1/orders",
        failure(422, "VALIDATION_ERROR", "Validation failed", details),
    )
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)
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
    flask_client, stub_api, branches_result, customers_result, code: str, message: str
) -> None:
    stub_api.queue("POST", "/api/v1/orders", failure(404, code, message))
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.post("/orders/new", data=valid_order_form())

    assert response.status_code == 404
    assert message.encode() in response.data
    assert code.encode() not in response.data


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
    assert response.headers["Location"].endswith("/orders/1/detail")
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
    assert b"Order is not assessable" in response.data
    assert b"ORDER_NOT_ASSESSABLE" not in response.data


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
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/1",
        success(lifecycle_data(order_data(status=status), assessment_data(outcome, reason))),
    )

    response = flask_client.get("/orders/1/assessment")

    assert response.status_code == 200
    assert expected in response.data


def test_missing_assessment_shows_post_action(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/1",
        success(lifecycle_data(order_data())),
    )

    response = flask_client.get("/orders/1/assessment")

    assert response.status_code == 200
    assert b"This order has not been assessed" in response.data
    assert b'action="/orders/1/assess"' in response.data


def test_recent_orders_displays_rows(flask_client, stub_api, customers_result) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": [order_data()]}))
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.get("/orders")

    assert response.status_code == 200
    assert b"District 1" in response.data
    assert b"Pending assessment" in response.data


def test_recent_orders_empty_state(flask_client, stub_api, customers_result) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))
    stub_api.queue("GET", "/api/v1/customers", customers_result)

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
    flask_client, stub_api, customers_result, query: str, expected_params: dict[str, Any]
) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    flask_client.get(f"/orders?{query}")

    assert stub_api.calls[0]["params"] == expected_params


def test_backend_unavailable_does_not_expose_exception_text(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue(
        "POST",
        "/api/v1/orders",
        failure(None, "BACKEND_UNAVAILABLE", "The backend service is currently unavailable."),
    )
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.post("/orders/new", data=valid_order_form())

    assert response.status_code == 503
    assert b"private host detail" not in response.data
    assert b"backend service is currently unavailable" in response.data
    assert b"BACKEND_UNAVAILABLE" not in response.data


def test_order_form_has_accessible_labels_and_works_without_javascript(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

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
    assert b'data-address-suggest-url="/orders/address-suggestions"' in response.data
    assert b"GDK_KEY" not in response.data


def test_address_lookup_returns_full_safe_suggestions(flask_app, flask_client) -> None:
    class StubGeocoder:
        def suggest(self, query):
            assert query == "123 Nguyễn Huệ"
            return [
                AddressSuggestion(
                    place_id="place-1",
                    label="123 Nguyễn Huệ, Quận 1, Hồ Chí Minh, Việt Nam",
                    primary_text="123 Nguyễn Huệ",
                    secondary_text="Quận 1, Hồ Chí Minh, Việt Nam",
                )
            ]

    flask_app.extensions["gogoduk_order_geocoder"] = StubGeocoder()

    response = flask_client.get("/orders/address-suggestions?q=123%20Nguy%E1%BB%85n%20Hu%E1%BB%87")

    assert response.status_code == 200
    assert response.json["suggestions"][0]["place_id"] == "place-1"
    assert response.json["suggestions"][0]["label"].endswith("Việt Nam")


def test_address_lookup_resolves_selection_to_canonical_full_address(
    flask_app, flask_client
) -> None:
    class StubGeocoder:
        def resolve_place(self, place_id, *, fallback_address):
            assert place_id == "place-1"
            assert fallback_address == "123 Nguyễn Huệ"
            return ResolvedLocation(
                10.7736,
                106.7032,
                "123 Nguyễn Huệ, Phường Bến Nghé, Quận 1, Hồ Chí Minh, Việt Nam",
            )

    flask_app.extensions["gogoduk_order_geocoder"] = StubGeocoder()

    response = flask_client.get(
        "/orders/address-resolve?place_id=place-1&fallback=123%20Nguy%E1%BB%85n%20Hu%E1%BB%87"
    )

    assert response.status_code == 200
    assert response.json["location"]["address"].endswith("Việt Nam")
    assert response.json["location"]["latitude"] == 10.7736


def test_admin_can_close_delivered_paid_order(flask_client, stub_api) -> None:
    stub_api.queue(
        "PATCH",
        "/api/v1/orders/1/complete",
        success(order_data(status="COMPLETED")),
    )

    response = flask_client.post("/orders/1/complete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/1/detail")
    assert stub_api.calls[0]["method"] == "PATCH"


def test_customer_cannot_close_order(customer_client, stub_api) -> None:
    response = customer_client.post("/orders/1/complete")

    assert response.status_code == 403
    assert stub_api.calls == []


def test_delivered_paid_order_detail_exposes_close_action(flask_client, stub_api) -> None:
    lifecycle = lifecycle_data(order_data(status="DISPATCHED"))
    shipment = {"shipment_id": 1, "current_milestone": "DELIVERED"}
    lifecycle["payment"]["payment"] = {
        "payment_id": 1,
        "status": "PAID",
        "amount": 125.0,
        "attempt_count": 1,
    }
    lifecycle["dispatch"]["shipment"] = shipment
    lifecycle["tracking"]["shipment"] = shipment
    stub_api.queue("GET", "/api/v1/order-lifecycles/1", success(lifecycle))

    response = flask_client.get("/orders/1/detail")

    assert response.status_code == 200
    assert b"Close this delivery" in response.data
    assert b'action="/orders/1/complete"' in response.data


def test_recent_orders_never_exposes_complete_action(
    flask_client, stub_api, customers_result
) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        success({"orders": [order_data(status="APPROVED_PENDING_PAYMENT")]}),
    )
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.get("/orders")

    assert b"/complete" not in response.data


def test_admin_can_open_prefilled_edit_form(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))
    stub_api.queue("GET", "/api/v1/branches", branches_result)
    stub_api.queue("GET", "/api/v1/customers", customers_result)

    response = flask_client.get("/orders/1/edit")

    assert response.status_code == 200
    assert b"Edit order ORD-1" in response.data
    assert b'value="District 1"' in response.data
    assert b"Save changes" in response.data


def test_admin_edit_submits_patch_and_redirects(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))
    stub_api.queue("PATCH", "/api/v1/orders/1", success(order_data()))
    form = valid_order_form()
    form["goods_type"] = "ELECTRONICS"
    form.update(
        {
            "original_pickup_location": "Old pickup",
            "original_dropoff_location": form["dropoff_location"],
            "pickup_latitude": "10.77",
            "pickup_longitude": "106.70",
            "dropoff_latitude": "10.82",
            "dropoff_longitude": "106.62",
        }
    )

    response = flask_client.post("/orders/1/edit", data=form)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/1/detail")
    patch_call = stub_api.calls[1]
    assert patch_call["method"] == "PATCH"
    assert patch_call["json"]["search_criteria"]["goods_type"] == "ELECTRONICS"
    assert "pickup_latitude" not in patch_call["json"]["search_criteria"]


def test_locked_order_cannot_open_edit_form(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/orders/1",
        success(order_data(status="APPROVED_PENDING_PAYMENT")),
    )

    response = flask_client.get("/orders/1/edit")

    assert response.status_code == 409
    assert b"Only orders awaiting assessment can be changed" in response.data


def test_customer_cannot_edit_or_delete_order(customer_client, stub_api) -> None:
    assert customer_client.get("/orders/1/edit").status_code == 403
    assert customer_client.get("/orders/1/delete").status_code == 403
    assert stub_api.calls == []


def test_admin_delete_confirmation_names_the_order(
    flask_client, stub_api, branches_result, customers_result
) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))
    stub_api.queue("GET", "/api/v1/customers", customers_result)
    stub_api.queue("GET", "/api/v1/branches", branches_result)

    response = flask_client.get("/orders/1/delete")

    assert response.status_code == 200
    assert b"Delete ORD-1?" in response.data
    assert b"This action cannot be undone" in response.data
    assert b"Delete pending order" in response.data


def test_admin_delete_calls_backend_and_returns_to_register(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders/1", success(order_data()))
    stub_api.queue(
        "DELETE",
        "/api/v1/orders/1",
        success({"order_id": 1, "deleted": True}),
    )

    response = flask_client.post("/orders/1/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders")
    assert stub_api.calls[1]["method"] == "DELETE"
