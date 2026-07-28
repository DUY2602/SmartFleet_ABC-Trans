from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from supabase import Client

from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentMethodCreateRequest,
    PaymentMethodResponse,
    PaymentResponse,
    PaymentStatusUpdateRequest,
    ReceiptCreateRequest,
    ReceiptResponse,
)
from backend.app.services import payment_service

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositivePaymentId = Annotated[int, Path(gt=0)]
PositiveOrderId = Annotated[int, Path(gt=0)]


@router.post(
    "/payments/methods",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[PaymentMethodResponse],
    tags=["Payments"],
    summary="Create a payment method",
)
def create_payment_method(
    request: PaymentMethodCreateRequest, client: SupabaseDependency
) -> ApiResponse[PaymentMethodResponse]:
    method = payment_service.PaymentService.create_payment_method(client, request)
    return success_response(
        PaymentMethodResponse.model_validate(method.model_dump()),
        "Payment method created successfully",
    )


@router.get(
    "/payments/methods/order/{order_id}",
    response_model=ApiResponse[PaymentMethodResponse],
    tags=["Payments"],
    summary="Get payment method by order ID",
)
def get_payment_method(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[PaymentMethodResponse]:
    method = payment_service.PaymentService.get_payment_method(client, order_id)
    return success_response(
        PaymentMethodResponse.model_validate(method.model_dump()),
        "Payment method retrieved successfully",
    )


@router.post(
    "/payments",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[PaymentResponse],
    tags=["Payments"],
    summary="Create a payment",
)
def create_payment(
    request: PaymentCreateRequest, client: SupabaseDependency
) -> ApiResponse[PaymentResponse]:
    payment = payment_service.PaymentService.create_payment(client, request)
    return success_response(
        PaymentResponse.model_validate(payment.model_dump()),
        "Payment created successfully",
    )


@router.get(
    "/payments/{payment_id}",
    response_model=ApiResponse[PaymentResponse],
    tags=["Payments"],
    summary="Get payment by ID",
)
def get_payment(
    payment_id: PositivePaymentId, client: SupabaseDependency
) -> ApiResponse[PaymentResponse]:
    payment = payment_service.PaymentService.get_payment_by_id(client, payment_id)
    return success_response(
        PaymentResponse.model_validate(payment.model_dump()),
        "Payment retrieved successfully",
    )


@router.patch(
    "/payments/{payment_id}/status",
    response_model=ApiResponse[PaymentResponse],
    tags=["Payments"],
    summary="Update payment status (e.g. verify COD)",
)
def update_payment_status(
    payment_id: PositivePaymentId,
    request: PaymentStatusUpdateRequest,
    client: SupabaseDependency,
) -> ApiResponse[PaymentResponse]:
    payment = payment_service.PaymentService.update_payment_status(
        client, payment_id, request.status
    )
    return success_response(
        PaymentResponse.model_validate(payment.model_dump()),
        "Payment status updated successfully",
    )


@router.post(
    "/payments/{payment_id}/receipt",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ReceiptResponse],
    tags=["Payments"],
    summary="Create a receipt for a payment",
)
def create_receipt(
    payment_id: PositivePaymentId,
    request: ReceiptCreateRequest,
    client: SupabaseDependency,
) -> ApiResponse[ReceiptResponse]:
    normalized_request = ReceiptCreateRequest(
        payment_id=payment_id,
        receipt_reference=request.receipt_reference,
    )
    receipt = payment_service.PaymentService.create_receipt(client, normalized_request)
    return success_response(
        ReceiptResponse.model_validate(receipt.model_dump()),
        "Receipt created successfully",
    )


@router.get(
    "/payments/{payment_id}/receipt",
    response_model=ApiResponse[ReceiptResponse],
    tags=["Payments"],
    summary="Get receipt by payment ID",
)
def get_receipt(
    payment_id: PositivePaymentId, client: SupabaseDependency
) -> ApiResponse[ReceiptResponse]:
    receipt = payment_service.PaymentService.get_receipt(client, payment_id)
    return success_response(
        ReceiptResponse.model_validate(receipt.model_dump()),
        "Receipt retrieved successfully",
    )
