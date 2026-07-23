from datetime import datetime

from app.core.enums import ShipmentMilestone, TrackingStreamStatus
from pydantic import BaseModel, Field, field_validator


class TrackingCreateRequest(BaseModel):
	"""Represents a request to create shipment tracking."""

	stream_status: TrackingStreamStatus = TrackingStreamStatus.LIVE


class TrackingCreateResponse(BaseModel):
	"""Represents a created shipment tracking record."""

	tracking_id: int
	shipment_id: int
	stream_status: TrackingStreamStatus


class TrackingPointCreateRequest(BaseModel):
	"""Represents a request to add a tracking location point."""

	latitude: float = Field(...,ge=-90, le=90)
	longitude: float = Field(...,ge=-180, le=180)


class TrackingPointResponse(BaseModel):
	"""Represents a recorded shipment tracking location point."""

	point_id: int
	tracking_id: int
	latitude: float
	longitude: float
	timestamp: datetime


class ShipmentMilestoneUpdateRequest(BaseModel):
	"""Represents a request to update a shipment milestone."""

	milestone: ShipmentMilestone


class ShipmentMilestoneResponse(BaseModel):
	"""Represents the current milestone of a shipment."""

	shipment_id: int
	current_milestone: ShipmentMilestone


class ProofOfDeliveryCreateRequest(BaseModel):
	"""Represents a request to create delivery proof."""

	recipient_signature: str = Field(...,min_length=1)
	photo_evidence_url: str = Field(...,min_length=1)

	@field_validator("recipient_signature", "photo_evidence_url")
	@classmethod
	def reject_blank_value(cls, value: str) -> str:
		if not value.strip():
			raise ValueError("Field must not be blank")
		return value


class ProofOfDeliveryResponse(BaseModel):
	"""Represents stored delivery proof and its evidence."""

	pod_id: int
	shipment_id: int
	recipient_signature: str
	photo_evidence_url: str
	timestamp: datetime


class TrackingResponse(BaseModel):
	"""Represents shipment tracking with its recorded location points."""

	tracking_id: int
	shipment_id: int
	stream_status: TrackingStreamStatus
	points: list[TrackingPointResponse] = Field(default_factory=list)
