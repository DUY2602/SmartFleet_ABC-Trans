import logging
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.enums import OrderStatus, PaymentStatus
from backend.app.core.exceptions import BusinessError
from backend.app.models.payment import Payment, PaymentMethod, Receipt
from backend.app.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentMethodCreateRequest,
    ReceiptCreateRequest,
)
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


class PaymentService:
    @staticmethod
    def create_payment_method(
        client: SupabaseClientProtocol, request: PaymentMethodCreateRequest
    ) -> PaymentMethod:
        # Validate order exists
        get_order_from_service(client, request.order_id)

        # Respect UNIQUE constraint on order_id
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
        # Validate the referenced order exists and is in APPROVED_PENDING_PAYMENT state
        order = get_order_from_service(client, request.order_id)
        if order.status != OrderStatus.APPROVED_PENDING_PAYMENT:
            raise BusinessError(400, "Order is not in a payable state", "ORDER_NOT_PAYABLE")

        # Validate the referenced payment method exists
        method = _select_one(client, "payment_methods", "method_id", request.method_id)
        if method is None:
            raise BusinessError(404, "Payment method not found", "PAYMENT_METHOD_NOT_FOUND")

        # Ensure the payment method belongs to the same order_id
        if method.get("order_id") != request.order_id:
            raise BusinessError(
                400,
                "Payment method does not belong to the specified order",
                "PAYMENT_METHOD_MISMATCH",
            )

        # Respect UNIQUE constraint on payments.order_id
        existing = _select_one(client, "payments", "order_id", request.order_id)
        if existing is not None:
            raise BusinessError(
                409, "Payment already exists for this order", "PAYMENT_ALREADY_EXISTS"
            )

        payload = {
            "order_id": request.order_id,
            "method_id": request.method_id,
            "amount": request.amount,
            "status": request.status.value,
        }
        response = _database_operation(
            "creating payment",
            lambda: client.table("payments").insert(payload).execute(),
        )
        rows = _database_operation("decoding created payment", lambda: _rows(response))
        if not rows:
            raise BusinessError(500, "A database operation failed", "DATABASE_ERROR")

        return _validated(Payment, rows[0], "validating created payment")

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
    def create_receipt(client: SupabaseClientProtocol, request: ReceiptCreateRequest) -> Receipt:
        # Validate payment exists
        payment = _select_one(client, "payments", "payment_id", request.payment_id)
        if payment is None:
            raise BusinessError(404, "Payment not found", "PAYMENT_NOT_FOUND")

        # Do not create a receipt for an unpaid payment
        if PaymentStatus(payment.get("status")) != PaymentStatus.PAID:
            raise BusinessError(400, "Payment has not been paid", "PAYMENT_NOT_PAID")

        # Respect UNIQUE constraint on receipts.payment_id
        existing_receipt = _select_one(client, "receipts", "payment_id", request.payment_id)
        if existing_receipt is not None:
            raise BusinessError(
                409,
                "Receipt already exists for this payment",
                "RECEIPT_ALREADY_EXISTS",
            )

        # Respect UNIQUE constraint on receipts.receipt_reference
        ref_check = _database_operation(
            "checking receipt reference uniqueness",
            lambda: client.table("receipts")
            .select("*")
            .eq("receipt_reference", request.receipt_reference)
            .limit(1)
            .execute(),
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
