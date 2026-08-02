from backend.app.core.enums import OrderStatus


class TestListAvailableVehiclesApi:
    def test_returns_vehicles_for_branch(self, api_client):
        response = api_client.get("/api/v1/dispatches/vehicles/available?branch_id=1")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert len(body["data"]["vehicles"]) == 2
        for v in body["data"]["vehicles"]:
            assert v["branch_id"] == 1
            assert v["status"] == "AVAILABLE"

    def test_returns_empty_for_branch_without_available(self, api_client):
        response = api_client.get("/api/v1/dispatches/vehicles/available?branch_id=3")
        assert response.status_code == 200
        assert response.json()["data"]["vehicles"] == []

    def test_rejects_missing_branch_id(self, api_client):
        response = api_client.get("/api/v1/dispatches/vehicles/available")
        assert response.status_code == 422


class TestListAvailableDriversApi:
    def test_returns_drivers_for_branch(self, api_client):
        response = api_client.get("/api/v1/dispatches/drivers/available?branch_id=1")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert len(body["data"]["drivers"]) == 2
        for d in body["data"]["drivers"]:
            assert d["branch_id"] == 1
            assert d["status"] == "AVAILABLE"

    def test_returns_empty_for_branch_without_available(self, api_client):
        response = api_client.get("/api/v1/dispatches/drivers/available?branch_id=3")
        assert response.status_code == 200
        assert response.json()["data"]["drivers"] == []

    def test_rejects_missing_branch_id(self, api_client):
        response = api_client.get("/api/v1/dispatches/drivers/available")
        assert response.status_code == 422


class TestCreateDispatchApi:
    def test_successful_dispatch(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=200, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 200, "vehicle_id": 1, "driver_id": 1},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["order_id"] == 200
        assert body["data"]["vehicle_id"] == 1
        assert body["data"]["driver_id"] == 1

    def test_order_dispatch_aggregate_maps_created_records(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=207, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)
        created = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 207, "vehicle_id": 1, "driver_id": 1},
        )

        response = api_client.get("/api/v1/orders/207/dispatch")

        assert created.status_code == 201
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["assignment"]["order_id"] == 207
        assert data["vehicle"]["vehicle_id"] == 1
        assert data["driver"]["driver_id"] == 1
        assert data["shipment"]["order_id"] == 207

    def test_rejects_invalid_order_status(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=201, status=OrderStatus.PENDING_APPROVAL.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 201, "vehicle_id": 1, "driver_id": 1},
        )
        assert response.status_code == 400
        assert response.json()["error_code"] == "ORDER_NOT_READY_FOR_DISPATCH"

    def test_rejects_nonexistent_vehicle(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=202, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 202, "vehicle_id": 999, "driver_id": 1},
        )
        assert response.status_code == 404
        assert response.json()["error_code"] == "VEHICLE_NOT_FOUND"

    def test_rejects_unavailable_vehicle(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=203, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 203, "vehicle_id": 3, "driver_id": 1},
        )
        assert response.status_code == 400
        assert response.json()["error_code"] == "VEHICLE_NOT_AVAILABLE"

    def test_rejects_nonexistent_driver(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=204, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 204, "vehicle_id": 1, "driver_id": 999},
        )
        assert response.status_code == 404
        assert response.json()["error_code"] == "DRIVER_NOT_FOUND"

    def test_rejects_unavailable_driver(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=205, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 205, "vehicle_id": 1, "driver_id": 3},
        )
        assert response.status_code == 400
        assert response.json()["error_code"] == "DRIVER_NOT_AVAILABLE"

    def test_rejects_duplicate_dispatch(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=206, status=OrderStatus.CONFIRMED_FOR_DISPATCH.value)

        # First dispatch - success
        response1 = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 206, "vehicle_id": 1, "driver_id": 1},
        )
        assert response1.status_code == 201

        # Second dispatch for same order - order is now DISPATCHED
        response2 = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 206, "vehicle_id": 2, "driver_id": 2},
        )
        assert response2.status_code == 400
        assert response2.json()["error_code"] == "ORDER_NOT_READY_FOR_DISPATCH"

    def test_rejects_invalid_inputs(self, api_client):
        response = api_client.post(
            "/api/v1/dispatches",
            json={"order_id": 0, "vehicle_id": 0, "driver_id": 0},
        )
        assert response.status_code == 422
