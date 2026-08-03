import logging
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import DriverStatus, OrderStatus, VehicleStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.dispatch import DispatchAssignment, Driver, Shipment, Vehicle
from backend.app.models.order import Order
from backend.app.schemas.dispatch_schema import DispatchCreateRequest
from backend.app.services.order_service import get_order as get_order_from_service

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)
_ACTIVE_MILESTONES = {"PICKED_UP", "IN_TRANSIT"}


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


def _rpc_result(response: Any) -> dict[str, Any]:
    data = _response_data(response)
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict):
        raise TypeError("Supabase RPC response data must be an object")
    return data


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


def _active_resource_orders(
    client: SupabaseClientProtocol,
) -> tuple[dict[int, list[dict[str, Any]]], dict[int, list[dict[str, Any]]]]:
    assignment_response = _database_operation(
        "reading dispatch assignments for active resource guards",
        lambda: client.table("dispatch_assignments").select("*").execute(),
    )
    shipment_response = _database_operation(
        "reading shipments for active resource guards",
        lambda: client.table("shipments").select("*").execute(),
    )
    assignments = _database_operation(
        "decoding dispatch assignments for active resource guards",
        lambda: _rows(assignment_response),
    )
    shipments = _database_operation(
        "decoding shipments for active resource guards",
        lambda: _rows(shipment_response),
    )
    active_assignment_ids = {
        shipment.get("assignment_id")
        for shipment in shipments
        if shipment.get("current_milestone") in _ACTIVE_MILESTONES
    }
    active_shipments = {
        shipment.get("assignment_id"): shipment
        for shipment in shipments
        if shipment.get("assignment_id") in active_assignment_ids
    }
    vehicles: dict[int, list[dict[str, Any]]] = {}
    drivers: dict[int, list[dict[str, Any]]] = {}
    for assignment in assignments:
        if assignment.get("assignment_id") not in active_assignment_ids:
            continue
        context = {
            "assignment_id": assignment.get("assignment_id"),
            "order_id": assignment.get("order_id"),
            "milestone": (active_shipments.get(assignment.get("assignment_id")) or {}).get(
                "current_milestone"
            ),
        }
        vehicle_id = assignment.get("vehicle_id")
        driver_id = assignment.get("driver_id")
        if isinstance(vehicle_id, int):
            vehicles.setdefault(vehicle_id, []).append(context)
        if isinstance(driver_id, int):
            drivers.setdefault(driver_id, []).append(context)
    return vehicles, drivers


def _active_assignment_reason(assignments: list[dict[str, Any]]) -> str:
    orders = ", ".join(f"ORD-{item['order_id']}" for item in assignments)
    return f"Already reserved by active {orders}"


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
    def list_available_vehicles(client: SupabaseClientProtocol, branch_id: int) -> list[Vehicle]:
        response = _database_operation(
            "listing available vehicles",
            lambda: (
                client.table("vehicles")
                .select("*")
                .eq("branch_id", branch_id)
                .eq("status", VehicleStatus.AVAILABLE.value)
                .execute()
            ),
        )
        rows = _database_operation("decoding available vehicles", lambda: _rows(response))
        return [_validated(Vehicle, row, "validating vehicle") for row in rows]

    @staticmethod
    def list_available_drivers(client: SupabaseClientProtocol, branch_id: int) -> list[Driver]:
        response = _database_operation(
            "listing available drivers",
            lambda: (
                client.table("drivers")
                .select("*")
                .eq("branch_id", branch_id)
                .eq("status", DriverStatus.AVAILABLE.value)
                .execute()
            ),
        )
        rows = _database_operation("decoding available drivers", lambda: _rows(response))
        return [_validated(Driver, row, "validating driver") for row in rows]

    @staticmethod
    def get_resource_intelligence(client: SupabaseClientProtocol, order_id: int) -> dict[str, Any]:
        order = get_order_from_service(client, order_id)
        active_vehicles, active_drivers = _active_resource_orders(client)
        existing_assignment = _select_one(client, "dispatch_assignments", "order_id", order_id)
        snapshot = order.search_criteria_snapshot
        try:
            cargo_volume = Decimal(str(snapshot.get("volume_m3")))
            cargo_weight = Decimal(str(snapshot.get("weight_kg")))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise BusinessError(
                500,
                "A database operation failed",
                "DATABASE_ERROR",
            ) from exc

        vehicle_response = _database_operation(
            "listing dispatch intelligence vehicles",
            lambda: client.table("vehicles").select("*").order("vehicle_id").execute(),
        )
        driver_response = _database_operation(
            "listing dispatch intelligence drivers",
            lambda: client.table("drivers").select("*").order("driver_id").execute(),
        )
        branch_response = _database_operation(
            "listing dispatch intelligence branches",
            lambda: client.table("branches").select("*").execute(),
        )
        vehicle_rows = _database_operation(
            "decoding dispatch intelligence vehicles", lambda: _rows(vehicle_response)
        )
        driver_rows = _database_operation(
            "decoding dispatch intelligence drivers", lambda: _rows(driver_response)
        )
        branch_rows = _database_operation(
            "decoding dispatch intelligence branches", lambda: _rows(branch_response)
        )
        branch_names = {
            row.get("branch_id"): row.get("branch_name", f"Branch {row.get('branch_id')}")
            for row in branch_rows
        }

        vehicles: list[dict[str, Any]] = []
        for row in vehicle_rows:
            vehicle = _validated(Vehicle, row, "validating intelligence vehicle")
            reasons: list[str] = []
            active_orders = active_vehicles.get(vehicle.vehicle_id, [])
            if active_orders:
                reasons.append(_active_assignment_reason(active_orders))
            if vehicle.status != VehicleStatus.AVAILABLE:
                reasons.append(f"Status is {vehicle.status.value.replace('_', ' ').title()}")
            if vehicle.branch_id != order.origin_branch_id:
                reasons.append("Assigned to a different branch")
            if vehicle.capacity_volume < cargo_volume:
                reasons.append(f"Needs {cargo_volume} m³; capacity is {vehicle.capacity_volume} m³")
            vehicles.append(
                {
                    **vehicle.model_dump(mode="json"),
                    "branch_name": branch_names.get(
                        vehicle.branch_id, f"Branch {vehicle.branch_id}"
                    ),
                    "eligible": not reasons,
                    "reasons": reasons,
                    "active_orders": active_orders,
                    "remaining_capacity_volume": max(
                        vehicle.capacity_volume - cargo_volume,
                        Decimal("0"),
                    ),
                }
            )

        drivers: list[dict[str, Any]] = []
        for row in driver_rows:
            driver = _validated(Driver, row, "validating intelligence driver")
            reasons = []
            active_orders = active_drivers.get(driver.driver_id, [])
            if active_orders:
                reasons.append(_active_assignment_reason(active_orders))
            if driver.status != DriverStatus.AVAILABLE:
                reasons.append(f"Status is {driver.status.value.replace('_', ' ').title()}")
            if driver.branch_id != order.origin_branch_id:
                reasons.append("Assigned to a different branch")
            drivers.append(
                {
                    **driver.model_dump(mode="json"),
                    "branch_name": branch_names.get(driver.branch_id, f"Branch {driver.branch_id}"),
                    "eligible": not reasons,
                    "reasons": reasons,
                    "active_orders": active_orders,
                }
            )

        dispatch_blockers = []
        if order.status != OrderStatus.CONFIRMED_FOR_DISPATCH:
            dispatch_blockers.append(
                "Payment and order confirmation must complete before resources can be assigned"
            )
        if existing_assignment is not None:
            dispatch_blockers.append("This order already has a dispatch assignment")

        return {
            "order": order.model_dump(mode="json"),
            "order_id": order.order_id,
            "origin_branch_id": order.origin_branch_id,
            "origin_branch_name": branch_names.get(
                order.origin_branch_id, f"Branch {order.origin_branch_id}"
            ),
            "cargo_weight_kg": cargo_weight,
            "cargo_volume_m3": cargo_volume,
            "dispatch_ready": not dispatch_blockers,
            "dispatch_blockers": dispatch_blockers,
            "vehicles": vehicles,
            "drivers": drivers,
        }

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

        active_vehicles, active_drivers = _active_resource_orders(client)
        if active_vehicles.get(request.vehicle_id):
            raise BusinessError(
                409,
                "Vehicle is already assigned to an active delivery",
                "VEHICLE_ACTIVE_ASSIGNMENT",
            )
        if active_drivers.get(request.driver_id):
            raise BusinessError(
                409,
                "Driver is already assigned to an active delivery",
                "DRIVER_ACTIVE_ASSIGNMENT",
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
        requested_volume = order.search_criteria_snapshot.get("volume_m3")
        if requested_volume is None or float(vehicle.capacity_volume) < float(requested_volume):
            raise BusinessError(
                400,
                "Vehicle capacity is insufficient for this order",
                "VEHICLE_CAPACITY_INSUFFICIENT",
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

        # Step 5: Commit the assignment, resource reservations, order status, and
        # shipment as one PostgreSQL transaction. The RPC repeats the guards while
        # holding row locks so concurrent dispatchers cannot reserve the same resource.
        rpc_response = _database_operation(
            "creating dispatch assignment and shipment",
            lambda: client.rpc(
                "create_dispatch_assignment_and_shipment",
                {
                    "p_order_id": request.order_id,
                    "p_vehicle_id": request.vehicle_id,
                    "p_driver_id": request.driver_id,
                },
            ).execute(),
        )
        result = _database_operation("decoding dispatch result", lambda: _rpc_result(rpc_response))
        if result.get("created") is not True:
            reason = result.get("reason")
            errors = {
                "ORDER_NOT_FOUND": (404, "Order not found", "ORDER_NOT_FOUND"),
                "ORDER_NOT_READY_FOR_DISPATCH": (
                    400,
                    "Order is not ready for dispatch",
                    "ORDER_NOT_READY_FOR_DISPATCH",
                ),
                "VEHICLE_NOT_AVAILABLE": (
                    400,
                    "Vehicle is not available",
                    "VEHICLE_NOT_AVAILABLE",
                ),
                "DRIVER_NOT_AVAILABLE": (
                    400,
                    "Driver is not available",
                    "DRIVER_NOT_AVAILABLE",
                ),
                "VEHICLE_ACTIVE_ASSIGNMENT": (
                    409,
                    "Vehicle is already assigned to an active delivery",
                    "VEHICLE_ACTIVE_ASSIGNMENT",
                ),
                "DRIVER_ACTIVE_ASSIGNMENT": (
                    409,
                    "Driver is already assigned to an active delivery",
                    "DRIVER_ACTIVE_ASSIGNMENT",
                ),
                "VEHICLE_BRANCH_MISMATCH": (
                    400,
                    "Vehicle does not belong to the order's branch",
                    "VEHICLE_BRANCH_MISMATCH",
                ),
                "VEHICLE_CAPACITY_INSUFFICIENT": (
                    400,
                    "Vehicle capacity is insufficient for this order",
                    "VEHICLE_CAPACITY_INSUFFICIENT",
                ),
                "DRIVER_BRANCH_MISMATCH": (
                    400,
                    "Driver does not belong to the order's branch",
                    "DRIVER_BRANCH_MISMATCH",
                ),
                "DISPATCH_ALREADY_EXISTS": (
                    409,
                    "A dispatch assignment already exists for this order",
                    "DISPATCH_ALREADY_EXISTS",
                ),
            }
            if reason in errors:
                raise BusinessError(*errors[reason])
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")

        assignment = _validated(
            DispatchAssignment,
            result["assignment"],
            "validating created dispatch assignment",
        )
        shipment = _validated(
            Shipment,
            result["shipment"],
            "validating created shipment",
        )

        return assignment, shipment

    @staticmethod
    def reconcile_resource_statuses(
        client: SupabaseClientProtocol, assignment_id: int
    ) -> None:
        """Keep resource flags aligned with all remaining active deliveries."""
        assignment = _select_one(client, "dispatch_assignments", "assignment_id", assignment_id)
        if assignment is None:
            return
        active_vehicles, active_drivers = _active_resource_orders(client)
        vehicle_id = assignment.get("vehicle_id")
        driver_id = assignment.get("driver_id")
        if isinstance(vehicle_id, int):
            vehicle_status = (
                VehicleStatus.IN_USE.value
                if active_vehicles.get(vehicle_id)
                else VehicleStatus.AVAILABLE.value
            )
            _database_operation(
                "reconciling vehicle availability after terminal delivery",
                lambda: (
                    client.table("vehicles")
                    .update({"status": vehicle_status})
                    .eq("vehicle_id", vehicle_id)
                    .execute()
                ),
            )
        if isinstance(driver_id, int):
            driver_status = (
                DriverStatus.ASSIGNED.value
                if active_drivers.get(driver_id)
                else DriverStatus.AVAILABLE.value
            )
            _database_operation(
                "reconciling driver availability after terminal delivery",
                lambda: (
                    client.table("drivers")
                    .update({"status": driver_status})
                    .eq("driver_id", driver_id)
                    .execute()
                ),
            )


def get_assignments_by_driver(
    client: SupabaseClientProtocol, driver_id: int
) -> list[dict[str, Any]]:
    response = _database_operation(
        "listing dispatch assignments for driver",
        lambda: (
            client.table("dispatch_assignments").select("*").eq("driver_id", driver_id).execute()
        ),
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


def get_dispatch_by_order(client: SupabaseClientProtocol, order_id: int) -> dict[str, Any] | None:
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
