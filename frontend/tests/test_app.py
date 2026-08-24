import importlib

from frontend import create_app


def test_app_factory_creates_flask_application(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "test",
            "API_CLIENT": stub_api,
        }
    )

    assert app.name == "frontend"


def test_all_blueprints_are_registered(flask_app) -> None:
    assert "orders" in flask_app.blueprints
    assert "main" in flask_app.blueprints
    assert "auth" in flask_app.blueprints
    assert "dashboard" in flask_app.blueprints
    assert "payments" in flask_app.blueprints
    assert "dispatch" in flask_app.blueprints
    assert "tracking" in flask_app.blueprints


def test_root_shows_landing_page_for_authenticated_user(flask_client) -> None:
    response = flask_client.get("/")

    assert response.status_code == 200
    assert b"SmartFleet" in response.data


def test_root_shows_landing_page_for_guest(guest_client) -> None:
    response = guest_client.get("/")

    assert response.status_code == 200
    assert b"SmartFleet" in response.data


def test_health_endpoint_is_public(guest_client) -> None:
    response = guest_client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_protected_route_redirects_guest_to_login(guest_client) -> None:
    response = guest_client.get("/orders")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_new_order_redirects_guest_to_login(guest_client) -> None:
    response = guest_client.get("/orders/new")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_configuration_overrides_work(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "override-key",
            "API_TIMEOUT_SECONDS": 3,
            "API_CLIENT": stub_api,
        }
    )

    assert app.config["SECRET_KEY"] == "override-key"
    assert app.config["API_TIMEOUT_SECONDS"] == 3


def test_module_entry_point_is_import_safe() -> None:
    module = importlib.import_module("frontend.__main__")

    assert callable(module.main)


def test_admin_completion_ui_route_is_registered(flask_app) -> None:
    rules = {rule.rule for rule in flask_app.url_map.iter_rules()}

    assert "/orders/<int:order_id>/complete" in rules
