from frontend.api_client import ApiResult


def success(data, status_code=200, message="OK"):
    return ApiResult(True, status_code, data, message, None)


def failure(status_code, message, error_code):
    return ApiResult(False, status_code, None, message, error_code)


def order_data(status="CONFIRMED_FOR_DISPATCH"):
    return {
        "order_id": 9,
        "customer_id": 1,
        "origin_branch_id": 1,
        "status": status,
        "search_criteria_snapshot": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
            "volume_m3": 4,
            "weight_kg": 100,
            "service_type": "STANDARD",
        },
    }


def vehicle_data():
    return {
        "vehicle_id": 3,
        "plate_number": "51A-12345",
        "capacity_volume": "12",
        "status": "AVAILABLE",
        "branch_id": 1,
        "branch_name": "Central",
        "eligible": True,
        "reasons": [],
        "remaining_capacity_volume": "8",
    }


def driver_data():
    return {
        "driver_id": 4,
        "full_name": "Driver Four",
        "license_class": "C",
        "status": "AVAILABLE",
        "branch_id": 1,
        "branch_name": "Central",
        "eligible": True,
        "reasons": [],
    }


def queue_assign_context(
    stub_api,
    vehicles=None,
    drivers=None,
    *,
    order_status="CONFIRMED_FOR_DISPATCH",
    dispatch_ready=None,
    dispatch_blockers=None,
):
    if dispatch_ready is None:
        dispatch_ready = order_status == "CONFIRMED_FOR_DISPATCH"
    stub_api.queue(
        "GET",
        "/api/v1/dispatches/resource-intelligence",
        success(
            {
                "order": order_data(order_status),
                "order_id": 9,
                "origin_branch_id": 1,
                "origin_branch_name": "Central",
                "cargo_weight_kg": 100,
                "cargo_volume_m3": 4,
                "dispatch_ready": dispatch_ready,
                "dispatch_blockers": dispatch_blockers or [],
                "vehicles": [vehicle_data()] if vehicles is None else vehicles,
                "drivers": [driver_data()] if drivers is None else drivers,
            }
        ),
    )


def test_dispatch_requires_authentication_and_admin(guest_client, customer_client):
    guest = guest_client.get("/dispatch/9/assign")
    customer = customer_client.get("/dispatch/9/assign")

    assert guest.status_code == 302
    assert customer.status_code == 403


def test_assign_get_lists_available_resources(flask_client, stub_api):
    queue_assign_context(stub_api)

    response = flask_client.get("/dispatch/9/assign")

    assert response.status_code == 200
    assert b"51A-12345" in response.data
    assert b"Driver Four" in response.data
    assert stub_api.calls[0]["params"] == {"order_id": 9}


def test_assign_get_prioritises_best_fit_without_rendering_long_table(flask_client, stub_api):
    large = {
        **vehicle_data(),
        "vehicle_id": 10,
        "plate_number": "LARGE-10",
        "capacity_volume": "20",
        "remaining_capacity_volume": "16",
    }
    best = {
        **vehicle_data(),
        "vehicle_id": 11,
        "plate_number": "BEST-11",
        "capacity_volume": "6",
        "remaining_capacity_volume": "2",
    }
    medium = {
        **vehicle_data(),
        "vehicle_id": 12,
        "plate_number": "MED-12",
        "capacity_volume": "8",
        "remaining_capacity_volume": "4",
    }
    extra_one = {
        **vehicle_data(),
        "vehicle_id": 13,
        "plate_number": "EXTRA-13",
        "capacity_volume": "10",
        "remaining_capacity_volume": "6",
    }
    extra_two = {
        **vehicle_data(),
        "vehicle_id": 14,
        "plate_number": "EXTRA-14",
        "capacity_volume": "12",
        "remaining_capacity_volume": "8",
    }
    queue_assign_context(stub_api, vehicles=[large, best, medium, extra_one, extra_two])

    response = flask_client.get("/dispatch/9/assign")

    assert response.status_code == 200
    assert b"Recommended shortlist" in response.data
    assert b"Best fit" in response.data
    assert b'id="vehicle-short-11"' in response.data
    assert b"Search 2 more available vehicles" in response.data
    assert b'id="vehicle-search"' in response.data
    assert b"dispatch_assignment.js" in response.data
    assert response.data.count(b"sf-ranked-resource-card") == 3
    assert b"<th>Eligible vehicle</th>" not in response.data


def test_assign_get_turns_zero_eligible_drivers_into_blocking_state(flask_client, stub_api):
    unavailable = {
        **driver_data(),
        "status": "ON_DELIVERY",
        "eligible": False,
        "reasons": ["Status is On Delivery"],
    }
    queue_assign_context(stub_api, drivers=[unavailable])

    response = flask_client.get("/dispatch/9/assign")

    assert response.status_code == 200
    assert b"No eligible driver at Central" in response.data
    assert b"Assignment cannot be created yet" in response.data
    assert b'id="driver_id"' not in response.data
    assert b"Refresh availability" in response.data


def test_assign_get_has_distinct_empty_states(flask_client, stub_api):
    queue_assign_context(stub_api, vehicles=[])
    no_vehicle = flask_client.get("/dispatch/9/assign")
    queue_assign_context(stub_api, drivers=[])
    no_driver = flask_client.get("/dispatch/9/assign")

    assert b"No vehicle records available" in no_vehicle.data
    assert b"No driver records available" in no_driver.data


def test_assign_get_exposes_safe_availability_error(flask_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/dispatches/resource-intelligence",
        failure(500, "private SQL detail", "DATABASE_ERROR"),
    )

    response = flask_client.get("/dispatch/9/assign")

    assert response.status_code == 503
    assert b"private SQL detail" not in response.data
    assert b"could not complete" in response.data


def test_assign_get_handles_missing_order(flask_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/dispatches/resource-intelligence",
        failure(404, "Order not found", "ORDER_NOT_FOUND"),
    )

    response = flask_client.get("/dispatch/9/assign")

    assert response.status_code == 404
    assert b"Order not found" in response.data


def test_assign_post_validates_resource_selection_and_retains_values(flask_client, stub_api):
    queue_assign_context(stub_api)

    response = flask_client.post(
        "/dispatch/9/assign",
        data={"vehicle_id": "999", "driver_id": "4"},
    )

    assert response.status_code == 422
    assert b"Select both a vehicle and a driver" in response.data
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_assign_post_surfaces_business_error_and_preserves_choices(flask_client, stub_api):
    queue_assign_context(stub_api)
    stub_api.queue(
        "POST",
        "/api/v1/dispatches",
        failure(400, "Vehicle capacity is insufficient", "VEHICLE_CAPACITY_INSUFFICIENT"),
    )

    response = flask_client.post(
        "/dispatch/9/assign",
        data={"vehicle_id": "3", "driver_id": "4"},
    )

    assert response.status_code == 400
    assert b"Vehicle capacity is insufficient" in response.data
    assert b'id="vehicle-short-3"' in response.data
    assert b"checked" in response.data
    assert b'value="4" selected' in response.data


def test_assign_post_success_redirects_to_confirmation(flask_client, stub_api):
    queue_assign_context(stub_api)
    stub_api.queue(
        "POST",
        "/api/v1/dispatches",
        success({"assignment_id": 1, "order_id": 9}, 201),
    )

    response = flask_client.post(
        "/dispatch/9/assign",
        data={"vehicle_id": "3", "driver_id": "4"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dispatch/9/confirmation")
    assert stub_api.calls[-1]["json"] == {"order_id": 9, "vehicle_id": 3, "driver_id": 4}


def test_assign_page_blocks_pending_payment_in_get_and_post(flask_client, stub_api):
    blocker = "Payment and order confirmation must complete before resources can be assigned"
    queue_assign_context(
        stub_api,
        order_status="APPROVED_PENDING_PAYMENT",
        dispatch_ready=False,
        dispatch_blockers=[blocker],
    )
    page = flask_client.get("/dispatch/9/assign")
    queue_assign_context(
        stub_api,
        order_status="APPROVED_PENDING_PAYMENT",
        dispatch_ready=False,
        dispatch_blockers=[blocker],
    )
    submitted = flask_client.post("/dispatch/9/assign", data={"vehicle_id": "3", "driver_id": "4"})

    assert page.status_code == 200
    assert submitted.status_code == 409
    assert b"Dispatch readiness" in page.data
    assert blocker.encode() in page.data
    assert b"Create dispatch assignment" not in page.data
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_confirmation_success_and_missing_dispatch(flask_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success(
            {
                "order": order_data("DISPATCHED"),
                "assessment": None,
                "payment": {},
                "dispatch": {
                    "assignment": {"assignment_id": 1},
                    "vehicle": vehicle_data(),
                    "driver": driver_data(),
                    "shipment": {"shipment_id": 77},
                },
                "tracking": {},
            }
        ),
    )
    confirmed = flask_client.get("/dispatch/9/confirmation")
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles/9",
        success({"order": order_data("DISPATCHED"), "dispatch": {}, "payment": {}, "tracking": {}}),
    )
    missing = flask_client.get("/dispatch/9/confirmation")

    assert confirmed.status_code == 200
    assert b"Dispatch confirmed" in confirmed.data
    assert b"SHP-77" in confirmed.data or b"#77" in confirmed.data
    assert missing.status_code == 404
    assert b"No dispatch assignment" in missing.data
