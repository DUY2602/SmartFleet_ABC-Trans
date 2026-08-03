from decimal import Decimal
from typing import Any

from pydantic import AwareDatetime, BaseModel, Field, field_validator, model_validator

from backend.app.core.enums import (
    AccountClass,
    AssessmentOutcome,
    MethodType,
    OrderStatus,
    PaymentStatus,
    ShipmentMilestone,
)

SUPPORTED_SERVICE_TYPES = {"STANDARD", "EXPRESS"}


class CustomerCreateRequest(BaseModel):
    name: str
    email: str
    password: str
    account_class: AccountClass
    credit_limit: float = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Customer name must not be blank")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized:
            raise ValueError("A valid email is required")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 4:
            raise ValueError("Password must be at least 4 characters")
        return value


class CustomerResponse(BaseModel):
    customer_id: int
    name: str
    email: str
    account_class: AccountClass
    credit_limit: float
    created_at: AwareDatetime
    updated_at: AwareDatetime


class CustomerListData(BaseModel):
    customers: list[CustomerResponse]


class BranchResponse(BaseModel):
    branch_id: int
    branch_name: str
    location_area: str
    created_at: AwareDatetime
    updated_at: AwareDatetime


class BranchListData(BaseModel):
    branches: list[BranchResponse]


GOODS_TYPES = {"DOCUMENT", "ELECTRONICS", "FURNITURE", "FOOD", "OTHER"}


class SearchCriteriaRequest(BaseModel):
    pickup_location: str
    dropoff_location: str
    pickup_latitude: float | None = Field(default=None, ge=8, le=24)
    pickup_longitude: float | None = Field(default=None, ge=102, le=110)
    dropoff_latitude: float | None = Field(default=None, ge=8, le=24)
    dropoff_longitude: float | None = Field(default=None, ge=102, le=110)
    weight_kg: float = Field(gt=0)
    volume_m3: float = Field(gt=0)
    service_type: str | None = None
    goods_type: str | None = None
    corrected_from_order_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_complete_route_coordinates(self):
        coordinates = (
            self.pickup_latitude,
            self.pickup_longitude,
            self.dropoff_latitude,
            self.dropoff_longitude,
        )
        if any(value is not None for value in coordinates) and not all(
            value is not None for value in coordinates
        ):
            raise ValueError("Pickup and drop-off coordinates must be supplied together")
        return self

    @field_validator("goods_type")
    @classmethod
    def normalize_goods_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            return None
        if normalized not in GOODS_TYPES:
            raise ValueError(f"Goods type must be one of: {', '.join(sorted(GOODS_TYPES))}")
        return normalized

    @field_validator("pickup_location", "dropoff_location")
    @classmethod
    def normalize_required_location(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Location must not be blank")
        return normalized

    @field_validator("service_type")
    @classmethod
    def normalize_service_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            return None
        if normalized not in SUPPORTED_SERVICE_TYPES:
            raise ValueError("Service type must be STANDARD or EXPRESS")
        return normalized


class OrderCreateRequest(BaseModel):
    customer_id: int = Field(gt=0)
    origin_branch_id: int = Field(gt=0)
    search_criteria: SearchCriteriaRequest


class OrderUpdateRequest(OrderCreateRequest):
    """Full replacement of editable order fields before assessment."""


class OrderResponse(BaseModel):
    order_id: int
    customer_id: int
    origin_branch_id: int
    status: OrderStatus
    search_criteria_snapshot: dict[str, Any]
    pickup_location_extracted: str | None
    assigned_driver_name: str | None = None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class OrderListData(BaseModel):
    orders: list[OrderResponse]


class OrderDeleteResponse(BaseModel):
    order_id: int
    deleted: bool = True


class AssessmentResponse(BaseModel):
    assessment_id: int
    order_id: int
    outcome: AssessmentOutcome
    reason: str | None
    estimated_price: Decimal | None = None
    order_status_after: OrderStatus
    created_at: AwareDatetime


class AssessmentReadResponse(BaseModel):
    assessment_id: int
    order_id: int
    outcome: AssessmentOutcome
    reason: str | None
    estimated_price: Decimal | None = None
    created_at: AwareDatetime


class OrderCompletionResponse(BaseModel):
    order_id: int
    status: OrderStatus


class PaymentMethodBrief(BaseModel):
    method_id: int
    order_id: int
    method_type: MethodType


class PaymentBrief(BaseModel):
    payment_id: int
    order_id: int
    amount: Decimal
    status: PaymentStatus
    attempt_count: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class ReceiptBrief(BaseModel):
    receipt_id: int
    payment_id: int
    receipt_reference: str
    issued_timestamp: AwareDatetime


class OrderPaymentResponse(BaseModel):
    method: PaymentMethodBrief | None = None
    payment: PaymentBrief | None = None
    receipt: ReceiptBrief | None = None


class DispatchVehicleBrief(BaseModel):
    vehicle_id: int
    plate_number: str
    capacity_volume: Decimal


class DispatchDriverBrief(BaseModel):
    driver_id: int
    full_name: str
    license_class: str


class DispatchAssignmentBrief(BaseModel):
    assignment_id: int
    order_id: int
    vehicle_id: int
    driver_id: int
    assignment_timestamp: AwareDatetime
    created_at: AwareDatetime


class ShipmentBrief(BaseModel):
    shipment_id: int
    order_id: int
    assignment_id: int
    current_milestone: ShipmentMilestone
    estimated_eta: AwareDatetime | None = None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class OrderDispatchResponse(BaseModel):
    assignment: DispatchAssignmentBrief | None = None
    vehicle: DispatchVehicleBrief | None = None
    driver: DispatchDriverBrief | None = None
    shipment: ShipmentBrief | None = None


class TrackingPointBrief(BaseModel):
    point_id: int
    latitude: float
    longitude: float
    timestamp: AwareDatetime


class TrackingBrief(BaseModel):
    tracking_id: int
    shipment_id: int
    stream_status: str
    points: list[TrackingPointBrief] = []


class ProofOfDeliveryBrief(BaseModel):
    pod_id: int
    shipment_id: int
    recipient_signature: str
    photo_evidence_url: str
    timestamp: AwareDatetime


class OrderTrackingResponse(BaseModel):
    shipment: ShipmentBrief | None = None
    tracking: TrackingBrief | None = None
    pod: ProofOfDeliveryBrief | None = None


__all__ = [
    "AssessmentReadResponse",
    "AssessmentResponse",
    "BranchListData",
    "BranchResponse",
    "CustomerCreateRequest",
    "CustomerListData",
    "CustomerResponse",
    "OrderCompletionResponse",
    "OrderCreateRequest",
    "OrderListData",
    "OrderPaymentResponse",
    "OrderResponse",
    "OrderTrackingResponse",
    "SearchCriteriaRequest",
    "ShipmentBrief",
]
