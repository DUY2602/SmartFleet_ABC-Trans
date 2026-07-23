from typing import Any

from backend.app.core.enums import ShipmentMilestone, TrackingStreamStatus
from backend.app.core.exceptions import BusinessError
from backend.app.core.supabase_client import get_application_supabase_client


class TrackingService:
	"""Provides shipment tracking and proof-of-delivery operations."""

	@staticmethod
	def create_tracking(shipment_id: int, payload: dict[str, Any]) -> dict[str, Any]:
		"""Create a tracking record for a shipment."""
		supabase = get_application_supabase_client()
		shipment_response = (
			supabase.table("shipments")
			.select("shipment_id")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if not shipment_response.data:
			raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

		tracking_response = (
			supabase.table("trackings")
			.select("tracking_id")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if tracking_response.data:
			raise BusinessError(409, "Tracking already exists", "TRACKING_ALREADY_EXISTS")

		stream_status = TrackingStreamStatus(
			payload.get("stream_status", TrackingStreamStatus.LIVE)
		)
		response = supabase.table("trackings").insert(
			{
				"shipment_id": shipment_id,
				"stream_status": stream_status.value,
			}
		).execute()
		return response.data[0]

	@staticmethod
	def add_tracking_point(tracking_id: int, payload: dict[str, Any]) -> dict[str, Any]:
		"""Add a location point to an existing tracking record."""
		supabase = get_application_supabase_client()
		tracking_response = (
			supabase.table("trackings")
			.select("tracking_id")
			.eq("tracking_id", tracking_id)
			.limit(1)
			.execute()
		)
		if not tracking_response.data:
			raise BusinessError(404, "Tracking not found", "TRACKING_NOT_FOUND")

		response = supabase.table("tracking_points").insert(
			{
				"tracking_id": tracking_id,
				"latitude": payload["latitude"],
				"longitude": payload["longitude"],
			}
		).execute()
		return response.data[0]

	@staticmethod
	def get_tracking_by_shipment(shipment_id: int) -> dict[str, Any]:
		"""Return a shipment tracking record and its location points."""
		supabase = get_application_supabase_client()
		tracking_response = (
			supabase.table("trackings")
			.select("*")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if not tracking_response.data:
			raise BusinessError(404, "Tracking not found", "TRACKING_NOT_FOUND")

		tracking = tracking_response.data[0]
		points_response = (
			supabase.table("tracking_points")
			.select("*")
			.eq("tracking_id", tracking["tracking_id"])
			.order("timestamp")
			.execute()
		)
		return {
			"tracking_id": tracking["tracking_id"],
			"shipment_id": tracking["shipment_id"],
			"stream_status": TrackingStreamStatus(tracking["stream_status"]).value,
			"points": points_response.data,
		}

	@staticmethod
	def update_milestone(
		shipment_id: int, milestone: ShipmentMilestone
	) -> dict[str, Any]:
		"""Update a shipment milestone when the transition is allowed."""
		supabase = get_application_supabase_client()
		shipment_response = (
			supabase.table("shipments")
			.select("*")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if not shipment_response.data:
			raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

		shipment = shipment_response.data[0]
		current_milestone = ShipmentMilestone(shipment["current_milestone"])
		allowed_transitions = {
			ShipmentMilestone.PICKED_UP: {ShipmentMilestone.IN_TRANSIT},
			ShipmentMilestone.IN_TRANSIT: {ShipmentMilestone.DELIVERED},
		}
		allowed = allowed_transitions.get(current_milestone, set())
		if milestone != ShipmentMilestone.DELIVERY_FAILED and milestone not in allowed:
			raise BusinessError(
				422,
				"Invalid milestone transition",
				"INVALID_MILESTONE_TRANSITION",
			)

		response = (
			supabase.table("shipments")
			.update({"current_milestone": milestone.value})
			.eq("shipment_id", shipment_id)
			.execute()
		)
		return response.data[0]

	@staticmethod
	def create_pod(shipment_id: int, payload: dict[str, Any]) -> dict[str, Any]:
		"""Create proof of delivery for a delivered shipment."""
		supabase = get_application_supabase_client()
		shipment_response = (
			supabase.table("shipments")
			.select("*")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if not shipment_response.data:
			raise BusinessError(404, "Shipment not found", "SHIPMENT_NOT_FOUND")

		shipment = shipment_response.data[0]
		if ShipmentMilestone(shipment["current_milestone"]) != ShipmentMilestone.DELIVERED:
			raise BusinessError(
				409,
				"Shipment has not been delivered",
				"SHIPMENT_NOT_DELIVERED",
			)

		pod_response = (
			supabase.table("proof_of_deliveries")
			.select("pod_id")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if pod_response.data:
			raise BusinessError(
				409,
				"Proof of delivery already exists",
				"POD_ALREADY_EXISTS",
			)

		response = supabase.table("proof_of_deliveries").insert(
			{
				"shipment_id": shipment_id,
				"recipient_signature": payload["recipient_signature"],
				"photo_evidence_url": payload["photo_evidence_url"],
			}
		).execute()
		# TODO:
		# Call OrderService.complete_order(order_id)
		# after integration with Area A1.
		return response.data[0]

	@staticmethod
	def get_pod(shipment_id: int) -> dict[str, Any]:
		"""Return proof of delivery for a shipment."""
		supabase = get_application_supabase_client()
		response = (
			supabase.table("proof_of_deliveries")
			.select("*")
			.eq("shipment_id", shipment_id)
			.limit(1)
			.execute()
		)
		if not response.data:
			raise BusinessError(404, "Proof of delivery not found", "POD_NOT_FOUND")
		return response.data[0]
