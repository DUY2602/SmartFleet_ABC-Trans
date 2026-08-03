import logging
from collections.abc import Callable
from typing import Any, Protocol

from backend.app.core.enums import OrderStatus
from backend.app.core.exceptions import BusinessError
from backend.app.services import order_service

logger = logging.getLogger(__name__)


class SupabaseClientProtocol(Protocol):
    def table(self, table_name: str) -> Any: ...


def _database_operation(description: str, operation: Callable[[], Any]) -> Any:
    try:
        return operation()
    except BusinessError:
        raise
    except Exception as exc:
        logger.exception("Database operation failed while %s", description)
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR") from exc


def _rows(client: SupabaseClientProtocol, table_name: str) -> list[dict[str, Any]]:
    response = _database_operation(
        f"reading lifecycle {table_name}",
        lambda: client.table(table_name).select("*").execute(),
    )
    data = getattr(response, "data", None)
    if data is None:
        return []
    if not isinstance(data, list):
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
    return [row for row in data if isinstance(row, dict)]


def _by(rows: list[dict[str, Any]], key: str) -> dict[Any, dict[str, Any]]:
    return {row.get(key): row for row in rows if row.get(key) is not None}


def list_order_lifecycles(
    client: SupabaseClientProtocol,
    *,
    customer_id: int | None = None,
    driver_id: int | None = None,
    status: OrderStatus | None = None,
) -> list[dict[str, Any]]:
    orders = order_service.list_orders(client, customer_id, status)
    if not orders:
        return []

    order_rows = [order.model_dump(mode="json") for order in orders]
    order_ids = {order["order_id"] for order in order_rows}

    assessments = _by(
        [row for row in _rows(client, "order_assessments") if row.get("order_id") in order_ids],
        "order_id",
    )
    methods = _by(
        [row for row in _rows(client, "payment_methods") if row.get("order_id") in order_ids],
        "order_id",
    )
    payments = _by(
        [row for row in _rows(client, "payments") if row.get("order_id") in order_ids],
        "order_id",
    )
    payment_ids = {row.get("payment_id") for row in payments.values()}
    receipts = _by(
        [row for row in _rows(client, "receipts") if row.get("payment_id") in payment_ids],
        "payment_id",
    )

    assignments = _by(
        [
            row
            for row in _rows(client, "dispatch_assignments")
            if row.get("order_id") in order_ids
        ],
        "order_id",
    )
    vehicle_ids = {row.get("vehicle_id") for row in assignments.values()}
    driver_ids = {row.get("driver_id") for row in assignments.values()}
    vehicles = _by(
        [row for row in _rows(client, "vehicles") if row.get("vehicle_id") in vehicle_ids],
        "vehicle_id",
    )
    drivers = _by(
        [row for row in _rows(client, "drivers") if row.get("driver_id") in driver_ids],
        "driver_id",
    )
    shipments = _by(
        [row for row in _rows(client, "shipments") if row.get("order_id") in order_ids],
        "order_id",
    )
    shipment_ids = {row.get("shipment_id") for row in shipments.values()}
    trackings = _by(
        [row for row in _rows(client, "trackings") if row.get("shipment_id") in shipment_ids],
        "shipment_id",
    )
    tracking_ids = {row.get("tracking_id") for row in trackings.values()}
    points_by_tracking: dict[int, list[dict[str, Any]]] = {}
    for point in _rows(client, "tracking_points"):
        tracking_id = point.get("tracking_id")
        if tracking_id in tracking_ids:
            points_by_tracking.setdefault(tracking_id, []).append(point)
    for points in points_by_tracking.values():
        points.sort(key=lambda point: (str(point.get("timestamp", "")), point.get("point_id", 0)))
    pods = _by(
        [
            row
            for row in _rows(client, "proof_of_deliveries")
            if row.get("shipment_id") in shipment_ids
        ],
        "shipment_id",
    )

    lifecycles: list[dict[str, Any]] = []
    for order in order_rows:
        order_id = order["order_id"]
        assignment = assignments.get(order_id)
        if driver_id is not None and (
            assignment is None or assignment.get("driver_id") != driver_id
        ):
            continue
        method = methods.get(order_id)
        payment = payments.get(order_id)
        shipment = shipments.get(order_id)
        tracking = trackings.get(shipment.get("shipment_id")) if shipment else None
        if tracking:
            tracking = {
                **tracking,
                "points": points_by_tracking.get(tracking["tracking_id"], []),
            }
        driver = drivers.get(assignment.get("driver_id")) if assignment else None
        if driver:
            order["assigned_driver_name"] = driver.get("full_name")
        lifecycles.append(
            {
                "order": order,
                "assessment": assessments.get(order_id),
                "payment": {
                    "method": method,
                    "payment": payment,
                    "receipt": receipts.get(payment.get("payment_id")) if payment else None,
                },
                "dispatch": {
                    "assignment": assignment,
                    "vehicle": vehicles.get(assignment.get("vehicle_id")) if assignment else None,
                    "driver": driver,
                    "shipment": shipment,
                },
                "tracking": {
                    "shipment": shipment,
                    "tracking": tracking,
                    "pod": pods.get(shipment.get("shipment_id")) if shipment else None,
                },
            }
        )
    return lifecycles


def get_order_lifecycle(client: SupabaseClientProtocol, order_id: int) -> dict[str, Any]:
    order = order_service.get_order(client, order_id)
    lifecycles = list_order_lifecycles(client, customer_id=order.customer_id)
    for lifecycle in lifecycles:
        if lifecycle["order"]["order_id"] == order_id:
            return lifecycle
    raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")


__all__ = ["get_order_lifecycle", "list_order_lifecycles"]
