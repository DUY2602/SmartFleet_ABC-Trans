from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from supabase import Client

from backend.app.core.response import ApiResponse, success_response
from backend.app.core.supabase_client import get_supabase_client
from backend.app.schemas.tracking_schema import (
    PodListData,
    ProofOfDeliveryCreateRequest,
    ProofOfDeliveryResponse,
    ShipmentMilestoneResponse,
    ShipmentMilestoneUpdateRequest,
    TrackingCreateResponse,
    TrackingListData,
    TrackingPointCreateRequest,
    TrackingPointResponse,
)
from backend.app.services import tracking_service

router = APIRouter()

SupabaseDependency = Annotated[Client, Depends(get_supabase_client)]
PositiveShipmentId = Annotated[int, Path(gt=0)]
PositiveTrackingId = Annotated[int, Path(gt=0)]


@router.post(
    "/trackings/shipments/{shipment_id}",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[TrackingCreateResponse],
    tags=["Trackings"],
    summary="Create a tracking record for a shipment",
)
def create_tracking(
    shipment_id: PositiveShipmentId, client: SupabaseDependency
) -> ApiResponse[TrackingCreateResponse]:
    tracking = tracking_service.TrackingService.create_tracking(client, shipment_id)
    return success_response(
        TrackingCreateResponse.model_validate(tracking.model_dump()),
        "Tracking created successfully",
    )


@router.get(
    "/trackings/shipments/{shipment_id}",
    response_model=ApiResponse[TrackingListData],
    tags=["Trackings"],
    summary="Get tracking by shipment ID",
)
def get_tracking(
    shipment_id: PositiveShipmentId, client: SupabaseDependency
) -> ApiResponse[TrackingListData]:
    data = tracking_service.TrackingService.get_tracking_by_shipment(client, shipment_id)
    return success_response(TrackingListData(tracking=data), "Tracking retrieved successfully")


@router.post(
    "/trackings/{tracking_id}/points",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[TrackingPointResponse],
    tags=["Trackings"],
    summary="Add a tracking point to a tracking record",
)
def add_tracking_point(
    tracking_id: PositiveTrackingId,
    request: TrackingPointCreateRequest,
    client: SupabaseDependency,
) -> ApiResponse[TrackingPointResponse]:
    point = tracking_service.TrackingService.add_tracking_point(client, tracking_id, request)
    return success_response(
        TrackingPointResponse.model_validate(point.model_dump()),
        "Tracking point added successfully",
    )


@router.patch(
    "/trackings/shipments/{shipment_id}/milestone",
    response_model=ApiResponse[ShipmentMilestoneResponse],
    tags=["Trackings"],
    summary="Update a shipment milestone",
)
def update_milestone(
    shipment_id: PositiveShipmentId,
    request: ShipmentMilestoneUpdateRequest,
    client: SupabaseDependency,
) -> ApiResponse[ShipmentMilestoneResponse]:
    data = tracking_service.TrackingService.update_milestone(
        client, shipment_id, request.milestone
    )
    return success_response(
        ShipmentMilestoneResponse.model_validate(data),
        "Milestone updated successfully",
    )


@router.post(
    "/trackings/shipments/{shipment_id}/pod",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ProofOfDeliveryResponse],
    tags=["Trackings"],
    summary="Create proof of delivery for a shipment",
)
def create_pod(
    shipment_id: PositiveShipmentId,
    request: ProofOfDeliveryCreateRequest,
    client: SupabaseDependency,
) -> ApiResponse[ProofOfDeliveryResponse]:
    pod = tracking_service.TrackingService.create_pod(client, shipment_id, request)
    return success_response(
        ProofOfDeliveryResponse.model_validate(pod.model_dump()),
        "Proof of delivery created successfully",
    )


@router.get(
    "/trackings/shipments/{shipment_id}/pod",
    response_model=ApiResponse[PodListData],
    tags=["Trackings"],
    summary="Get proof of delivery by shipment ID",
)
def get_pod(
    shipment_id: PositiveShipmentId, client: SupabaseDependency
) -> ApiResponse[PodListData]:
    pod = tracking_service.TrackingService.get_pod(client, shipment_id)
    return success_response(
        PodListData(pod=ProofOfDeliveryResponse.model_validate(pod.model_dump())),
        "Proof of delivery retrieved successfully",
    )
