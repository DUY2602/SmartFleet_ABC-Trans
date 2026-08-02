from frontend.api_client import ApiResult


def success(data, status_code=200, message="OK"):
    return ApiResult(True, status_code, data, message, None)


def failure(status_code, message, error_code):
    return ApiResult(False, status_code, None, message, error_code)


def order_data(order_id=9, customer_id=1):
    return {
        "order_id": order_id,
        "customer_id": customer_id,
        "origin_branch_id": 1,
        "status": "DISPATCHED",
        "search_criteria_snapshot": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "weight_kg": 10,
            "volume_m3": 2,
            "service_type": "STANDARD",
        },
    }


def tracking_data():
    return {
        "shipment": {
            "shipment_id": 77,
            "order_id": 9,
            "assignment_id": 3,
            "current_milestone": "PICKED_UP",
            "estimated_eta": None,
        },
        "tracking": None,
        "pod": None,
    }


def lifecycle_data(order=None, tracking=None, driver_id=None, payment=None, method=None):
    tracking = tracking or tracking_data()
    shipment = tracking.get("shipment")
    return {
        "order": order or order_data(),
        "assessment": None,
        "payment": {"method": method, "payment": payment, "receipt": None},
        "dispatch": {
            "assignment": None,
            "vehicle": None,
            "driver": {"driver_id": driver_id} if driver_id else None,
            "shipment": shipment,
        },
        "tracking": tracking,
    }


def test_tracking_page_uses_order_aggregate(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/order-lifecycles/9", success(lifecycle_data()))

    response = flask_client.get("/tracking/9")

    assert response.status_code == 200
    assert b"Shipment tracking" in response.data
    assert [call["path"] for call in stub_api.calls] == ["/api/v1/order-lifecycles/9"]


def test_admin_can_start_tracking_with_shipment_id(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue(
        "POST",
        "/api/v1/trackings/shipments/77",
        success({"tracking_id": 1}, 201, "Tracking created successfully"),
    )

    response = flask_client.post("/tracking/9", data={"action": "create_tracking"})

    assert response.status_code == 302
    assert stub_api.calls[-1]["path"] == "/api/v1/trackings/shipments/77"


def test_pod_submission_uses_shipment_id(flask_client, stub_api):
    data = tracking_data()
    data["shipment"]["current_milestone"] = "DELIVERED"
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(data))
    stub_api.queue(
        "POST",
        "/api/v1/trackings/shipments/77/pod",
        success({"pod_id": 1}, 201, "POD created"),
    )

    response = flask_client.post(
        "/tracking/9/pod",
        data={
            "recipient_signature": "Nguyen Van A",
            "photo_evidence_url": "https://example.com/pod.jpg",
        },
    )

    assert response.status_code == 302
    assert stub_api.calls[-1]["path"] == "/api/v1/trackings/shipments/77/pod"


def test_customer_cannot_view_another_customers_tracking(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success(lifecycle_data(order=order_data(customer_id=2))),
    )

    response = customer_client.get("/tracking/9")

    assert response.status_code == 403
    assert [call["path"] for call in stub_api.calls] == ["/api/v1/order-lifecycles/9"]


def test_tracking_requires_authentication(guest_client):
    response = guest_client.get("/tracking/9")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_tracking_context_failure_is_safe(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/tracking",
        failure(500, "private database detail", "DATABASE_ERROR"),
    )

    response = flask_client.get("/tracking/9")

    assert response.status_code == 503
    assert b"private database detail" not in response.data
    assert b"could not complete" in response.data


def driver_client(flask_app, driver_id=4):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": driver_id,
                "driver_id": driver_id,
                "user_name": "Assigned Driver",
                "user_role": "driver",
            }
        )
    return client


def test_driver_access_is_limited_to_assignment(flask_app, stub_api):
    client = driver_client(flask_app)
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success(lifecycle_data(driver_id=3)),
    )
    forbidden = client.get("/tracking/9")
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success(lifecycle_data(driver_id=4)),
    )
    allowed = client.get("/tracking/9")

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert b"Operations controls" in allowed.data
    assert b"Back to dashboard" in allowed.data


def test_customer_cannot_post_tracking_update(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))

    response = customer_client.post("/tracking/9", data={"action": "create_tracking"})

    assert response.status_code == 403
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_tracking_post_handles_missing_shipment_and_unknown_action(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/tracking",
        success({"shipment": None, "tracking": None, "pod": None}),
    )
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    missing = flask_client.post("/tracking/9", data={"action": "create_tracking"})
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    unknown = flask_client.post("/tracking/9", data={"action": "unknown"})

    assert missing.status_code == 302
    assert unknown.status_code == 302
    with flask_client.session_transaction() as browser_session:
        messages = [message for _, message in browser_session["_flashes"]]
    assert any("No shipment exists" in message for message in messages)
    assert any("Unknown tracking action" in message for message in messages)


def test_add_point_requires_stream_and_valid_coordinates(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    no_stream = flask_client.post("/tracking/9", data={"action": "add_point"})
    data = tracking_data()
    data["tracking"] = {"tracking_id": 5, "stream_status": "LIVE", "points": []}
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(data))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    invalid = flask_client.post(
        "/tracking/9",
        data={"action": "add_point", "latitude": "91", "longitude": "106"},
    )

    assert no_stream.status_code == 302
    assert invalid.status_code == 422
    assert b'value="91"' in invalid.data
    assert b"The point was not added" in invalid.data
    assert not any("/points" in call["path"] for call in stub_api.calls)


def test_add_point_uses_tracking_id(flask_client, stub_api):
    data = tracking_data()
    data["tracking"] = {"tracking_id": 5, "stream_status": "LIVE", "points": []}
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(data))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    stub_api.queue(
        "POST",
        "/api/v1/trackings/5/points",
        success({"point_id": 1}, 201, "Point added"),
    )

    response = flask_client.post(
        "/tracking/9",
        data={"action": "add_point", "latitude": "10.8", "longitude": "106.7"},
    )

    assert response.status_code == 302
    assert stub_api.calls[-1]["path"] == "/api/v1/trackings/5/points"


def test_tracking_page_restores_device_gps_capture_and_map(flask_client, stub_api):
    data = tracking_data()
    data["tracking"] = {
        "tracking_id": 5,
        "stream_status": "LIVE",
        "points": [
            {
                "point_id": 1,
                "latitude": 10.8231,
                "longitude": 106.6297,
                "timestamp": "2026-08-02T09:00:00+00:00",
            }
        ],
    }
    stub_api.queue("GET", "/api/v1/order-lifecycles/9", success(lifecycle_data(tracking=data)))

    response = flask_client.get("/tracking/9")

    assert response.status_code == 200
    assert b'id="capture-device-location"' in response.data
    assert b'id="tracking-map"' in response.data
    assert b"Use current location" in response.data
    assert b"tracking_map.js" in response.data
    assert b"leaflet@1.9.4" in response.data


def test_milestone_validation_and_update_use_shipment_id(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    invalid = flask_client.post(
        "/tracking/9",
        data={"action": "update_milestone", "milestone": "UNKNOWN"},
    )
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({}))
    stub_api.queue(
        "PATCH",
        "/api/v1/trackings/shipments/77/milestone",
        success({"shipment_id": 77, "current_milestone": "IN_TRANSIT"}),
    )
    updated = flask_client.post(
        "/tracking/9",
        data={"action": "update_milestone", "milestone": "IN_TRANSIT"},
    )

    assert invalid.status_code == 302
    assert updated.status_code == 302
    assert stub_api.calls[-1]["path"] == "/api/v1/trackings/shipments/77/milestone"


def test_pod_form_is_locked_before_delivery(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    page = flask_client.get("/tracking/9/pod")
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(tracking_data()))
    submitted = flask_client.post(
        "/tracking/9/pod",
        data={
            "recipient_signature": "Recipient",
            "photo_evidence_url": "https://example.com/pod.jpg",
        },
    )

    assert page.status_code == 200
    assert b"Proof of delivery is locked" in page.data
    assert b'name="recipient_signature"' not in page.data
    assert submitted.status_code == 409
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_pod_rejects_invalid_photo_url_and_retains_input(flask_client, stub_api):
    data = tracking_data()
    data["shipment"]["current_milestone"] = "DELIVERED"
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/tracking", success(data))

    response = flask_client.post(
        "/tracking/9/pod",
        data={
            "recipient_signature": "Recipient",
            "photo_evidence_url": "javascript:alert(1)",
        },
    )

    assert response.status_code == 422
    assert b"valid HTTP or HTTPS photo URL" in response.data
    assert b'value="Recipient"' in response.data


def test_tracking_page_shows_cod_payment_id_not_order_id(flask_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success(
            lifecycle_data(
                method={"method_type": "COD"},
                payment={"payment_id": 55, "status": "PENDING"},
            )
        ),
    )

    response = flask_client.get("/tracking/9")

    assert response.status_code == 200
    assert b"PAY-55" in response.data
    assert b'action="/payments/9/confirm-cod"' in response.data
