import pytest

from backend.app.core.enums import DriverStatus, OrderStatus, VehicleStatus
from backend.app.core.exceptions import BusinessError
from backend.app.services.dispatch_service import DispatchService


class TestGetVehicle:
    def test_returns_vehicle_when_exists(self, fake_supabase):
        vehicle = DispatchService.get_vehicle(fake_supabase, 1)
        assert vehicle.vehicle_id == 1
        assert vehicle.plate_number == "TEST-001"
        assert vehicle.branch_id == 1
        assert vehicle.status == VehicleStatus.AVAILABLE

    def test_raises_404_when_not_found(self, fake_supabase):
        try:
            DispatchService.get_vehicle(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "VEHICLE_NOT_FOUND"


class TestGetDriver:
    def test_returns_driver_when_exists(self, fake_supabase):
        driver = DispatchService.get_driver(fake_supabase, 1)
        assert driver.driver_id == 1
        assert driver.full_name == "Tran Van A"
        assert driver.branch_id == 1
        assert driver.status == DriverStatus.AVAILABLE

    def test_raises_404_when_not_found(self, fake_supabase):
        try:
            DispatchService.get_driver(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "DRIVER_NOT_FOUND"


class TestListAvailableVehicles:
    def test_returns_only_available_vehicles_for_branch(self, fake_supabase):
        vehicles = DispatchService.list_available_vehicles(fake_supabase, 1)
        assert len(vehicles) == 2
        assert all(v.branch_id == 1 for v in vehicles)
        assert all(v.status == VehicleStatus.AVAILABLE for v in vehicles)

    def test_returns_empty_for_branch_without_available(self, fake_supabase):
        vehicles = DispatchService.list_available_vehicles(fake_supabase, 3)
        assert len(vehicles) == 0


class TestListAvailableDrivers:
    def test_returns_only_available_drivers_for_branch(self, fake_supabase):
        drivers = DispatchService.list_available_drivers(fake_supabase, 1)
        assert len(drivers) == 2
        assert all(d.branch_id == 1 for d in drivers)
        assert all(d.status == DriverStatus.AVAILABLE for d in drivers)

    def test_returns_empty_for_branch_without_available(self, fake_supabase):
        drivers = DispatchService.list_available_drivers(fake_supabase, 3)
        assert len(drivers) == 0


class TestCreateDispatchAssignment:
    def test_successful_dispatch(self, fake_supabase):
        fake_supabase.add_order(order_id=100, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        assignment, shipment = DispatchService.create_dispatch_assignment(
            fake_supabase,
            type("Request", (), {"order_id": 100, "vehicle_id": 1, "driver_id": 1})(),
        )

        assert assignment.order_id == 100
        assert assignment.vehicle_id == 1
        assert assignment.driver_id == 1
        assert shipment.order_id == 100

        # Verify vehicle status changed
        vehicle = DispatchService.get_vehicle(fake_supabase, 1)
        assert vehicle.status == VehicleStatus.IN_USE

        # Verify driver status changed
        driver = DispatchService.get_driver(fake_supabase, 1)
        assert driver.status == DriverStatus.ASSIGNED

        # Verify order status changed
        order_row = next(row for row in fake_supabase.tables["orders"] if row["order_id"] == 100)
        assert order_row["status"] == OrderStatus.DISPATCHED.value

    def test_rejects_order_not_confirmed(self, fake_supabase):
        fake_supabase.add_order(order_id=101, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)

        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 101, "vehicle_id": 1, "driver_id": 1})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "ORDER_NOT_READY_FOR_DISPATCH"

    def test_rejects_unavailable_vehicle(self, fake_supabase):
        fake_supabase.add_order(order_id=102, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 102, "vehicle_id": 3, "driver_id": 1})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "VEHICLE_NOT_AVAILABLE"

    def test_rejects_unavailable_driver(self, fake_supabase):
        fake_supabase.add_order(order_id=103, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 103, "vehicle_id": 1, "driver_id": 3})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "DRIVER_NOT_AVAILABLE"

    def test_rejects_vehicle_wrong_branch(self, fake_supabase):
        fake_supabase.add_order(
            order_id=104, branch_id=1, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value
        )

        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 104, "vehicle_id": 5, "driver_id": 1})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "VEHICLE_BRANCH_MISMATCH"

    def test_rejects_vehicle_with_insufficient_capacity(self, fake_supabase):
        fake_supabase.add_order(
            order_id=107,
            branch_id=1,
            status=OrderStatus.CONFIRMED_FOR_DISPATCH.value,
            volume_m3=15,
        )

        with pytest.raises(BusinessError) as error:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 107, "vehicle_id": 1, "driver_id": 1})(),
            )

        assert error.value.status_code == 400
        assert error.value.error_code == "VEHICLE_CAPACITY_INSUFFICIENT"

    def test_rejects_driver_wrong_branch(self, fake_supabase):
        fake_supabase.add_order(
            order_id=105, branch_id=1, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value
        )

        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 105, "vehicle_id": 1, "driver_id": 5})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "DRIVER_BRANCH_MISMATCH"

    def test_rejects_duplicate_assignment(self, fake_supabase):
        fake_supabase.add_order(order_id=106, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        # First dispatch - should succeed
        DispatchService.create_dispatch_assignment(
            fake_supabase,
            type("Request", (), {"order_id": 106, "vehicle_id": 1, "driver_id": 1})(),
        )

        # Second dispatch for same order - the order status is now DISPATCHED,
        # so it should be rejected because order is not CONFIRMED_FOR_DISPATCH anymore
        try:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 106, "vehicle_id": 2, "driver_id": 2})(),
            )
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "ORDER_NOT_READY_FOR_DISPATCH"

    def test_rejects_stale_available_vehicle_with_active_delivery(self, fake_supabase):
        fake_supabase.add_order(order_id=108, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)
        DispatchService.create_dispatch_assignment(
            fake_supabase,
            type("Request", (), {"order_id": 108, "vehicle_id": 1, "driver_id": 1})(),
        )
        fake_supabase.find("vehicles", "vehicle_id", 1)["status"] = "AVAILABLE"
        fake_supabase.add_order(order_id=109, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        with pytest.raises(BusinessError) as error:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 109, "vehicle_id": 1, "driver_id": 2})(),
            )

        assert error.value.status_code == 409
        assert error.value.error_code == "VEHICLE_ACTIVE_ASSIGNMENT"

    def test_rejects_stale_available_driver_with_active_delivery(self, fake_supabase):
        fake_supabase.add_order(order_id=110, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)
        DispatchService.create_dispatch_assignment(
            fake_supabase,
            type("Request", (), {"order_id": 110, "vehicle_id": 1, "driver_id": 1})(),
        )
        fake_supabase.find("drivers", "driver_id", 1)["status"] = "AVAILABLE"
        fake_supabase.add_order(order_id=111, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        with pytest.raises(BusinessError) as error:
            DispatchService.create_dispatch_assignment(
                fake_supabase,
                type("Request", (), {"order_id": 111, "vehicle_id": 2, "driver_id": 1})(),
            )

        assert error.value.status_code == 409
        assert error.value.error_code == "DRIVER_ACTIVE_ASSIGNMENT"


class TestResourceIntelligence:
    def test_marks_active_resources_ineligible_even_when_status_is_stale(self, fake_supabase):
        fake_supabase.add_order(order_id=112, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)
        DispatchService.create_dispatch_assignment(
            fake_supabase,
            type("Request", (), {"order_id": 112, "vehicle_id": 1, "driver_id": 1})(),
        )
        fake_supabase.find("vehicles", "vehicle_id", 1)["status"] = "AVAILABLE"
        fake_supabase.find("drivers", "driver_id", 1)["status"] = "AVAILABLE"
        fake_supabase.add_order(order_id=113, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        intelligence = DispatchService.get_resource_intelligence(fake_supabase, 113)
        vehicle = next(item for item in intelligence["vehicles"] if item["vehicle_id"] == 1)
        driver = next(item for item in intelligence["drivers"] if item["driver_id"] == 1)

        assert vehicle["eligible"] is False
        assert driver["eligible"] is False
        assert "ORD-112" in vehicle["reasons"][0]
        assert "ORD-112" in driver["reasons"][0]
