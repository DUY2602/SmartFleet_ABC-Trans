from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from supabase import Client

from backend.app.core.enums import OrderStatus
from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.order_schema import (
    AssessmentReadResponse,
    AssessmentResponse,
    BranchListData,
    BranchResponse,
    CustomerCreateRequest,
    CustomerResponse,
    OrderCompletionResponse,
    OrderCreateRequest,
    OrderListData,
    OrderResponse,
)
from backend.app.services import order_service

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositiveOrderId = Annotated[int, Path(gt=0)]
PositiveCustomerIdQuery = Annotated[int | None, Query(gt=0)]


PositiveCustomerId = Annotated[int, Path(gt=0)]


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
    data = OrderListData(
        orders=[OrderResponse.model_validate(order.model_dump()) for order in orders]
    )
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
