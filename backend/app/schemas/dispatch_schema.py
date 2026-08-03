from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, Field

from backend.app.core.enums import DriverStatus, VehicleStatus
from backend.app.schemas.order_schema import OrderResponse


class VehicleResponse(BaseModel):
    vehicle_id: int
    plate_number: str
    capacity_volume: Decimal
    status: VehicleStatus
    branch_id: int


class DriverResponse(BaseModel):
    driver_id: int
    full_name: str
    license_class: str
    status: DriverStatus
    branch_id: int


class DispatchCreateRequest(BaseModel):
    order_id: int = Field(gt=0)
    vehicle_id: int = Field(gt=0)
    driver_id: int = Field(gt=0)


class DispatchAssignmentResponse(BaseModel):
    assignment_id: int
    order_id: int
    vehicle_id: int
    driver_id: int
    assignment_timestamp: AwareDatetime
    created_at: AwareDatetime


class AvailableVehiclesData(BaseModel):
    vehicles: list[VehicleResponse]


class AvailableDriversData(BaseModel):
    drivers: list[DriverResponse]


class ActiveResourceAssignmentResponse(BaseModel):
    assignment_id: int
    order_id: int
    milestone: str


class VehicleEligibilityResponse(VehicleResponse):
    branch_name: str
    eligible: bool
    reasons: list[str]
    remaining_capacity_volume: Decimal
    active_orders: list[ActiveResourceAssignmentResponse] = Field(default_factory=list)


class DriverEligibilityResponse(DriverResponse):
    branch_name: str
    eligible: bool
    reasons: list[str]
    active_orders: list[ActiveResourceAssignmentResponse] = Field(default_factory=list)


class DispatchResourceIntelligenceData(BaseModel):
    order: OrderResponse
    order_id: int
    origin_branch_id: int
    origin_branch_name: str
    cargo_weight_kg: Decimal
    cargo_volume_m3: Decimal
    dispatch_ready: bool
    dispatch_blockers: list[str]
    vehicles: list[VehicleEligibilityResponse]
    drivers: list[DriverEligibilityResponse]


__all__ = [
    "AvailableDriversData",
    "AvailableVehiclesData",
    "ActiveResourceAssignmentResponse",
    "DispatchResourceIntelligenceData",
    "DispatchCreateRequest",
    "DispatchAssignmentResponse",
    "DriverResponse",
    "DriverEligibilityResponse",
    "VehicleEligibilityResponse",
    "VehicleResponse",
]
