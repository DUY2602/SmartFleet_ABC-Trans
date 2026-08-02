from decimal import Decimal

from pydantic import AwareDatetime, BaseModel

from backend.app.core.enums import DriverStatus, ShipmentMilestone, VehicleStatus


class Vehicle(BaseModel):
    vehicle_id: int
    plate_number: str
    capacity_volume: Decimal
    status: VehicleStatus
    branch_id: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Driver(BaseModel):
    driver_id: int
    full_name: str
    email: str | None = None
    phone: str | None = None
    license_class: str
    status: DriverStatus
    branch_id: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class DispatchAssignment(BaseModel):
    assignment_id: int
    order_id: int
    vehicle_id: int
    driver_id: int
    assignment_timestamp: AwareDatetime
    created_at: AwareDatetime


class Shipment(BaseModel):
    shipment_id: int
    order_id: int
    assignment_id: int
    current_milestone: ShipmentMilestone
    estimated_eta: AwareDatetime | None = None
    created_at: AwareDatetime
    updated_at: AwareDatetime


__all__ = ["DispatchAssignment", "Driver", "Shipment", "Vehicle"]
