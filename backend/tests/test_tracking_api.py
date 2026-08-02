from backend.app.core.enums import ShipmentMilestone


class TestCreateTrackingApi:
    def test_creates_tracking(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=10, order_id=1, assignment_id=1)

        response = api_client.post("/api/v1/trackings/shipments/10")

        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["shipment_id"] == 10
        assert body["data"]["stream_status"] == "LIVE"

    def test_rejects_missing_shipment(self, api_client):
        response = api_client.post("/api/v1/trackings/shipments/999")

        assert response.status_code == 404
        assert response.json()["error_code"] == "SHIPMENT_NOT_FOUND"

    def test_rejects_duplicate_tracking(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=20, order_id=1, assignment_id=1)
        api_client.post("/api/v1/trackings/shipments/20")

        response = api_client.post("/api/v1/trackings/shipments/20")

        assert response.status_code == 409
        assert response.json()["error_code"] == "TRACKING_ALREADY_EXISTS"


class TestGetTrackingApi:
    def test_returns_tracking(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=30, order_id=1, assignment_id=1)
        api_client.post("/api/v1/trackings/shipments/30")

        response = api_client.get("/api/v1/trackings/shipments/30")

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["tracking"]["shipment_id"] == 30

    def test_rejects_missing_tracking(self, api_client):
        response = api_client.get("/api/v1/trackings/shipments/999")

        assert response.status_code == 404
        assert response.json()["error_code"] == "TRACKING_NOT_FOUND"


class TestAddTrackingPointApi:
    def test_adds_point(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=40, order_id=1, assignment_id=1)
        create_resp = api_client.post("/api/v1/trackings/shipments/40")
        tracking_id = create_resp.json()["data"]["tracking_id"]

        response = api_client.post(
            f"/api/v1/trackings/{tracking_id}/points",
            json={"latitude": 10.8231, "longitude": 106.6297},
        )

        assert response.status_code == 201
        assert response.json()["data"]["tracking_id"] == tracking_id

    def test_rejects_invalid_coordinates(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=45, order_id=1, assignment_id=1)
        create_resp = api_client.post("/api/v1/trackings/shipments/45")
        tracking_id = create_resp.json()["data"]["tracking_id"]

        response = api_client.post(
            f"/api/v1/trackings/{tracking_id}/points",
            json={"latitude": 999, "longitude": 106.6297},
        )

        assert response.status_code == 422

    def test_rejects_missing_tracking(self, api_client):
        response = api_client.post(
            "/api/v1/trackings/999/points",
            json={"latitude": 10.8231, "longitude": 106.6297},
        )

        assert response.status_code == 404
        assert response.json()["error_code"] == "TRACKING_NOT_FOUND"


class TestUpdateMilestoneApi:
    def test_updates_milestone(self, api_client, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=50, order_id=1, assignment_id=1, milestone="PICKED_UP"
        )

        response = api_client.patch(
            "/api/v1/trackings/shipments/50/milestone",
            json={"milestone": ShipmentMilestone.IN_TRANSIT.value},
        )

        assert response.status_code == 200
        assert response.json()["data"]["current_milestone"] == "IN_TRANSIT"

    def test_rejects_invalid_transition(self, api_client, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=60, order_id=1, assignment_id=1, milestone="PICKED_UP"
        )

        response = api_client.patch(
            "/api/v1/trackings/shipments/60/milestone",
            json={"milestone": ShipmentMilestone.DELIVERED.value},
        )

        assert response.status_code == 422
        assert response.json()["error_code"] == "INVALID_MILESTONE_TRANSITION"


class TestCreatePodApi:
    def test_creates_pod(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=100, status="DISPATCHED")
        fake_supabase.add_shipment(
            shipment_id=70, order_id=100, assignment_id=1, milestone="DELIVERED"
        )

        response = api_client.post(
            "/api/v1/trackings/shipments/70/pod",
            json={
                "recipient_signature": "Nguyen Van A",
                "photo_evidence_url": "https://example.com/photo.jpg",
            },
        )

        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "success"
        assert body["data"]["shipment_id"] == 70

    def test_rejects_not_delivered(self, api_client, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=80, order_id=1, assignment_id=1, milestone="IN_TRANSIT"
        )

        response = api_client.post(
            "/api/v1/trackings/shipments/80/pod",
            json={
                "recipient_signature": "Nguyen Van A",
                "photo_evidence_url": "https://example.com/photo.jpg",
            },
        )

        assert response.status_code == 409
        assert response.json()["error_code"] == "SHIPMENT_NOT_DELIVERED"

    def test_rejects_duplicate_pod(self, api_client, fake_supabase):
        fake_supabase.add_shipment(
            shipment_id=85, order_id=1, assignment_id=1, milestone="DELIVERED"
        )
        fake_supabase.add_pod(shipment_id=85)

        response = api_client.post(
            "/api/v1/trackings/shipments/85/pod",
            json={
                "recipient_signature": "Nguyen Van A",
                "photo_evidence_url": "https://example.com/photo.jpg",
            },
        )

        assert response.status_code == 409
        assert response.json()["error_code"] == "POD_ALREADY_EXISTS"


class TestGetPodApi:
    def test_returns_pod(self, api_client, fake_supabase):
        fake_supabase.add_shipment(shipment_id=90, order_id=1, assignment_id=1)
        fake_supabase.add_pod(shipment_id=90, recipient_signature="Le Van B")

        response = api_client.get("/api/v1/trackings/shipments/90/pod")

        assert response.status_code == 200
        assert response.json()["data"]["pod"]["recipient_signature"] == "Le Van B"

    def test_rejects_missing_pod(self, api_client):
        response = api_client.get("/api/v1/trackings/shipments/999/pod")

        assert response.status_code == 404
        assert response.json()["error_code"] == "POD_NOT_FOUND"
