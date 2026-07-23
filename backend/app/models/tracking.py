from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.core.enums import TrackingStreamStatus


class Tracking(BaseModel):
    """Represents the current tracking state of a shipment."""

    tracking_id: Optional[int] = None
    shipment_id: int
    stream_status: TrackingStreamStatus
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TrackingPoint(BaseModel):
    """Represents one recorded location update for a shipment tracking stream."""

    point_id: Optional[int] = None
    tracking_id: int

    """latitude and longitude can use Decimal type for more precision, but float is used here for simplicity"""
    latitude: float
    longitude: float


    timestamp: Optional[datetime] = None


class ProofOfDelivery(BaseModel):
    """Represents delivery confirmation and evidence for a completed shipment."""

    pod_id: Optional[int] = None
    shipment_id: int
    recipient_signature: str
    photo_evidence_url: str
    timestamp: Optional[datetime] = None


