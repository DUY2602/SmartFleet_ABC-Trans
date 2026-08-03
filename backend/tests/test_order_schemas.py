import pytest
from pydantic import ValidationError

from backend.app.schemas.order_schema import CustomerCreateRequest, OrderCreateRequest


def valid_order_payload() -> dict:
    return {
        "customer_id": 1,
        "origin_branch_id": 1,
        "search_criteria": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "weight_kg": 120,
            "volume_m3": 8.5,
            "service_type": "STANDARD",
        },
    }


def test_valid_order_request() -> None:
    request = OrderCreateRequest.model_validate(valid_order_payload())

    assert request.customer_id == 1
    assert request.search_criteria.volume_m3 == 8.5


def test_complete_route_coordinates_are_accepted() -> None:
    payload = valid_order_payload()
    payload["search_criteria"].update(
        {
            "pickup_latitude": 10.7769,
            "pickup_longitude": 106.7009,
            "dropoff_latitude": 10.8231,
            "dropoff_longitude": 106.6297,
        }
    )

    criteria = OrderCreateRequest.model_validate(payload).search_criteria

    assert criteria.pickup_latitude == 10.7769
    assert criteria.dropoff_longitude == 106.6297


def test_partial_or_out_of_service_route_coordinates_are_rejected() -> None:
    partial = valid_order_payload()
    partial["search_criteria"]["pickup_latitude"] = 10.7769
    outside_vietnam = valid_order_payload()
    outside_vietnam["search_criteria"].update(
        {
            "pickup_latitude": 50,
            "pickup_longitude": 50,
            "dropoff_latitude": 10.8231,
            "dropoff_longitude": 106.6297,
        }
    )

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(partial)
    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(outside_vietnam)


def test_locations_are_trimmed_and_service_type_is_normalized() -> None:
    payload = valid_order_payload()
    payload["search_criteria"].update(
        {
            "pickup_location": "  District 1  ",
            "dropoff_location": "  Thu Duc  ",
            "service_type": " express ",
        }
    )

    criteria = OrderCreateRequest.model_validate(payload).search_criteria

    assert criteria.pickup_location == "District 1"
    assert criteria.dropoff_location == "Thu Duc"
    assert criteria.service_type == "EXPRESS"


def test_blank_service_type_is_allowed_as_missing() -> None:
    payload = valid_order_payload()
    payload["search_criteria"]["service_type"] = "   "

    request = OrderCreateRequest.model_validate(payload)

    assert request.search_criteria.service_type is None


def test_unsupported_service_type_is_rejected() -> None:
    payload = valid_order_payload()
    payload["search_criteria"]["service_type"] = "SAME_DAY"

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(payload)


@pytest.mark.parametrize("field", ["pickup_location", "dropoff_location"])
def test_blank_required_location_is_rejected(field: str) -> None:
    payload = valid_order_payload()
    payload["search_criteria"][field] = "   "

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(payload)


@pytest.mark.parametrize("value", [0, -0.01])
def test_non_positive_weight_is_rejected(value: float) -> None:
    payload = valid_order_payload()
    payload["search_criteria"]["weight_kg"] = value

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(payload)


@pytest.mark.parametrize("value", [0, -0.01])
def test_non_positive_volume_is_rejected(value: float) -> None:
    payload = valid_order_payload()
    payload["search_criteria"]["volume_m3"] = value

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [("customer_id", 0), ("customer_id", -1), ("origin_branch_id", 0), ("origin_branch_id", -1)],
)
def test_non_positive_ids_are_rejected(field: str, value: int) -> None:
    payload = valid_order_payload()
    payload[field] = value

    with pytest.raises(ValidationError):
        OrderCreateRequest.model_validate(payload)


def test_negative_credit_limit_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CustomerCreateRequest(
            name="Customer",
            email="test@example.vn",
            password="password",
            account_class="B2B",
            credit_limit=-1,
        )


def test_customer_name_is_trimmed() -> None:
    request = CustomerCreateRequest(
        name="  Example Customer  ",
        email="test@example.vn",
        password="password",
        account_class="INDIVIDUAL",
        credit_limit=0,
    )

    assert request.name == "Example Customer"


def test_blank_customer_name_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CustomerCreateRequest(
            name="   ",
            email="test@example.vn",
            password="password",
            account_class="INDIVIDUAL",
            credit_limit=0,
        )
