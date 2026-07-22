from backend.app.core.enums import (
    AccountClass,
    AssessmentOutcome,
    DriverStatus,
    MethodType,
    OrderStatus,
    PaymentStatus,
    ReportType,
    ShipmentMilestone,
    TrackingStreamStatus,
    VehicleStatus,
)


def values(enum_type: type) -> set[str]:
    return {item.value for item in enum_type}


def test_shared_enum_values_match_contract() -> None:
    assert values(AccountClass) == {"INDIVIDUAL", "B2B"}
    assert values(OrderStatus) == {
        "PENDING_APPROVAL",
        "APPROVED_PENDING_PAYMENT",
        "CONFIRMED_FOR_DISPATCH",
        "DISPATCHED",
        "COMPLETED",
        "REJECTED",
        "PENDING_CLARIFICATION",
    }
    assert values(AssessmentOutcome) == {"APPROVED", "REJECTED", "CLARIFICATION"}
    assert values(VehicleStatus) == {"AVAILABLE", "IN_USE", "MAINTENANCE"}
    assert values(DriverStatus) == {"AVAILABLE", "ASSIGNED", "OFF_DUTY"}
    assert values(ShipmentMilestone) == {
        "PICKED_UP",
        "IN_TRANSIT",
        "DELIVERED",
        "DELIVERY_FAILED",
    }
    assert values(TrackingStreamStatus) == {"LIVE", "UNAVAILABLE"}
    assert values(MethodType) == {"GATEWAY", "COD", "POSTPAID"}
    assert values(PaymentStatus) == {"PENDING", "PAID", "FAILED"}
    assert values(ReportType) == {
        "SHIPMENT_VOLUME",
        "VEHICLE_UTILIZATION",
        "DRIVER_COMPLIANCE",
        "REVENUE_SUMMARY",
    }
