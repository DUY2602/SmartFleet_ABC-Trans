import re

from frontend.api_client import ApiResult


def success(data, status_code=200):
    return ApiResult(True, status_code, data, "OK", None)


def command_navigation(response_data: bytes) -> bytes:
    match = re.search(
        rb'<nav class="sf-command-nav[^>]*>(.*?)</nav>',
        response_data,
        flags=re.DOTALL,
    )
    assert match is not None
    return match.group(1)


def test_public_surface_demonstrates_the_connected_a1_a4_mechanism(guest_client):
    response = guest_client.get("/")

    assert response.status_code == 200
    assert b"One shipment." in response.data
    assert b"Four controlled stages." in response.data
    assert b"Illustrative state only" in response.data
    for area in (b"Order &amp; assessment", b"Payment", b"Dispatch", b"Tracking &amp; POD"):
        assert area in response.data


def test_customer_command_navigation_is_role_safe(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    response = customer_client.get("/dashboard/")
    navigation = command_navigation(response.data)

    assert b"A1 Orders" in navigation
    assert b"A2 Payment" in navigation
    assert b"A4 Tracking" in navigation
    assert b"A3 Dispatch" not in navigation


def test_admin_command_navigation_exposes_all_four_business_areas(flask_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    response = flask_client.get("/dashboard/")
    navigation = command_navigation(response.data)

    expected_labels = (b"A1 Orders", b"A2 Payment", b"A3 Dispatch", b"A4 Tracking")
    assert all(label in navigation for label in expected_labels)


def test_driver_command_navigation_omits_customer_and_admin_routes(flask_app, stub_api):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": 4,
                "driver_id": 4,
                "user_name": "Driver",
                "user_role": "driver",
            }
        )
    stub_api.queue("GET", "/api/v1/dispatches/driver/4/assignments", success([]))

    response = client.get("/dashboard/")
    navigation = command_navigation(response.data)

    assert b"Assigned deliveries" in navigation
    assert b"/orders" not in navigation
    assert b"A3 Dispatch" not in navigation


def test_stage_rail_promotes_shipment_id_after_dispatch(flask_app):
    macro = flask_app.jinja_env.get_template(
        "components/stage_rail.html"
    ).module.shipment_stage_rail

    rendered = macro(
        order={"order_id": 12, "status": "COMPLETED"},
        shipment={"shipment_id": 4},
        active="a4",
    )

    assert "SHP-4" in rendered
    assert "ORD-12" not in rendered


def test_payment_stage_rail_uses_payment_id_for_existing_payment(flask_app):
    macro = flask_app.jinja_env.get_template(
        "components/stage_rail.html"
    ).module.shipment_stage_rail

    rendered = macro(
        order={"order_id": 12, "status": "APPROVED_PENDING_PAYMENT"},
        payment={"payment_id": 8},
        active="a2",
    )

    assert "PAY-8" in rendered
    assert "ORD-12" not in rendered
