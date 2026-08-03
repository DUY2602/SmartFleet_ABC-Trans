import hashlib
import logging
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import AssessmentOutcome, DriverStatus, OrderStatus, VehicleStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.order import Branch, Customer, Order, OrderAssessment
from backend.app.schemas.order_schema import (
    CustomerCreateRequest,
    OrderCreateRequest,
    OrderUpdateRequest,
    SearchCriteriaRequest,
)

_PASSWORD_SALT = "abc-trans-smartfm"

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
    rows = _rows(response)
    if not rows:
        raise ValueError("RPC returned no result")
    return rows[0]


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


def get_customer(client: SupabaseClientProtocol, customer_id: int) -> Customer:
    row = _select_one(client, "profiles", "customer_id", customer_id)
    if row is None:
        raise BusinessError(404, "Customer not found", "CUSTOMER_NOT_FOUND")
    return _validated(Customer, row, "validating customer")


def hash_password(password: str) -> str:
    return hashlib.sha256((_PASSWORD_SALT + password).encode()).hexdigest()


def create_customer(client: SupabaseClientProtocol, request: CustomerCreateRequest) -> Customer:
    payload = {
        "name": request.name,
        "email": request.email,
        "password_hash": hash_password(request.password),
        "role": "customer",
        "account_class": request.account_class.value,
        "credit_limit": request.credit_limit,
    }
    response = _database_operation(
        "creating customer",
        lambda: client.table("profiles").insert(payload).execute(),
    )
    rows = _database_operation("decoding created customer", lambda: _rows(response))
    if not rows:
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
    return _validated(Customer, rows[0], "validating created customer")


def list_branches(client: SupabaseClientProtocol) -> list[Branch]:
    response = _database_operation(
        "listing branches",
        lambda: client.table("branches").select("*").order("branch_id").execute(),
    )
    rows = _database_operation("decoding branches", lambda: _rows(response))
    branches = [_validated(Branch, row, "validating branch") for row in rows]
    return sorted(branches, key=lambda branch: branch.branch_id)


def list_customers(client: SupabaseClientProtocol) -> list[Customer]:
    response = _database_operation(
        "listing customers",
        lambda: (
            client.table("profiles")
            .select("*")
            .eq("role", "customer")
            .order("customer_id")
            .execute()
        ),
    )
    rows = _database_operation("decoding customers", lambda: _rows(response))
    return [_validated(Customer, row, "validating customer") for row in rows]


def _search_snapshot(search_criteria: SearchCriteriaRequest) -> dict[str, Any]:
    snapshot = search_criteria.model_dump(mode="json")
    if snapshot.get("corrected_from_order_id") is None:
        snapshot.pop("corrected_from_order_id", None)
    for coordinate_field in (
        "pickup_latitude",
        "pickup_longitude",
        "dropoff_latitude",
        "dropoff_longitude",
    ):
        if snapshot.get(coordinate_field) is None:
            snapshot.pop(coordinate_field, None)
    return snapshot


def _validate_order_references(
    client: SupabaseClientProtocol,
    *,
    customer_id: int,
    origin_branch_id: int,
) -> None:
    if _select_one(client, "profiles", "customer_id", customer_id) is None:
        raise BusinessError(404, "Customer not found", "CUSTOMER_NOT_FOUND")
    if _select_one(client, "branches", "branch_id", origin_branch_id) is None:
        raise BusinessError(404, "Branch not found", "BRANCH_NOT_FOUND")


def create_order(client: SupabaseClientProtocol, request: OrderCreateRequest) -> Order:
    _validate_order_references(
        client,
        customer_id=request.customer_id,
        origin_branch_id=request.origin_branch_id,
    )

    corrected_from_id = request.search_criteria.corrected_from_order_id
    if corrected_from_id is not None:
        original_row = _select_one(client, "orders", "order_id", corrected_from_id)
        if original_row is None:
            raise BusinessError(404, "Original order not found", "ORIGINAL_ORDER_NOT_FOUND")
        if original_row.get("customer_id") != request.customer_id:
            raise BusinessError(
                403,
                "The corrected request must belong to the original customer",
                "CORRECTION_CUSTOMER_MISMATCH",
            )
        if original_row.get("status") != OrderStatus.PENDING_CLARIFICATION.value:
            raise BusinessError(
                409,
                "Only an order requiring clarification can be corrected",
                "ORDER_NOT_AWAITING_CLARIFICATION",
            )

    snapshot = _search_snapshot(request.search_criteria)
    payload = {
        "customer_id": request.customer_id,
        "origin_branch_id": request.origin_branch_id,
        "status": OrderStatus.PENDING_APPROVAL.value,
        "search_criteria_snapshot": snapshot,
    }
    response = _database_operation(
        "creating order",
        lambda: client.table("orders").insert(payload).execute(),
    )
    rows = _database_operation("decoding created order", lambda: _rows(response))
    if not rows:
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
    return _validated(Order, rows[0], "validating created order")


def get_order(client: SupabaseClientProtocol, order_id: int) -> Order:
    row = _select_one(client, "orders", "order_id", order_id)
    if row is None:
        raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")
    return _validated(Order, row, "validating order")


def update_order(
    client: SupabaseClientProtocol,
    order_id: int,
    request: OrderUpdateRequest,
) -> Order:
    order = get_order(client, order_id)
    if order.status != OrderStatus.PENDING_APPROVAL:
        raise BusinessError(
            409,
            "Only orders awaiting assessment can be edited",
            "ORDER_NOT_EDITABLE",
        )

    corrected_from_id = order.search_criteria_snapshot.get("corrected_from_order_id")
    if corrected_from_id is not None and request.customer_id != order.customer_id:
        raise BusinessError(
            409,
            "A corrected request must remain with its original customer",
            "CORRECTION_CUSTOMER_MISMATCH",
        )

    _validate_order_references(
        client,
        customer_id=request.customer_id,
        origin_branch_id=request.origin_branch_id,
    )
    snapshot = _search_snapshot(request.search_criteria)
    if corrected_from_id is not None:
        snapshot["corrected_from_order_id"] = corrected_from_id
    response = _database_operation(
        "updating order",
        lambda: (
            client.table("orders")
            .update(
                {
                    "customer_id": request.customer_id,
                    "origin_branch_id": request.origin_branch_id,
                    "search_criteria_snapshot": snapshot,
                }
            )
            .eq("order_id", order_id)
            .execute()
        ),
    )
    rows = _database_operation("decoding updated order", lambda: _rows(response))
    if not rows:
        raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")
    return _validated(Order, rows[0], "validating updated order")


def delete_order(client: SupabaseClientProtocol, order_id: int) -> None:
    order = get_order(client, order_id)
    if order.status != OrderStatus.PENDING_APPROVAL:
        raise BusinessError(
            409,
            "Only orders awaiting assessment can be deleted",
            "ORDER_NOT_DELETABLE",
        )

    dependent_tables = (
        "order_assessments",
        "payment_methods",
        "payments",
        "dispatch_assignments",
        "shipments",
    )
    if any(
        _select_one(client, table_name, "order_id", order_id) is not None
        for table_name in dependent_tables
    ):
        raise BusinessError(
            409,
            "This order already has workflow records and cannot be deleted",
            "ORDER_HAS_WORKFLOW_RECORDS",
        )

    response = _database_operation(
        "deleting order",
        lambda: client.table("orders").delete().eq("order_id", order_id).execute(),
    )
    rows = _database_operation("decoding deleted order", lambda: _rows(response))
    if not rows:
        raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")


def list_orders(
    client: SupabaseClientProtocol,
    customer_id: int | None = None,
    status: OrderStatus | None = None,
) -> list[Order]:
    def run_query() -> Any:
        query = client.table("orders").select("*")
        if customer_id is not None:
            query = query.eq("customer_id", customer_id)
        if status is not None:
            query = query.eq("status", status.value)
        return query.order("created_at", desc=True).order("order_id", desc=True).execute()

    response = _database_operation("listing orders", run_query)
    rows = _database_operation("decoding orders", lambda: _rows(response))
    orders = [_validated(Order, row, "validating order list") for row in rows]
    return sorted(orders, key=lambda order: (order.created_at, order.order_id), reverse=True)


def calculate_price(weight_kg: float, volume_m3: float, service_type: str | None) -> Decimal:
    base_fee = Decimal("10.00")
    weight_fee = Decimal(str(weight_kg)) * Decimal("0.50")
    volume_fee = Decimal(str(volume_m3)) * Decimal("5.00")
    total = base_fee + weight_fee + volume_fee
    if service_type and service_type.strip().upper() == "EXPRESS":
        total = total * Decimal("1.5")
    if total < Decimal("15.00"):
        total = Decimal("15.00")
    return total.quantize(Decimal("0.01"))


def assess_order(
    client: SupabaseClientProtocol, order_id: int
) -> tuple[OrderAssessment, OrderStatus]:
    order = get_order(client, order_id)
    if order.status not in {
        OrderStatus.PENDING_APPROVAL,
        OrderStatus.PENDING_CLARIFICATION,
    }:
        raise BusinessError(
            409,
            "Order is not assessable in its current state",
            "ORDER_NOT_ASSESSABLE",
        )

    service_type = order.search_criteria_snapshot.get("service_type")
    estimated_price: Decimal | None = None

    if not isinstance(service_type, str) or not service_type.strip():
        outcome = AssessmentOutcome.CLARIFICATION
        reason: str | None = "Service type requires clarification"
        resulting_status = OrderStatus.PENDING_CLARIFICATION
    else:
        vehicle_response = _database_operation(
            "reading available vehicle capacity",
            lambda: (
                client.table("vehicles")
                .select("capacity_volume")
                .eq("branch_id", order.origin_branch_id)
                .eq("status", VehicleStatus.AVAILABLE.value)
                .execute()
            ),
        )
        vehicle_rows = _database_operation(
            "decoding available vehicle capacity", lambda: _rows(vehicle_response)
        )

        driver_response = _database_operation(
            "reading available drivers",
            lambda: (
                client.table("drivers")
                .select("driver_id")
                .eq("branch_id", order.origin_branch_id)
                .eq("status", DriverStatus.AVAILABLE.value)
                .execute()
            ),
        )
        driver_rows = _database_operation(
            "decoding available drivers", lambda: _rows(driver_response)
        )

        try:
            maximum_capacity = max(
                (Decimal(str(row["capacity_volume"])) for row in vehicle_rows),
                default=Decimal("0"),
            )
            requested_volume = Decimal(str(order.search_criteria_snapshot["volume_m3"]))
        except (InvalidOperation, KeyError, TypeError, ValueError) as exc:
            logger.exception("Invalid order or vehicle capacity data during assessment")
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR") from exc

        if requested_volume > maximum_capacity:
            outcome = AssessmentOutcome.REJECTED
            reason = "Insufficient vehicle capacity"
            resulting_status = OrderStatus.REJECTED
        elif not driver_rows:
            outcome = AssessmentOutcome.REJECTED
            reason = "No available drivers at the origin branch"
            resulting_status = OrderStatus.REJECTED
        else:
            outcome = AssessmentOutcome.APPROVED
            reason = None
            resulting_status = OrderStatus.APPROVED_PENDING_PAYMENT
            weight_kg = order.search_criteria_snapshot.get("weight_kg", 0)
            volume_m3 = order.search_criteria_snapshot.get("volume_m3", 0)
            estimated_price = calculate_price(float(weight_kg), float(volume_m3), service_type)

    rpc_response = _database_operation(
        "recording order assessment",
        lambda: client.rpc(
            "record_order_assessment_and_update_status",
            {
                "p_order_id": order_id,
                "p_outcome": outcome.value,
                "p_reason": reason,
                "p_resulting_status": resulting_status.value,
                "p_estimated_price": (
                    str(estimated_price) if estimated_price is not None else None
                ),
            },
        ).execute(),
    )
    result = _database_operation("decoding assessment result", lambda: _rpc_result(rpc_response))
    if not result.get("updated"):
        if result.get("reason") == "ORDER_NOT_FOUND":
            raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")
        raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")

    assessment = _validated(
        OrderAssessment,
        {
            "assessment_id": result.get("assessment_id"),
            "order_id": result.get("order_id"),
            "outcome": result.get("assessment_outcome"),
            "reason": result.get("assessment_reason"),
            "estimated_price": (
                Decimal(str(result["assessment_estimated_price"]))
                if result.get("assessment_estimated_price") is not None
                else None
            ),
            "created_at": result.get("assessment_created_at"),
        },
        "validating assessment result",
    )
    return assessment, resulting_status


def get_assessment(client: SupabaseClientProtocol, order_id: int) -> OrderAssessment:
    get_order(client, order_id)
    response = _database_operation(
        "reading order assessment",
        lambda: (
            client.table("order_assessments")
            .select("*")
            .eq("order_id", order_id)
            .limit(1)
            .execute()
        ),
    )
    rows = _database_operation("decoding order assessment", lambda: _rows(response))
    if not rows:
        raise BusinessError(404, "Assessment not found", "ASSESSMENT_NOT_FOUND")
    return _validated(OrderAssessment, rows[0], "validating order assessment")


def complete_order(client: SupabaseClientProtocol, order_id: int) -> OrderStatus:
    order = get_order(client, order_id)
    if order.status == OrderStatus.COMPLETED:
        return OrderStatus.COMPLETED

    rpc_response = _database_operation(
        "checking order completion readiness",
        lambda: client.rpc("complete_order_if_ready", {"p_order_id": order_id}).execute(),
    )
    result = _database_operation("decoding completion result", lambda: _rpc_result(rpc_response))
    if result.get("completed") is True:
        return OrderStatus.COMPLETED
    if result.get("reason") == "ORDER_NOT_FOUND":
        raise BusinessError(404, "Order not found", "ORDER_NOT_FOUND")
    raise BusinessError(
        409,
        "Order cannot be completed until delivery and payment are confirmed",
        "ORDER_NOT_READY_TO_COMPLETE",
    )
