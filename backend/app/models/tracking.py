from pydantic import AwareDatetime, BaseModel

from backend.app.core.enums import TrackingStreamStatus


class Tracking(BaseModel):
    tracking_id: int
    shipment_id: int
    stream_status: TrackingStreamStatus
    created_at: AwareDatetime
    updated_at: AwareDatetime


class TrackingPoint(BaseModel):
    point_id: int
    tracking_id: int
    latitude: float
    longitude: float
    timestamp: AwareDatetime


class ProofOfDelivery(BaseModel):
    pod_id: int
    shipment_id: int
    recipient_signature: str
    photo_evidence_url: str
    timestamp: AwareDatetime


__all__ = ["ProofOfDelivery", "Tracking", "TrackingPoint"]


