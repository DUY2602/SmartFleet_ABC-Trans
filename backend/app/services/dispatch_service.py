import logging
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import DriverStatus, OrderStatus, ShipmentMilestone, VehicleStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.dispatch import DispatchAssignment, Driver, Shipment, Vehicle
from backend.app.models.order import Order
from backend.app.schemas.dispatch_schema import DispatchCreateRequest
from backend.app.services.order_service import get_order as get_order_from_service

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)


class SupabaseClientProtocol(Protocol):
    def table(self, table_name: str) -> Any: ...

    def rpc(self, function_name: str, params: dict[str, Any]) -> Any: ...


def _database_operation(description: str, operation: Callable[[], Any]) -> Any:
    try:
        return operation()
    except BusinessError:
        raise
    except Exception as exc:
        logger.exception("Database operation failed while %s", description)
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR") from exc


def _response_data(response: Any) -> Any:
    return getattr(response, "data", None)


def _rows(response: Any) -> list[dict[str, Any]]:
    data = _response_data(response)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise TypeError("Supabase response data must be a list or object")


def _validated(model_type: type[ModelT], row: dict[str, Any], description: str) -> ModelT:
    try:
        return model_type.model_validate(row)
    except ValidationError as exc:
        logger.exception("Invalid database data while %s", description)
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR") from exc


def _select_one(
    client: SupabaseClientProtocol,
    table_name: str,
    id_column: str,
    value: int,
) -> dict[str, Any] | None:
    response = _database_operation(
        f"reading {table_name}",
        lambda: client.table(table_name).select("*").eq(id_column, value).limit(1).execute(),
    )
    rows = _database_operation(f"decoding {table_name}", lambda: _rows(response))
    return rows[0] if rows else None


class DispatchService:
    @staticmethod
    def get_vehicle(client: SupabaseClientProtocol, vehicle_id: int) -> Vehicle:
        row = _select_one(client, "vehicles", "vehicle_id", vehicle_id)
        if row is None:
            raise BusinessError(404, "Vehicle not found", "VEHICLE_NOT_FOUND")
        return _validated(Vehicle, row, "validating vehicle")

    @staticmethod
    def get_driver(client: SupabaseClientProtocol, driver_id: int) -> Driver:
        row = _select_one(client, "drivers", "driver_id", driver_id)
        if row is None:
            raise BusinessError(404, "Driver not found", "DRIVER_NOT_FOUND")
        return _validated(Driver, row, "validating driver")

    @staticmethod
    def list_available_vehicles(
        client: SupabaseClientProtocol, branch_id: int
    ) -> list[Vehicle]:
        response = _database_operation(
            "listing available vehicles",
            lambda: client.table("vehicles")
            .select("*")
            .eq("branch_id", branch_id)
            .eq("status", VehicleStatus.AVAILABLE.value)
            .execute(),
        )
        rows = _database_operation("decoding available vehicles", lambda: _rows(response))
        return [_validated(Vehicle, row, "validating vehicle") for row in rows]

    @staticmethod
    def list_available_drivers(
        client: SupabaseClientProtocol, branch_id: int
    ) -> list[Driver]:
        response = _database_operation(
            "listing available drivers",
            lambda: client.table("drivers")
            .select("*")
            .eq("branch_id", branch_id)
            .eq("status", DriverStatus.AVAILABLE.value)
            .execute(),
        )
        rows = _database_operation("decoding available drivers", lambda: _rows(response))
        return [_validated(Driver, row, "validating driver") for row in rows]

    @staticmethod
    def create_dispatch_assignment(
        client: SupabaseClientProtocol, request: DispatchCreateRequest
    ) -> tuple[DispatchAssignment, Shipment]:
        # Step 1: Get and validate order
        order: Order = get_order_from_service(client, request.order_id)
        if order.status != OrderStatus.CONFIRMED_FOR_DISPATCH:
            raise BusinessError(
                400,
                "Order is not ready for dispatch",
                "ORDER_NOT_READY_FOR_DISPATCH",
            )

        # Step 2: Get and validate vehicle
        vehicle: Vehicle = DispatchService.get_vehicle(client, request.vehicle_id)
        if vehicle.status != VehicleStatus.AVAILABLE:
            raise BusinessError(
                400,
                "Vehicle is not available",
                "VEHICLE_NOT_AVAILABLE",
            )
        if vehicle.branch_id != order.origin_branch_id:
            raise BusinessError(
                400,
                "Vehicle does not belong to the order's branch",
                "VEHICLE_BRANCH_MISMATCH",
            )

        # Step 3: Get and validate driver
        driver: Driver = DispatchService.get_driver(client, request.driver_id)
        if driver.status != DriverStatus.AVAILABLE:
            raise BusinessError(
                400,
                "Driver is not available",
                "DRIVER_NOT_AVAILABLE",
            )
        if driver.branch_id != order.origin_branch_id:
            raise BusinessError(
                400,
                "Driver does not belong to the order's branch",
                "DRIVER_BRANCH_MISMATCH",
            )

        # Step 4: Check no existing assignment for this order (respect UNIQUE constraint)
        existing = _select_one(client, "dispatch_assignments", "order_id", request.order_id)
        if existing is not None:
            raise BusinessError(
                409,
                "A dispatch assignment already exists for this order",
                "DISPATCH_ALREADY_EXISTS",
            )

        # Step 5: Insert dispatch_assignment
        assignment_payload = {
            "order_id": request.order_id,
            "vehicle_id": request.vehicle_id,
            "driver_id": request.driver_id,
        }
        assignment_response = _database_operation(
            "creating dispatch assignment",
            lambda: client.table("dispatch_assignments").insert(assignment_payload).execute(),
        )
        assignment_rows = _database_operation(
            "decoding created dispatch assignment", lambda: _rows(assignment_response)
        )
        if not assignment_rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        assignment = _validated(
            DispatchAssignment, assignment_rows[0], "validating created dispatch assignment"
        )

        # Step 6: Update vehicle status to IN_USE
        _database_operation(
            "updating vehicle status",
            lambda: client.table("vehicles")
            .update({"status": VehicleStatus.IN_USE.value})
            .eq("vehicle_id", request.vehicle_id)
            .execute(),
        )

        # Step 7: Update driver status to ASSIGNED
        _database_operation(
            "updating driver status",
            lambda: client.table("drivers")
            .update({"status": DriverStatus.ASSIGNED.value})
            .eq("driver_id", request.driver_id)
            .execute(),
        )

        # Step 8: Update order status to DISPATCHED
        _database_operation(
            "updating order status",
            lambda: client.table("orders")
            .update({"status": OrderStatus.DISPATCHED.value})
            .eq("order_id", request.order_id)
            .execute(),
        )

        # Step 9: Create shipment with PICKED_UP milestone
        shipment_payload = {
            "order_id": request.order_id,
            "assignment_id": assignment.assignment_id,
            "current_milestone": ShipmentMilestone.PICKED_UP.value,
        }
        shipment_response = _database_operation(
            "creating shipment",
            lambda: client.table("shipments").insert(shipment_payload).execute(),
        )
        shipment_rows = _database_operation(
            "decoding created shipment", lambda: _rows(shipment_response)
        )
        if not shipment_rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        shipment = _validated(Shipment, shipment_rows[0], "validating created shipment")

        return assignment, shipment


def get_assignments_by_driver(
    client: SupabaseClientProtocol, driver_id: int
) -> list[dict[str, Any]]:
    response = _database_operation(
        "listing dispatch assignments for driver",
        lambda: client.table("dispatch_assignments")
        .select("*")
        .eq("driver_id", driver_id)
        .execute(),
    )
    rows = _database_operation("decoding dispatch assignments", lambda: _rows(response))
    results: list[dict[str, Any]] = []
    for row in rows:
        order_row = _select_one(client, "orders", "order_id", row.get("order_id"))
        if order_row is None:
            continue
        payment_row = _select_one(client, "payments", "order_id", row.get("order_id"))
        payment_method_row = None
        if payment_row:
            payment_method_row = _select_one(
                client, "payment_methods", "method_id", payment_row.get("method_id")
            )
        result: dict[str, Any] = {
            "assignment": row,
            "order": order_row,
            "payment": payment_row,
        }
        if payment_method_row:
            result["payment_method"] = payment_method_row
        results.append(result)
    return results


def get_dispatch_by_order(
    client: SupabaseClientProtocol, order_id: int
) -> dict[str, Any] | None:
    assignment_row = _select_one(client, "dispatch_assignments", "order_id", order_id)
    if assignment_row is None:
        return None

    vehicle_row = _select_one(client, "vehicles", "vehicle_id", assignment_row["vehicle_id"])
    driver_row = _select_one(client, "drivers", "driver_id", assignment_row["driver_id"])
    shipment_row = _select_one(client, "shipments", "order_id", order_id)

    return {
        "assignment": assignment_row,
        "vehicle": vehicle_row,
        "driver": driver_row,
        "shipment": shipment_row,
    }