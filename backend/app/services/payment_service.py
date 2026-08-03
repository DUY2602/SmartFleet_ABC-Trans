import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import MethodType, OrderStatus, PaymentStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.payment import Payment, PaymentMethod, Receipt
from backend.app.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentMethodCreateRequest,
    ReceiptCreateRequest,
)
from backend.app.services.order_service import complete_order as complete_order_from_service
from backend.app.services.order_service import get_order as get_order_from_service

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)
MAX_FAILED_ATTEMPTS = 3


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


class PaymentStrategy(ABC):
    @abstractmethod
    def process(
        self,
        client: SupabaseClientProtocol,
        payment_row: dict[str, Any],
        order_id: int,
    ) -> None: ...


class GatewayStrategy(PaymentStrategy):
    def process(
        self,
        client: SupabaseClientProtocol,
        payment_row: dict[str, Any],
        order_id: int,
    ) -> None:
        if PaymentStatus(payment_row["status"]) == PaymentStatus.PAID:
            _database_operation(
                "confirming order for dispatch after gateway payment",
                lambda: (
                    client.table("orders")
                    .update({"status": OrderStatus.CONFIRMED_FOR_DISPATCH.value})
                    .eq("order_id", order_id)
                    .execute()
                ),
            )


class CODStrategy(PaymentStrategy):
    def process(
        self,
        client: SupabaseClientProtocol,
        payment_row: dict[str, Any],
        order_id: int,
    ) -> None:
        if PaymentStatus(payment_row["status"]) != PaymentStatus.FAILED:
            _database_operation(
                "confirming order for dispatch after cod payment",
                lambda: (
                    client.table("orders")
                    .update({"status": OrderStatus.CONFIRMED_FOR_DISPATCH.value})
                    .eq("order_id", order_id)
                    .execute()
                ),
            )


class PostpaidStrategy(PaymentStrategy):
    def process(
        self,
        client: SupabaseClientProtocol,
        payment_row: dict[str, Any],
        order_id: int,
    ) -> None:
        if PaymentStatus(payment_row["status"]) != PaymentStatus.FAILED:
            _database_operation(
                "confirming order for dispatch after postpaid approval",
                lambda: (
                    client.table("orders")
                    .update({"status": OrderStatus.CONFIRMED_FOR_DISPATCH.value})
                    .eq("order_id", order_id)
                    .execute()
                ),
            )


def _get_strategy(method_type: MethodType) -> PaymentStrategy:
    strategies = {
        MethodType.GATEWAY: GatewayStrategy(),
        MethodType.COD: CODStrategy(),
        MethodType.POSTPAID: PostpaidStrategy(),
    }
    return strategies[method_type]


class PaymentService:
    @staticmethod
    def create_payment_method(
        client: SupabaseClientProtocol, request: PaymentMethodCreateRequest
    ) -> PaymentMethod:
        order = get_order_from_service(client, request.order_id)
        if order.status != OrderStatus.APPROVED_PENDING_PAYMENT:
            raise BusinessError(
                409,
                "Payment setup is not available in the order's current state",
                "ORDER_NOT_PAYABLE",
            )

        existing = _select_one(client, "payment_methods", "order_id", request.order_id)
        if existing is not None:
            raise BusinessError(
                409,
                "Payment method already exists for this order",
                "PAYMENT_METHOD_ALREADY_EXISTS",
            )

        payload = {
            "order_id": request.order_id,
            "method_type": request.method_type.value,
            "gateway_detail": request.gateway_detail,
            "postpaid_detail": request.postpaid_detail,
        }
        response = _database_operation(
            "creating payment method",
            lambda: client.table("payment_methods").insert(payload).execute(),
        )
        rows = _database_operation("decoding created payment method", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        return _validated(PaymentMethod, rows[0], "validating created payment method")

    @staticmethod
    def get_payment_method(client: SupabaseClientProtocol, order_id: int) -> PaymentMethod:
        row = _select_one(client, "payment_methods", "order_id", order_id)
        if row is None:
            raise BusinessError(404, "Payment method not found", "PAYMENT_METHOD_NOT_FOUND")
        return _validated(PaymentMethod, row, "validating payment method")

    @staticmethod
    def create_payment(client: SupabaseClientProtocol, request: PaymentCreateRequest) -> Payment:
        order = get_order_from_service(client, request.order_id)
        if order.status != OrderStatus.APPROVED_PENDING_PAYMENT:
            raise BusinessError(400, "Order is not in a payable state", "ORDER_NOT_PAYABLE")

        method = _select_one(client, "payment_methods", "method_id", request.method_id)
        if method is None:
            raise BusinessError(404, "Payment method not found", "PAYMENT_METHOD_NOT_FOUND")

        if method.get("order_id") != request.order_id:
            raise BusinessError(
                400,
                "Payment method does not belong to the specified order",
                "PAYMENT_METHOD_MISMATCH",
            )

        method_type = MethodType(method["method_type"])
        existing = _select_one(client, "payments", "order_id", request.order_id)
        if existing is not None:
            if (
                method_type != MethodType.GATEWAY
                or PaymentStatus(existing["status"]) != PaymentStatus.FAILED
                or request.status not in {PaymentStatus.PAID, PaymentStatus.FAILED}
            ):
                raise BusinessError(
                    409, "Payment already exists for this order", "PAYMENT_ALREADY_EXISTS"
                )
            attempt_count = int(existing.get("attempt_count", 0))
            if attempt_count >= MAX_FAILED_ATTEMPTS:
                raise BusinessError(
                    409,
                    "Maximum payment attempts reached",
                    "PAYMENT_MAX_ATTEMPTS_REACHED",
                )
            if request.status == PaymentStatus.FAILED:
                attempt_count += 1
            response = _database_operation(
                "retrying gateway payment",
                lambda: (
                    client.table("payments")
                    .update(
                        {
                            "amount": str(request.amount),
                            "status": request.status.value,
                            "attempt_count": attempt_count,
                        }
                    )
                    .eq("payment_id", existing["payment_id"])
                    .execute()
                ),
            )
            rows = _database_operation("decoding retried payment", lambda: _rows(response))
        else:
            attempt_count = 1 if request.status == PaymentStatus.FAILED else 0
            payload = {
                "order_id": request.order_id,
                "method_id": request.method_id,
                "amount": str(request.amount),
                "status": request.status.value,
                "attempt_count": attempt_count,
            }
            response = _database_operation(
                "creating payment",
                lambda: client.table("payments").insert(payload).execute(),
            )
            rows = _database_operation("decoding created payment", lambda: _rows(response))

        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        payment_row = rows[0]

        strategy = _get_strategy(method_type)

        if request.status == PaymentStatus.FAILED and attempt_count >= MAX_FAILED_ATTEMPTS:
            _database_operation(
                "rejecting order after max failed payment attempts",
                lambda: (
                    client.table("orders")
                    .update({"status": OrderStatus.REJECTED.value})
                    .eq("order_id", request.order_id)
                    .execute()
                ),
            )
        else:
            strategy.process(client, payment_row, request.order_id)

        return _validated(Payment, payment_row, "validating created payment")

    @staticmethod
    def get_payment(client: SupabaseClientProtocol, order_id: int) -> Payment:
        row = _select_one(client, "payments", "order_id", order_id)
        if row is None:
            raise BusinessError(404, "Payment not found", "PAYMENT_NOT_FOUND")
        return _validated(Payment, row, "validating payment")

    @staticmethod
    def get_payment_by_id(client: SupabaseClientProtocol, payment_id: int) -> Payment:
        row = _select_one(client, "payments", "payment_id", payment_id)
        if row is None:
            raise BusinessError(404, "Payment not found", "PAYMENT_NOT_FOUND")
        return _validated(Payment, row, "validating payment")

    @staticmethod
    def update_payment_status(
        client: SupabaseClientProtocol, payment_id: int, new_status: PaymentStatus
    ) -> Payment:
        payment = _select_one(client, "payments", "payment_id", payment_id)
        if payment is None:
            raise BusinessError(404, "Payment not found", "PAYMENT_NOT_FOUND")

        method = _select_one(client, "payment_methods", "method_id", payment["method_id"])
        if method is None:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")

        attempt_count = int(payment.get("attempt_count", 0))
        if new_status == PaymentStatus.FAILED:
            attempt_count += 1
        _database_operation(
            "updating payment status",
            lambda: (
                client.table("payments")
                .update(
                    {
                        "status": new_status.value,
                        "attempt_count": attempt_count,
                    }
                )
                .eq("payment_id", payment_id)
                .execute()
            ),
        )

        if new_status == PaymentStatus.FAILED and attempt_count >= MAX_FAILED_ATTEMPTS:
            _database_operation(
                "rejecting order after max failed payment attempts",
                lambda: (
                    client.table("orders")
                    .update({"status": OrderStatus.REJECTED.value})
                    .eq("order_id", payment["order_id"])
                    .execute()
                ),
            )
        elif new_status != PaymentStatus.FAILED:
            order = get_order_from_service(client, payment["order_id"])
            if order.status == OrderStatus.APPROVED_PENDING_PAYMENT:
                method_type = MethodType(method["method_type"])
                strategy = _get_strategy(method_type)
                strategy.process(
                    client,
                    {**payment, "status": new_status.value},
                    payment["order_id"],
                )
            if new_status == PaymentStatus.PAID:
                try:
                    complete_order_from_service(client, payment["order_id"])
                except BusinessError as exc:
                    if exc.error_code != "ORDER_NOT_READY_TO_COMPLETE":
                        raise
                    logger.info(
                        "Order %s not yet ready to complete after payment settlement: %s",
                        payment["order_id"],
                        exc.message,
                    )

        updated = _select_one(client, "payments", "payment_id", payment_id)
        return _validated(Payment, updated, "validating updated payment")

    @staticmethod
    def create_receipt(client: SupabaseClientProtocol, request: ReceiptCreateRequest) -> Receipt:
        payment = _select_one(client, "payments", "payment_id", request.payment_id)
        if payment is None:
            raise BusinessError(404, "Payment not found", "PAYMENT_NOT_FOUND")

        if PaymentStatus(payment.get("status")) != PaymentStatus.PAID:
            raise BusinessError(400, "Payment has not been paid", "PAYMENT_NOT_PAID")

        existing_receipt = _select_one(client, "receipts", "payment_id", request.payment_id)
        if existing_receipt is not None:
            raise BusinessError(
                409,
                "Receipt already exists for this payment",
                "RECEIPT_ALREADY_EXISTS",
            )

        ref_check = _database_operation(
            "checking receipt reference uniqueness",
            lambda: (
                client.table("receipts")
                .select("*")
                .eq("receipt_reference", request.receipt_reference)
                .limit(1)
                .execute()
            ),
        )
        if _rows(ref_check):
            raise BusinessError(
                409,
                "Receipt reference already exists",
                "RECEIPT_REFERENCE_ALREADY_EXISTS",
            )

        payload = {
            "payment_id": request.payment_id,
            "receipt_reference": request.receipt_reference,
        }
        response = _database_operation(
            "creating receipt",
            lambda: client.table("receipts").insert(payload).execute(),
        )
        rows = _database_operation("decoding created receipt", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")
        return _validated(Receipt, rows[0], "validating created receipt")

    @staticmethod
    def get_receipt(client: SupabaseClientProtocol, payment_id: int) -> Receipt:
        row = _select_one(client, "receipts", "payment_id", payment_id)
        if row is None:
            raise BusinessError(404, "Receipt not found", "RECEIPT_NOT_FOUND")
        return _validated(Receipt, row, "validating receipt")
