import pytest

from backend.app.core.enums import (
    DriverStatus,
    OrderStatus,
    ShipmentMilestone,
    VehicleStatus,
)
from backend.app.core.exceptions import BusinessError
from backend.app.schemas.dispatch_schema import DispatchCreateRequest
from backend.app.schemas.tracking_schema import (
    ProofOfDeliveryCreateRequest,
    TrackingPointCreateRequest,
)
from backend.app.services.dispatch_service import DispatchService
from backend.app.services.tracking_service import TrackingService


class TestCreateTracking:
    def test_creates_tracking_for_shipment(self, fake_supabase):
        fake_supabase.add_shipment(shipment_id=10, order_id=1, assignment_id=1)

        tracking = TrackingService.create_tracking(fake_supabase, 10)

        assert tracking.shipment_id == 10
        assert tracking.stream_status.value == "LIVE"

    def test_raises_404_when_shipment_not_found(self, fake_supabase):
        try:
            TrackingService.create_tracking(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "SHIPMENT_NOT_FOUND"

    def test_raises_409_when_tracking_already_exists(self, fake_supabase):
        fake_supabase.add_shipment(shipment_id=20, order_id=1, assignment_id=1)
        TrackingService.create_tracking(fake_supabase, 20)

        try:
            TrackingService.create_tracking(fake_supabase, 20)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "TRACKING_ALREADY_EXISTS"


class TestAddTrackingPoint:
    def test_adds_point_to_tracking(self, fake_supabase):
        fake_supabase.add_shipment(shipment_id=30, order_id=1, assignment_id=1)
        tracking = TrackingService.create_tracking(fake_supabase, 30)
        request = TrackingPointCreateRequest(latitude=10.8231, longitude=106.6297)

        point = TrackingService.add_tracking_point(fake_supabase, tracking.tracking_id, request)

        assert point.tracking_id == tracking.tracking_id
        assert point.latitude == 10.8231
        assert point.longitude == 106.6297

    def test_raises_404_when_tracking_not_found(self, fake_supabase):
        request = TrackingPointCreateRequest(latitude=10.8231, longitude=106.6297)

        try:
            TrackingService.add_tracking_point(fake_supabase, 999, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "TRACKING_NOT_FOUND"


class TestGetTrackingByShipment:
    def test_returns_tracking_with_points(self, fake_supabase):
        fake_supabase.add_shipment(shipment_id=40, order_id=1, assignment_id=1)
        tracking = TrackingService.create_tracking(fake_supabase, 40)
        request = TrackingPointCreateRequest(latitude=10.8231, longitude=106.6297)
        TrackingService.add_tracking_point(fake_supabase, tracking.tracking_id, request)

        result = TrackingService.get_tracking_by_shipment(fake_supabase, 40)

        assert result["tracking_id"] == tracking.tracking_id
        assert result["shipment_id"] == 40
        assert len(result["points"]) == 1

    def test_raises_404_when_tracking_not_found(self, fake_supabase):
        try:
            TrackingService.get_tracking_by_shipment(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "TRACKING_NOT_FOUND"


class TestUpdateMilestone:
    def test_allows_valid_transition(self, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=50, order_id=1, assignment_id=1, milestone="PICKED_UP"
        )

        result = TrackingService.update_milestone(fake_supabase, 50, ShipmentMilestone.IN_TRANSIT)

        assert result["current_milestone"] == "IN_TRANSIT"

    def test_rejects_invalid_transition(self, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=60, order_id=1, assignment_id=1, milestone="PICKED_UP"
        )

        try:
            TrackingService.update_milestone(fake_supabase, 60, ShipmentMilestone.DELIVERED)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 422
            assert exc.error_code == "INVALID_MILESTONE_TRANSITION"

    def test_allows_delivery_failed_from_any_state(self, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=70, order_id=1, assignment_id=1, milestone="IN_TRANSIT"
        )

        result = TrackingService.update_milestone(
            fake_supabase, 70, ShipmentMilestone.DELIVERY_FAILED
        )

        assert result["current_milestone"] == "DELIVERY_FAILED"

    def test_raises_404_when_shipment_not_found(self, fake_supabase):
        try:
            TrackingService.update_milestone(fake_supabase, 999, ShipmentMilestone.IN_TRANSIT)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "SHIPMENT_NOT_FOUND"

    def test_terminal_milestone_releases_vehicle_and_driver(self, fake_supabase):
        fake_supabase.add_order(
            order_id=71,
            status=OrderStatus.CONFIRMED_FOR_DISPATCH.value,
        )
        _, shipment = DispatchService.create_dispatch_assignment(
            fake_supabase,
            DispatchCreateRequest(order_id=71, vehicle_id=1, driver_id=1),
        )
        TrackingService.update_milestone(
            fake_supabase,
            shipment.shipment_id,
            ShipmentMilestone.IN_TRANSIT,
        )

        TrackingService.update_milestone(
            fake_supabase,
            shipment.shipment_id,
            ShipmentMilestone.DELIVERED,
        )

        vehicle = DispatchService.get_vehicle(fake_supabase, 1)
        driver = DispatchService.get_driver(fake_supabase, 1)
        assert vehicle.status == VehicleStatus.AVAILABLE
        assert driver.status == DriverStatus.AVAILABLE

    def test_terminal_milestone_keeps_resources_reserved_for_other_active_delivery(
        self, fake_supabase
    ):
        fake_supabase.add_order(
            order_id=72,
            status=OrderStatus.CONFIRMED_FOR_DISPATCH.value,
        )
        _, shipment = DispatchService.create_dispatch_assignment(
            fake_supabase,
            DispatchCreateRequest(order_id=72, vehicle_id=1, driver_id=1),
        )
        conflicting_assignment = fake_supabase.insert_row(
            "dispatch_assignments",
            {"order_id": 73, "vehicle_id": 1, "driver_id": 1},
        )
        fake_supabase.add_shipment(
            order_id=73,
            assignment_id=conflicting_assignment["assignment_id"],
            milestone="IN_TRANSIT",
        )
        TrackingService.update_milestone(
            fake_supabase,
            shipment.shipment_id,
            ShipmentMilestone.IN_TRANSIT,
        )

        TrackingService.update_milestone(
            fake_supabase,
            shipment.shipment_id,
            ShipmentMilestone.DELIVERED,
        )

        vehicle = DispatchService.get_vehicle(fake_supabase, 1)
        driver = DispatchService.get_driver(fake_supabase, 1)
        assert vehicle.status == VehicleStatus.IN_USE
        assert driver.status == DriverStatus.ASSIGNED


class TestCreatePod:
    def test_creates_pod_for_delivered_shipment(self, fake_supabase):
        fake_supabase.add_order(order_id=100, status="DISPATCHED")
        fake_supabase.add_shipment(
            shipment_id=80, order_id=100, assignment_id=1, milestone="DELIVERED"
        )
        request = ProofOfDeliveryCreateRequest(
            recipient_signature="Nguyen Van A",
            photo_evidence_url="https://example.com/photo.jpg",
        )

        pod = TrackingService.create_pod(fake_supabase, 80, request)

        assert pod.shipment_id == 80
        assert pod.recipient_signature == "Nguyen Van A"

    def test_raises_409_when_shipment_not_delivered(self, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=90, order_id=1, assignment_id=1, milestone="IN_TRANSIT"
        )
        request = ProofOfDeliveryCreateRequest(
            recipient_signature="Nguyen Van A",
            photo_evidence_url="https://example.com/photo.jpg",
        )

        try:
            TrackingService.create_pod(fake_supabase, 90, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "SHIPMENT_NOT_DELIVERED"

    def test_raises_409_when_pod_already_exists(self, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=95, order_id=1, assignment_id=1, milestone="DELIVERED"
        )
        fake_supabase.add_pod(shipment_id=95)
        request = ProofOfDeliveryCreateRequest(
            recipient_signature="Nguyen Van A",
            photo_evidence_url="https://example.com/photo.jpg",
        )

        try:
            TrackingService.create_pod(fake_supabase, 95, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "POD_ALREADY_EXISTS"

    def test_raises_404_when_shipment_not_found(self, fake_supabase):
        request = ProofOfDeliveryCreateRequest(
            recipient_signature="Nguyen Van A",
            photo_evidence_url="https://example.com/photo.jpg",
        )

        try:
            TrackingService.create_pod(fake_supabase, 999, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "SHIPMENT_NOT_FOUND"


class TestGetPod:
    def test_returns_pod_when_exists(self, fake_supabase):
        fake_supabase.add_shipment(shipment_id=110, order_id=1, assignment_id=1)
        fake_supabase.add_pod(shipment_id=110, recipient_signature="Le Van B")

        pod = TrackingService.get_pod(fake_supabase, 110)

        assert pod.shipment_id == 110
        assert pod.recipient_signature == "Le Van B"

    def test_raises_404_when_pod_not_found(self, fake_supabase):
        try:
            TrackingService.get_pod(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "POD_NOT_FOUND"
