from decimal import Decimal
from typing import Any

from pydantic import AwareDatetime, BaseModel

from backend.app.core.enums import MethodType, PaymentStatus


class PaymentMethod(BaseModel):
    method_id: int
    order_id: int
    method_type: MethodType
    gateway_detail: dict[str, Any] | None
    postpaid_detail: dict[str, Any] | None
    created_at: AwareDatetime


class Payment(BaseModel):
    payment_id: int
    order_id: int
    method_id: int
    amount: Decimal
    status: PaymentStatus
    attempt_count: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Receipt(BaseModel):
    receipt_id: int
    payment_id: int
    receipt_reference: str
    issued_timestamp: AwareDatetime


__all__ = ["Payment", "PaymentMethod", "Receipt"]

