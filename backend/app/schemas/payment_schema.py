from decimal import Decimal
from typing import Any

from pydantic import AwareDatetime, BaseModel, Field, field_validator

from backend.app.core.enums import MethodType, PaymentStatus


class PaymentMethodCreateRequest(BaseModel):
    order_id: int = Field(gt=0)
    method_type: MethodType
    gateway_detail: dict[str, Any] | None = None
    postpaid_detail: dict[str, Any] | None = None


class PaymentMethodResponse(BaseModel):
    method_id: int
    order_id: int
    method_type: MethodType
    gateway_detail: dict[str, Any] | None
    postpaid_detail: dict[str, Any] | None
    created_at: AwareDatetime


class PaymentCreateRequest(BaseModel):
    order_id: int = Field(gt=0)
    method_id: int = Field(gt=0)
    amount: Decimal = Field(ge=0)
    status: PaymentStatus


class PaymentResponse(BaseModel):
    payment_id: int
    order_id: int
    method_id: int
    amount: Decimal
    status: PaymentStatus
    attempt_count: int
    created_at: AwareDatetime
    updated_at: AwareDatetime


class PaymentListData(BaseModel):
    payments: list[PaymentResponse]


class ReceiptCreateRequest(BaseModel):
    payment_id: int | None = Field(default=None, gt=0)
    receipt_reference: str

    @field_validator("receipt_reference")
    @classmethod
    def normalize_receipt_reference(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Receipt reference must not be blank")
        return normalized


class ReceiptResponse(BaseModel):
    receipt_id: int
    payment_id: int
    receipt_reference: str
    issued_timestamp: AwareDatetime


class PaymentStatusUpdateRequest(BaseModel):
    status: PaymentStatus


__all__ = [
    "PaymentCreateRequest",
    "PaymentListData",
    "PaymentMethodCreateRequest",
    "PaymentMethodResponse",
    "PaymentResponse",
    "PaymentStatusUpdateRequest",
    "ReceiptCreateRequest",
    "ReceiptResponse",
]

