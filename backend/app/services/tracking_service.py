import logging
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import ShipmentMilestone, TrackingStreamStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.tracking import ProofOfDelivery, Tracking, TrackingPoint
from backend.app.schemas.tracking_schema import (
    ProofOfDeliveryCreateRequest,
    TrackingPointCreateRequest,
)
from backend.app.services import order_service
from backend.app.services.dispatch_service import DispatchService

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


class TrackingService:
    @staticmethod
    def create_tracking(client: SupabaseClientProtocol, shipment_id: int) -> Tracking:
        shipment = _select_one(client, "shipments", "shipment_id", shipment_id)
        if shipment is None:
            raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

        existing = _select_one(client, "trackings", "shipment_id", shipment_id)
        if existing is not None:
            raise BusinessError(409, "Tracking already exists", "TRACKING_ALREADY_EXISTS")

        payload = {
            "shipment_id": shipment_id,
            "stream_status": TrackingStreamStatus.LIVE.value,
        }
        response = _database_operation(
            "creating tracking",
            lambda: client.table("trackings").insert(payload).execute(),
        )
        rows = _database_operation("decoding created tracking", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        return _validated(Tracking, rows[0], "validating created tracking")

    @staticmethod
    def add_tracking_point(
        client: SupabaseClientProtocol, tracking_id: int, request: TrackingPointCreateRequest
    ) -> TrackingPoint:
        tracking = _select_one(client, "trackings", "tracking_id", tracking_id)
        if tracking is None:
            raise BusinessError(404, "Tracking not found", "TRACKING_NOT_FOUND")

        payload = {
            "tracking_id": tracking_id,
            "latitude": request.latitude,
            "longitude": request.longitude,
        }
        response = _database_operation(
            "adding tracking point",
            lambda: client.table("tracking_points").insert(payload).execute(),
        )
        rows = _database_operation("decoding created tracking point", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        return _validated(TrackingPoint, rows[0], "validating created tracking point")

    @staticmethod
    def get_tracking_by_shipment(
        client: SupabaseClientProtocol, shipment_id: int
    ) -> dict[str, Any]:
        tracking = _select_one(client, "trackings", "shipment_id", shipment_id)
        if tracking is None:
            raise BusinessError(404, "Tracking not found", "TRACKING_NOT_FOUND")

        points_response = _database_operation(
            "reading tracking points",
            lambda: (
                client.table("tracking_points")
                .select("*")
                .eq("tracking_id", tracking["tracking_id"])
                .order("timestamp")
                .execute()
            ),
        )
        points = _database_operation("decoding tracking points", lambda: _rows(points_response))
        return {
            "tracking_id": tracking["tracking_id"],
            "shipment_id": tracking["shipment_id"],
            "stream_status": tracking["stream_status"],
            "points": points,
        }

    @staticmethod
    def update_milestone(
        client: SupabaseClientProtocol,
        shipment_id: int,
        milestone: ShipmentMilestone,
    ) -> dict[str, Any]:
        shipment = _select_one(client, "shipments", "shipment_id", shipment_id)
        if shipment is None:
            raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

        current_milestone = ShipmentMilestone(shipment["current_milestone"])
        allowed_transitions = {
            ShipmentMilestone.PICKED_UP: {
                ShipmentMilestone.IN_TRANSIT,
                ShipmentMilestone.DELIVERY_FAILED,
            },
            ShipmentMilestone.IN_TRANSIT: {
                ShipmentMilestone.DELIVERED,
                ShipmentMilestone.DELIVERY_FAILED,
            },
        }
        allowed = allowed_transitions.get(current_milestone, set())
        if milestone not in allowed:
            raise BusinessError(
                422,
                "Invalid milestone transition",
                "INVALID_MILESTONE_TRANSITION",
            )

        response = _database_operation(
            "updating shipment milestone and releasing terminal resources",
            lambda: client.rpc(
                "update_shipment_milestone",
                {
                    "p_shipment_id": shipment_id,
                    "p_milestone": milestone.value,
                },
            ).execute(),
        )
        result = _database_operation("decoding milestone result", lambda: _rpc_result(response))
        if result.get("updated") is not True:
            if result.get("reason") == "SHIPMENT_NOT_FOUND":
                raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")
            if result.get("reason") == "INVALID_MILESTONE_TRANSITION":
                raise BusinessError(
                    422,
                    "Invalid milestone transition",
                    "INVALID_MILESTONE_TRANSITION",
                )
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        if milestone in {ShipmentMilestone.DELIVERED, ShipmentMilestone.DELIVERY_FAILED}:
            assignment_id = shipment.get("assignment_id")
            if isinstance(assignment_id, int):
                DispatchService.reconcile_resource_statuses(client, assignment_id)
        return {
            "shipment_id": shipment_id,
            "current_milestone": milestone.value,
        }

    @staticmethod
    def create_pod(
        client: SupabaseClientProtocol,
        shipment_id: int,
        request: ProofOfDeliveryCreateRequest,
    ) -> ProofOfDelivery:
        shipment = _select_one(client, "shipments", "shipment_id", shipment_id)
        if shipment is None:
            raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

        if ShipmentMilestone(shipment["current_milestone"]) != ShipmentMilestone.DELIVERED:
            raise BusinessError(
                409,
                "Shipment has not been delivered",
                "SHIPMENT_NOT_DELIVERED",
            )

        existing_pod = _select_one(client, "proof_of_deliveries", "shipment_id", shipment_id)
        if existing_pod is not None:
            raise BusinessError(
                409,
                "Proof of delivery already exists",
                "POD_ALREADY_EXISTS",
            )

        payload = {
            "shipment_id": shipment_id,
            "recipient_signature": request.recipient_signature,
            "photo_evidence_url": request.photo_evidence_url,
        }
        response = _database_operation(
            "creating proof of delivery",
            lambda: client.table("proof_of_deliveries").insert(payload).execute(),
        )
        rows = _database_operation("decoding created proof of delivery", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        pod = _validated(ProofOfDelivery, rows[0], "validating created proof of delivery")

        order_id = shipment["order_id"]
        try:
            order_service.complete_order(client, order_id)
        except BusinessError as exc:
            if exc.error_code != "ORDER_NOT_READY_TO_COMPLETE":
                raise
            logger.info(
                "Order %s not yet ready to complete after POD: %s",
                order_id,
                exc.message,
            )

        return pod

    @staticmethod
    def get_pod(client: SupabaseClientProtocol, shipment_id: int) -> ProofOfDelivery:
        row = _select_one(client, "proof_of_deliveries", "shipment_id", shipment_id)
        if row is None:
            raise BusinessError(404, "Proof of delivery not found", "POD_NOT_FOUND")
        return _validated(ProofOfDelivery, row, "validating proof of delivery")


def get_tracking_by_order(client: SupabaseClientProtocol, order_id: int) -> dict[str, Any] | None:
    shipment_row = _select_one(client, "shipments", "order_id", order_id)
    if shipment_row is None:
        return None

    tracking_row = _select_one(client, "trackings", "shipment_id", shipment_row["shipment_id"])
    pod_row = _select_one(client, "proof_of_deliveries", "shipment_id", shipment_row["shipment_id"])

    points: list[dict[str, Any]] = []
    if tracking_row is not None:
        response = _database_operation(
            "reading tracking points",
            lambda: (
                client.table("tracking_points")
                .select("*")
                .eq("tracking_id", tracking_row["tracking_id"])
                .order("timestamp", desc=False)
                .execute()
            ),
        )
        points = _database_operation("decoding tracking points", lambda: _rows(response))

    return {
        "shipment": shipment_row,
        "tracking": {**tracking_row, "points": points} if tracking_row else None,
        "pod": pod_row,
    }
