import pytest

from backend.app.core.enums import AssessmentOutcome, OrderStatus
from backend.app.core.exceptions import BusinessError
from backend.app.schemas.order_schema import OrderCreateRequest
from backend.app.services.order_service import assess_order, create_order
from backend.tests.fakes.fake_supabase import FakeSupabase


def order_request(service_type: str | None = "STANDARD", volume: float = 8) -> OrderCreateRequest:
    return OrderCreateRequest.model_validate(
        {
            "customer_id": 1,
            "origin_branch_id": 1,
            "search_criteria": {
                "pickup_location": "  District 1  ",
                "dropoff_location": "  Thu Duc  ",
                "weight_kg": 100,
                "volume_m3": volume,
                "service_type": service_type,
            },
        }
    )


def test_create_order_stores_normalized_snapshot(fake_supabase: FakeSupabase) -> None:
    order = create_order(fake_supabase, order_request(service_type="express"))

    assert order.status == OrderStatus.PENDING_APPROVAL
    assert order.search_criteria_snapshot["pickup_location"] == "District 1"
    assert order.search_criteria_snapshot["dropoff_location"] == "Thu Duc"
    assert order.search_criteria_snapshot["service_type"] == "EXPRESS"
    assert order.pickup_location_extracted == "District 1"


def test_missing_service_type_requires_clarification(fake_supabase: FakeSupabase) -> None:
    order = create_order(fake_supabase, order_request(service_type=None))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, resulting_status = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.CLARIFICATION
    assert assessment.reason == "Service type requires clarification"
    assert resulting_status == OrderStatus.PENDING_CLARIFICATION
    assert fake_supabase.find("orders", "order_id", order.order_id)["status"] == resulting_status


def _update_order_status(fake_supabase: FakeSupabase, order_id: int, status: str) -> None:
    for row in fake_supabase.tables["orders"]:
        if row["order_id"] == order_id:
            row["status"] = status
            return


@pytest.mark.parametrize("capacity", [9, 8])
def test_sufficient_or_equal_capacity_approves(
    fake_supabase: FakeSupabase, capacity: float
) -> None:
    fake_supabase.tables["vehicles"] = [fake_supabase.vehicle(1, 1, capacity, "AVAILABLE")]
    order = create_order(fake_supabase, order_request(volume=8))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, resulting_status = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.APPROVED
    assert assessment.reason is None
    assert resulting_status == OrderStatus.APPROVED_PENDING_PAYMENT


def test_requested_volume_above_capacity_is_rejected(fake_supabase: FakeSupabase) -> None:
    order = create_order(fake_supabase, order_request(volume=31))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, resulting_status = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.REJECTED
    assert assessment.reason == "Insufficient vehicle capacity"
    assert resulting_status == OrderStatus.REJECTED


def test_no_available_vehicles_is_rejected(fake_supabase: FakeSupabase) -> None:
    fake_supabase.tables["vehicles"] = []
    order = create_order(fake_supabase, order_request(volume=1))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, resulting_status = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.REJECTED
    assert resulting_status == OrderStatus.REJECTED


def test_vehicles_at_other_branches_are_ignored(fake_supabase: FakeSupabase) -> None:
    fake_supabase.tables["vehicles"] = [fake_supabase.vehicle(1, 2, 100, "AVAILABLE")]
    order = create_order(fake_supabase, order_request(volume=1))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, _ = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.REJECTED


def test_unavailable_vehicle_capacity_is_ignored(fake_supabase: FakeSupabase) -> None:
    fake_supabase.tables["vehicles"] = [
        fake_supabase.vehicle(1, 1, 1, "AVAILABLE"),
        fake_supabase.vehicle(2, 1, 100, "IN_USE"),
        fake_supabase.vehicle(3, 1, 100, "MAINTENANCE"),
    ]
    order = create_order(fake_supabase, order_request(volume=2))
    _update_order_status(fake_supabase, order.order_id, OrderStatus.PENDING_APPROVAL)

    assessment, _ = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.REJECTED


def test_assessment_requires_one_vehicle_with_enough_capacity(
    fake_supabase: FakeSupabase,
) -> None:
    fake_supabase.tables["vehicles"] = [
        fake_supabase.vehicle(1, 1, 6, "AVAILABLE"),
        fake_supabase.vehicle(2, 1, 6, "AVAILABLE"),
    ]
    order = create_order(fake_supabase, order_request(volume=10))

    assessment, resulting_status = assess_order(fake_supabase, order.order_id)

    assert assessment.outcome == AssessmentOutcome.REJECTED
    assert resulting_status == OrderStatus.REJECTED


def test_assessing_missing_order_returns_stable_error(fake_supabase: FakeSupabase) -> None:
    with pytest.raises(BusinessError) as error:
        assess_order(fake_supabase, 999)

    assert error.value.status_code == 404
    assert error.value.error_code == "ORDER_NOT_FOUND"


@pytest.mark.parametrize(
    "order_status",
    [
        "APPROVED_PENDING_PAYMENT",
        "CONFIRMED_FOR_DISPATCH",
        "DISPATCHED",
        "COMPLETED",
        "REJECTED",
    ],
)
def test_final_order_states_are_not_assessable(
    fake_supabase: FakeSupabase, order_status: str
) -> None:
    order = fake_supabase.add_order(status=order_status)

    with pytest.raises(BusinessError) as error:
        assess_order(fake_supabase, order["order_id"])

    assert error.value.status_code == 409
    assert error.value.error_code == "ORDER_NOT_ASSESSABLE"


def test_pending_clarification_can_be_reassessed(fake_supabase: FakeSupabase) -> None:
    order = fake_supabase.add_order(service_type=None)
    first_assessment, _ = assess_order(fake_supabase, order["order_id"])
    order["search_criteria_snapshot"]["service_type"] = "STANDARD"

    second_assessment, resulting_status = assess_order(fake_supabase, order["order_id"])

    assert second_assessment.assessment_id == first_assessment.assessment_id
    assert second_assessment.outcome == AssessmentOutcome.APPROVED
    assert resulting_status == OrderStatus.APPROVED_PENDING_PAYMENT
    assert len(fake_supabase.tables["order_assessments"]) == 1


def test_assessment_rpc_failure_is_safe(fake_supabase: FakeSupabase) -> None:
    order = fake_supabase.add_order()
    fake_supabase.fail_rpc_names.add("record_order_assessment_and_update_status")

    with pytest.raises(BusinessError) as error:
        assess_order(fake_supabase, order["order_id"])

    assert error.value.status_code == 500
    assert error.value.error_code == "DATABASE_ERROR"
    assert "simulated" not in error.value.message
