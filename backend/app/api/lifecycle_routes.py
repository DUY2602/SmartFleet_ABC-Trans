from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from supabase import Client

from backend.app.core.enums import OrderStatus
from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.lifecycle_schema import (
    OrderLifecycleListData,
    OrderLifecycleResponse,
)
from backend.app.services.lifecycle_service import (
    get_order_lifecycle,
    list_order_lifecycles,
)

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositiveOrderId = Annotated[int, Path(gt=0)]
PositiveCustomerIdQuery = Annotated[int | None, Query(gt=0)]
PositiveDriverIdQuery = Annotated[int | None, Query(gt=0)]


@router.get(
    "/order-lifecycles",
    response_model=ApiResponse[OrderLifecycleListData],
    tags=["Orders"],
    summary="List aggregate order lifecycle read models",
)
def list_lifecycles(
    client: SupabaseDependency,
    customer_id: PositiveCustomerIdQuery = None,
    driver_id: PositiveDriverIdQuery = None,
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
) -> ApiResponse[OrderLifecycleListData]:
    raw = list_order_lifecycles(
        client,
        customer_id=customer_id,
        driver_id=driver_id,
        status=status_filter,
    )
    data = OrderLifecycleListData(
        lifecycles=[OrderLifecycleResponse.model_validate(item) for item in raw]
    )
    return success_response(data, "Order lifecycles retrieved successfully")


@router.get(
    "/order-lifecycles/{order_id}",
    response_model=ApiResponse[OrderLifecycleResponse],
    tags=["Orders"],
    summary="Get an aggregate order lifecycle read model",
)
def get_lifecycle(
    order_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[OrderLifecycleResponse]:
    data = OrderLifecycleResponse.model_validate(get_order_lifecycle(client, order_id))
    return success_response(data, "Order lifecycle retrieved successfully")
