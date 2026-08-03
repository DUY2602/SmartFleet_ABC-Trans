from frontend.api_client import ApiResult


def success(data, status_code=200):
    return ApiResult(True, status_code, data, "OK", None)


def failure(status_code, message, error_code):
    return ApiResult(False, status_code, None, message, error_code)


def order_data(order_id=1, status="PENDING_APPROVAL"):
    return {
        "order_id": order_id,
        "customer_id": 1,
        "status": status,
        "search_criteria_snapshot": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
        },
    }


def lifecycle(order=None, *, shipment=None, tracking=None, pod=None, payment=None, method=None):
    return {
        "order": order or order_data(),
        "assessment": None,
        "payment": {"method": method, "payment": payment, "receipt": None},
        "dispatch": {"assignment": None, "vehicle": None, "driver": None, "shipment": shipment},
        "tracking": {"shipment": shipment, "tracking": tracking, "pod": pod},
    }


def test_dashboard_redirects_guest_and_incomplete_session(guest_client):
    assert guest_client.get("/dashboard/").status_code == 302
    with guest_client.session_transaction() as browser_session:
        browser_session["user_id"] = 9
    assert guest_client.get("/dashboard/").status_code == 302


def test_customer_dashboard_loads_only_owned_orders(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles",
        success({"lifecycles": [lifecycle()]}),
    )

    response = customer_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Customer Action Centre" in response.data
    assert stub_api.calls[0]["params"] == {"customer_id": 1}


def test_admin_dashboard_loads_orders_without_customer_filter(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": [lifecycle()]}))

    response = flask_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Ready for dispatch" in response.data
    assert stub_api.calls[0]["params"] == {}


def test_dashboard_shows_safe_api_and_malformed_data_errors(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles",
        failure(500, "private database detail", "DATABASE_ERROR"),
    )
    failed = customer_client.get("/dashboard/")
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": "invalid"}))
    malformed = customer_client.get("/dashboard/")

    assert b"private database detail" not in failed.data
    assert b"temporarily unavailable" in failed.data
    assert b"could not be loaded" in malformed.data


def test_driver_dashboard_loads_assignments_and_has_role_safe_navigation(flask_app, stub_api):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": 1,
                "driver_id": 1,
                "user_name": "Driver One",
                "user_role": "driver",
            }
        )
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles",
        success(
            {
                "lifecycles": [
                    lifecycle(
                        order_data(status="DISPATCHED"),
                        shipment={"shipment_id": 77, "current_milestone": "PICKED_UP"},
                        payment={
                            "payment_id": 7,
                            "status": "PENDING",
                        },
                        method={"method_type": "COD"},
                    )
                ]
            }
        ),
    )

    response = client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Driver Action Centre" in response.data
    assert b"Open assignment" in response.data
    assert b'href="/orders/new"' not in response.data
    assert b'href="/account/"' not in response.data


def test_driver_dashboard_handles_missing_link_and_backend_failure(flask_app, stub_api):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update({"user_id": 8, "user_name": "Driver", "user_role": "driver"})
    missing_link = client.get("/dashboard/")
    with client.session_transaction() as browser_session:
        browser_session["driver_id"] = 8
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles",
        failure(500, "private", "DATABASE_ERROR"),
    )
    backend_failure = client.get("/dashboard/")

    assert b"not linked to a driver record" in missing_link.data
    assert b"temporarily unavailable" in backend_failure.data
    assert b"private" not in backend_failure.data


def test_dashboard_rejects_unknown_role(flask_app):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update({"user_id": 1, "user_name": "Unknown", "user_role": "auditor"})

    response = client.get("/dashboard/")

    assert response.status_code == 403
    assert b"role is not supported" in response.data


def test_admin_dashboard_prioritises_each_operational_queue(flask_client, stub_api):
    records = [
        lifecycle(
            order_data(2, "APPROVED_PENDING_PAYMENT"),
            payment={"payment_id": 2, "status": "FAILED"},
        ),
        lifecycle(order_data(3, "CONFIRMED_FOR_DISPATCH")),
        lifecycle(
            order_data(4, "DISPATCHED"),
            shipment={"shipment_id": 4, "current_milestone": "IN_TRANSIT"},
        ),
        lifecycle(
            order_data(5, "DISPATCHED"),
            shipment={"shipment_id": 5, "current_milestone": "DELIVERED"},
            payment={"payment_id": 5, "status": "PAID"},
        ),
    ]
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": records}))

    response = flask_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Review payment" in response.data
    assert b"Assign resources" in response.data
    assert b"Monitor shipment" in response.data
    assert b"Close completed order" in response.data
    assert b"Review POD state" in response.data


def test_customer_dashboard_shows_payment_tracking_and_completed_work(customer_client, stub_api):
    records = [
        lifecycle(order_data(6, "APPROVED_PENDING_PAYMENT")),
        lifecycle(
            order_data(7, "DISPATCHED"),
            shipment={"shipment_id": 7, "current_milestone": "IN_TRANSIT"},
        ),
        lifecycle(
            order_data(8, "COMPLETED"),
            shipment={"shipment_id": 8, "current_milestone": "DELIVERED"},
            pod={"pod_id": 8},
        ),
    ]
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": records}))

    response = customer_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Set up payment" in response.data
    assert b"Track shipment" in response.data
    assert b"View completed order" in response.data


def test_dashboard_uses_order_status_as_authority_over_stale_failed_payment(
    flask_client, stub_api
):
    record = lifecycle(
        order_data(6, "CONFIRMED_FOR_DISPATCH"),
        payment={"payment_id": 6, "status": "FAILED"},
    )
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": [record]}))

    response = flask_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Assign resources" in response.data
    assert b"Review payment" not in response.data


def test_admin_dashboard_prioritises_orders_ready_to_close(flask_client, stub_api):
    record = lifecycle(
        order_data(7, "DISPATCHED"),
        shipment={"shipment_id": 7, "current_milestone": "DELIVERED"},
        payment={"payment_id": 7, "status": "PAID"},
    )
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": [record]}))

    response = flask_client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Ready to close" in response.data
    assert b"Close completed order" in response.data
    assert b"Resource conflicts" not in response.data


def test_driver_dashboard_deduplicates_active_assignments_and_orders_next_actions(
    flask_app, stub_api
):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": 3,
                "driver_id": 3,
                "user_name": "Driver Three",
                "user_role": "driver",
            }
        )
    records = [
        lifecycle(
            order_data(9, "DISPATCHED"),
            shipment={"shipment_id": 9, "current_milestone": "PICKED_UP"},
            tracking={"tracking_id": 9},
        ),
        lifecycle(
            order_data(10, "DISPATCHED"),
            shipment={"shipment_id": 10, "current_milestone": "DELIVERED"},
            tracking={"tracking_id": 10},
        ),
        lifecycle(
            order_data(11, "COMPLETED"),
            shipment={"shipment_id": 11, "current_milestone": "DELIVERED"},
            tracking={"tracking_id": 11},
            pod={"pod_id": 11},
        ),
    ]
    stub_api.queue("GET", "/api/v1/order-lifecycles", success({"lifecycles": records}))

    response = client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Upload POD" in response.data
    assert b"update milestone" in response.data
    assert b"Review this assigned delivery record" in response.data


def test_driver_dashboard_never_offers_start_tracking_for_completed_order(
    flask_app, stub_api
) -> None:
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": 3,
                "driver_id": 3,
                "user_name": "Driver Three",
                "user_role": "driver",
            }
        )
    completed_without_tracking = lifecycle(
        order_data(12, "COMPLETED"),
        shipment={"shipment_id": 12, "current_milestone": "DELIVERED"},
    )
    stub_api.queue(
        "GET",
        "/api/v1/order-lifecycles",
        success({"lifecycles": [completed_without_tracking]}),
    )

    response = client.get("/dashboard/")

    assert response.status_code == 200
    assert b"Create the A4 tracking stream" not in response.data
    assert b"Review this assigned delivery record" in response.data
