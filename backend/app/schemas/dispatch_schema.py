from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, Field

from backend.app.core.enums import DriverStatus, VehicleStatus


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


__all__ = [
    "AvailableDriversData",
    "AvailableVehiclesData",
    "DispatchCreateRequest",
    "DispatchAssignmentResponse",
    "DriverResponse",
    "VehicleResponse",
]