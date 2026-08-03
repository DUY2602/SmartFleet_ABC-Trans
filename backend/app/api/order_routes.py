from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from supabase import Client

from backend.app.core.enums import OrderStatus
from backend.app.core.exceptions import BusinessError
from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.order_schema import (
    AssessmentReadResponse,
    AssessmentResponse,
    BranchListData,
    BranchResponse,
    CustomerCreateRequest,
    CustomerListData,
    CustomerResponse,
    OrderCompletionResponse,
    OrderCreateRequest,
    OrderDeleteResponse,
    OrderDispatchResponse,
    OrderListData,
    OrderPaymentResponse,
    OrderResponse,
    OrderTrackingResponse,
    OrderUpdateRequest,
)
from backend.app.services import order_service
from backend.app.services.dispatch_service import get_dispatch_by_order
from backend.app.services.payment_service import PaymentService
from backend.app.services.tracking_service import get_tracking_by_order

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositiveOrderId = Annotated[int, Path(gt=0)]
PositiveCustomerIdQuery = Annotated[int | None, Query(gt=0)]


PositiveCustomerId = Annotated[int, Path(gt=0)]


@router.get(
    "/customers",
    response_model=ApiResponse[CustomerListData],
    tags=["Customers"],
    summary="List customers",
)
def list_customers(client: SupabaseDependency) -> ApiResponse[CustomerListData]:
    customers = order_service.list_customers(client)
    data = CustomerListData(
        customers=[CustomerResponse.model_validate(c.model_dump()) for c in customers]
    )
    return success_response(data, "Customers retrieved successfully")


@router.get(
    "/customers/{customer_id}",
    response_model=ApiResponse[CustomerResponse],
    tags=["Customers"],
    summary="Get a customer by ID",
)
def get_customer(
    customer_id: PositiveCustomerId, client: SupabaseDependency
) -> ApiResponse[CustomerResponse]:
    customer = order_service.get_customer(client, customer_id)
    return success_response(
        CustomerResponse.model_validate(customer.model_dump()),
        "Customer retrieved successfully",
    )


@router.post(
    "/customers",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[CustomerResponse],
    tags=["Customers"],
    summary="Create a customer",
)
def create_customer(
    request: CustomerCreateRequest, client: SupabaseDependency
) -> ApiResponse[CustomerResponse]:
    customer = order_service.create_customer(client, request)
    return success_response(
        CustomerResponse.model_validate(customer.model_dump()),
        "Customer created successfully",
    )


@router.get(
    "/branches",
    response_model=ApiResponse[BranchListData],
    tags=["Branches"],
    summary="List branches",
)
def list_branches(client: SupabaseDependency) -> ApiResponse[BranchListData]:
    branches = order_service.list_branches(client)
    data = BranchListData(
        branches=[BranchResponse.model_validate(branch.model_dump()) for branch in branches]
    )
    return success_response(data, "Branches retrieved successfully")


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[OrderResponse],
    tags=["Orders"],
    summary="Create an order",
)
def create_order(
    request: OrderCreateRequest, client: SupabaseDependency
) -> ApiResponse[OrderResponse]:
    order = order_service.create_order(client, request)
    return success_response(
        OrderResponse.model_validate(order.model_dump()),
        "Order created successfully",
    )


@router.get(
    "/orders",
    response_model=ApiResponse[OrderListData],
    tags=["Orders"],
    summary="List and filter orders",
)
def list_orders(
    client: SupabaseDependency,
    customer_id: PositiveCustomerIdQuery = None,
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
) -> ApiResponse[OrderListData]:
    orders = order_service.list_orders(client, customer_id, status_filter)
    order_responses: list[OrderResponse] = []
    for order in orders:
        resp = OrderResponse.model_validate(order.model_dump())
        try:
            dispatch = get_dispatch_by_order(client, order.order_id)
            if dispatch and dispatch.get("driver"):
                resp.assigned_driver_name = dispatch["driver"].get("full_name")
        except BusinessError as exc:
            if exc.status_code != 404:
                raise
        order_responses.append(resp)
    data = OrderListData(orders=order_responses)
    return success_response(data, "Orders retrieved successfully")


@router.get(
    "/orders/{order_id}",
    response_model=ApiResponse[OrderResponse],
    tags=["Orders"],
    summary="Get an order",
)
def get_order(order_id: PositiveOrderId, client: SupabaseDependency) -> ApiResponse[OrderResponse]:
    order = order_service.get_order(client, order_id)
    return success_response(
        OrderResponse.model_validate(order.model_dump()),
        "Order retrieved successfully",
    )


@router.patch(
    "/orders/{order_id}",
    response_model=ApiResponse[OrderResponse],
    tags=["Orders"],
    summary="Edit an order before assessment",
)
def update_order(
    order_id: PositiveOrderId,
    request: OrderUpdateRequest,
    client: SupabaseDependency,
) -> ApiResponse[OrderResponse]:
    order = order_service.update_order(client, order_id, request)
    return success_response(
        OrderResponse.model_validate(order.model_dump()),
        "Order updated successfully",
    )


@router.delete(
    "/orders/{order_id}",
    response_model=ApiResponse[OrderDeleteResponse],
    tags=["Orders"],
    summary="Delete an order before assessment",
)
def delete_order(
    order_id: PositiveOrderId,
    client: SupabaseDependency,
) -> ApiResponse[OrderDeleteResponse]:
    order_service.delete_order(client, order_id)
    return success_response(
        OrderDeleteResponse(order_id=order_id),
        "Order deleted successfully",
    )


@router.post(
    "/orders/{order_id}/assess",
    response_model=ApiResponse[AssessmentResponse],
    tags=["Orders"],
    summary="Assess an order",
)
def assess_order(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[AssessmentResponse]:
    assessment, order_status_after = order_service.assess_order(client, order_id)
    message = {
        "APPROVED": "Order approved",
        "REJECTED": "Order rejected",
        "CLARIFICATION": "Order requires clarification",
    }[assessment.outcome.value]
    data = AssessmentResponse(
        **assessment.model_dump(),
        order_status_after=order_status_after,
    )
    return success_response(data, message)


@router.get(
    "/orders/{order_id}/assessment",
    response_model=ApiResponse[AssessmentReadResponse],
    tags=["Orders"],
    summary="Get an order assessment",
)
def get_assessment(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[AssessmentReadResponse]:
    assessment = order_service.get_assessment(client, order_id)
    return success_response(
        AssessmentReadResponse.model_validate(assessment.model_dump()),
        "Assessment retrieved successfully",
    )


@router.patch(
    "/orders/{order_id}/complete",
    response_model=ApiResponse[OrderCompletionResponse],
    tags=["Orders"],
    summary="Complete an order when delivery and payment are confirmed",
)
def complete_order(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[OrderCompletionResponse]:
    completed_status = order_service.complete_order(client, order_id)
    return success_response(
        OrderCompletionResponse(order_id=order_id, status=completed_status),
        "Order completed successfully",
    )


@router.get(
    "/orders/{order_id}/payment",
    response_model=ApiResponse[OrderPaymentResponse],
    tags=["Orders"],
    summary="Get payment info for an order",
)
def get_order_payment(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[OrderPaymentResponse]:
    method = receipt = payment = None
    try:
        method = PaymentService.get_payment_method(client, order_id)
        method = method.model_dump()
    except BusinessError as exc:
        if exc.status_code != 404:
            raise

    try:
        payment = PaymentService.get_payment(client, order_id)
        payment = payment.model_dump()
    except BusinessError as exc:
        if exc.status_code != 404:
            raise

    if payment is not None:
        try:
            receipt = PaymentService.get_receipt(client, payment["payment_id"])
            receipt = receipt.model_dump()
        except BusinessError as exc:
            if exc.status_code != 404:
                raise

    data = OrderPaymentResponse(method=method, payment=payment, receipt=receipt)
    return success_response(data, "Payment info retrieved successfully")


@router.get(
    "/orders/{order_id}/dispatch",
    response_model=ApiResponse[OrderDispatchResponse],
    tags=["Orders"],
    summary="Get dispatch info for an order",
)
def get_order_dispatch(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[OrderDispatchResponse]:
    raw = get_dispatch_by_order(client, order_id)
    if raw is None:
        return success_response(OrderDispatchResponse(), "No dispatch info found")

    data = OrderDispatchResponse(
        assignment=raw["assignment"],
        vehicle=raw["vehicle"],
        driver=raw["driver"],
        shipment=raw["shipment"],
    )
    return success_response(data, "Dispatch info retrieved successfully")


@router.get(
    "/orders/{order_id}/tracking",
    response_model=ApiResponse[OrderTrackingResponse],
    tags=["Orders"],
    summary="Get tracking info for an order",
)
def get_order_tracking(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[OrderTrackingResponse]:
    raw = get_tracking_by_order(client, order_id)
    if raw is None:
        return success_response(OrderTrackingResponse(), "No tracking info found")

    data = OrderTrackingResponse(
        shipment=raw.get("shipment"),
        tracking=raw.get("tracking"),
        pod=raw.get("pod"),
    )
    return success_response(data, "Tracking info retrieved successfully")
