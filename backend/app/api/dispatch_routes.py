from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from supabase import Client

from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.dispatch_schema import (
    AvailableDriversData,
    AvailableVehiclesData,
    DispatchAssignmentResponse,
    DispatchCreateRequest,
    DispatchResourceIntelligenceData,
    DriverResponse,
    VehicleResponse,
)
from backend.app.services import dispatch_service

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositiveOrderId = Annotated[int, Path(gt=0)]
PositiveBranchIdQuery = Annotated[int, Query(gt=0)]
PositiveOrderIdQuery = Annotated[int, Query(gt=0)]


@router.post(
    "/dispatches",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[DispatchAssignmentResponse],
    tags=["Dispatches"],
    summary="Create a dispatch assignment",
)
def create_dispatch(
    request: DispatchCreateRequest, client: SupabaseDependency
) -> ApiResponse[DispatchAssignmentResponse]:
    assignment, _ = dispatch_service.DispatchService.create_dispatch_assignment(client, request)
    return success_response(
        DispatchAssignmentResponse.model_validate(assignment.model_dump()),
        "Dispatch assignment created successfully",
    )


@router.get(
    "/dispatches/vehicles/available",
    response_model=ApiResponse[AvailableVehiclesData],
    tags=["Dispatches"],
    summary="List available vehicles for a branch",
)
def list_available_vehicles(
    branch_id: PositiveBranchIdQuery, client: SupabaseDependency
) -> ApiResponse[AvailableVehiclesData]:
    vehicles = dispatch_service.DispatchService.list_available_vehicles(client, branch_id)
    data = AvailableVehiclesData(
        vehicles=[VehicleResponse.model_validate(v.model_dump()) for v in vehicles]
    )
    return success_response(data, "Available vehicles retrieved successfully")


@router.get(
    "/dispatches/drivers/available",
    response_model=ApiResponse[AvailableDriversData],
    tags=["Dispatches"],
    summary="List available drivers for a branch",
)
def list_available_drivers(
    branch_id: PositiveBranchIdQuery, client: SupabaseDependency
) -> ApiResponse[AvailableDriversData]:
    drivers = dispatch_service.DispatchService.list_available_drivers(client, branch_id)
    data = AvailableDriversData(
        drivers=[DriverResponse.model_validate(d.model_dump()) for d in drivers]
    )
    return success_response(data, "Available drivers retrieved successfully")


@router.get(
    "/dispatches/resource-intelligence",
    response_model=ApiResponse[DispatchResourceIntelligenceData],
    tags=["Dispatches"],
    summary="Explain vehicle and driver eligibility for an order",
)
def get_resource_intelligence(
    order_id: PositiveOrderIdQuery, client: SupabaseDependency
) -> ApiResponse[DispatchResourceIntelligenceData]:
    data = DispatchResourceIntelligenceData.model_validate(
        dispatch_service.DispatchService.get_resource_intelligence(client, order_id)
    )
    return success_response(data, "Dispatch resource intelligence retrieved successfully")


@router.get(
    "/dispatches/driver/{driver_id}/assignments",
    response_model=ApiResponse[list[dict]],
    tags=["Dispatches"],
    summary="Get all dispatch assignments for a driver",
)
def get_driver_assignments(
    driver_id: PositiveOrderId, client: SupabaseDependency
) -> ApiResponse[list[dict]]:
    assignments = dispatch_service.get_assignments_by_driver(client, driver_id)
    return success_response(assignments, "Driver assignments retrieved successfully")
