from pydantic import AwareDatetime, BaseModel, Field, field_validator

from backend.app.core.enums import ShipmentMilestone, TrackingStreamStatus


class TrackingCreateRequest(BaseModel):
    stream_status: TrackingStreamStatus = TrackingStreamStatus.LIVE


class TrackingCreateResponse(BaseModel):
    tracking_id: int
    shipment_id: int
    stream_status: TrackingStreamStatus
    created_at: AwareDatetime
    updated_at: AwareDatetime


class TrackingPointCreateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class TrackingPointResponse(BaseModel):
    point_id: int
    tracking_id: int
    latitude: float
    longitude: float
    timestamp: AwareDatetime


class ShipmentMilestoneUpdateRequest(BaseModel):
    milestone: ShipmentMilestone


class ShipmentMilestoneResponse(BaseModel):
    shipment_id: int
    current_milestone: ShipmentMilestone


class ProofOfDeliveryCreateRequest(BaseModel):
    recipient_signature: str = Field(..., min_length=1)
    photo_evidence_url: str = Field(..., min_length=1)

    @field_validator("recipient_signature", "photo_evidence_url")
    @classmethod
    def reject_blank_value(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank")
        return value


class ProofOfDeliveryResponse(BaseModel):
    pod_id: int
    shipment_id: int
    recipient_signature: str
    photo_evidence_url: str
    timestamp: AwareDatetime


class TrackingResponse(BaseModel):
    tracking_id: int
    shipment_id: int
    stream_status: TrackingStreamStatus
    points: list[TrackingPointResponse] = Field(default_factory=list)


class TrackingListData(BaseModel):
    tracking: TrackingResponse


class PodListData(BaseModel):
    pod: ProofOfDeliveryResponse


__all__ = [
    "PodListData",
    "ProofOfDeliveryCreateRequest",
    "ProofOfDeliveryResponse",
    "ShipmentMilestoneResponse",
    "ShipmentMilestoneUpdateRequest",
    "TrackingCreateRequest",
    "TrackingCreateResponse",
    "TrackingListData",
    "TrackingPointCreateRequest",
    "TrackingPointResponse",
    "TrackingResponse",
]
