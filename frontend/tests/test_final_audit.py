from typing import Any

from frontend import create_app
from frontend.api_client import ApiResult


def success(data: dict[str, Any], status_code: int = 200) -> ApiResult:
    return ApiResult(True, status_code, data, "OK", None)


def test_non_development_sessions_require_secure_cookie(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "production",
            "SECRET_KEY": "configured-production-secret",
            "API_CLIENT": stub_api,
        }
    )

    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_explicit_secure_cookie_override_is_respected(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "production",
            "SECRET_KEY": "configured-production-secret",
            "SESSION_COOKIE_SECURE": False,
            "API_CLIENT": stub_api,
        }
    )

    assert app.config["SESSION_COOKIE_SECURE"] is False


def _login_admin(client):
    with client.session_transaction() as s:
        s["user_id"] = 100
        s["user_name"] = "System Admin"
        s["user_role"] = "admin"


def test_missing_and_invalid_csrf_tokens_block_state_changes(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "csrf-test-key",
            "CSRF_ENABLED": True,
            "API_CLIENT": stub_api,
        }
    )
    client = app.test_client()
    _login_admin(client)

    assert client.post("/orders/1/assess").status_code == 400
    with client.session_transaction() as browser_session:
        browser_session["_csrf_token"] = "expected-token"
    response = client.post("/orders/1/assess", data={"csrf_token": "wrong-token"})

    assert response.status_code == 400
    assert b"form expired" in response.data
    assert stub_api.calls == []


def test_valid_csrf_token_allows_assessment_post(stub_api) -> None:
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "csrf-test-key",
            "CSRF_ENABLED": True,
            "API_CLIENT": stub_api,
        }
    )
    client = app.test_client()
    _login_admin(client)
    stub_api.queue("POST", "/api/v1/orders/1/assess", success({"order_id": 1}))
    with client.session_transaction() as browser_session:
        browser_session["_csrf_token"] = "expected-token"

    response = client.post("/orders/1/assess", data={"csrf_token": "expected-token"})

    assert response.status_code == 302
    assert stub_api.calls[0]["path"] == "/api/v1/orders/1/assess"


def test_created_customer_session_is_bounded(guest_client, stub_api) -> None:
    for customer_id in range(10, 21):
        stub_api.queue(
            "POST",
            "/api/v1/customers",
            success(
                {
                    "customer_id": customer_id,
                    "name": f"Customer {customer_id}",
                    "account_class": "B2B",
                    "credit_limit": 999999,
                },
                201,
            ),
        )
        response = guest_client.post(
            "/register",
            data={
                "name": f"Customer {customer_id}",
                "email": f"cust{customer_id}@example.vn",
            },
        )
        assert response.status_code == 302

    with guest_client.session_transaction() as browser_session:
        customers = browser_session.get("created_customers", [])

    assert len(customers) == 10
    assert all(c.get("email") for c in customers)


def test_invalid_recent_order_filters_are_not_forwarded(flask_client, stub_api) -> None:
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    response = flask_client.get("/orders?customer_id=-2&status=NOT_A_STATUS")

    assert response.status_code == 200
    assert b"Select a valid order status" in response.data
    assert stub_api.calls[0]["params"] is None


def test_malformed_order_snapshot_does_not_crash_recent_orders(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        success(
            {
                "orders": [
                    {
                        "order_id": 1,
                        "customer_id": 1,
                        "origin_branch_id": 1,
                        "status": "PENDING_APPROVAL",
                        "search_criteria_snapshot": None,
                        "created_at": "2026-07-22T00:00:00+00:00",
                    }
                ]
            }
        ),
    )

    response = flask_client.get("/orders")

    assert response.status_code == 200
    assert b"Pending assessment" in response.data


def test_backend_500_uses_safe_frontend_message(flask_client, stub_api) -> None:
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        ApiResult(False, 500, None, "private database detail", "DATABASE_ERROR"),
    )

    response = flask_client.get("/orders")

    assert response.status_code == 503
    assert b"could not complete this request" in response.data
    assert b"private database detail" not in response.data


def test_unexpected_frontend_exception_renders_safe_page(stub_api) -> None:
    app = create_app(
        {
            "TESTING": False,
            "APP_ENV": "testing",
            "SECRET_KEY": "safe-error-test",
            "API_CLIENT": stub_api,
        }
    )

    @app.get("/_audit/unexpected")
    def unexpected():
        raise RuntimeError("private frontend exception")

    response = app.test_client().get("/_audit/unexpected")

    assert response.status_code == 500
    assert b"private frontend exception" not in response.data
    assert b"Something went wrong" in response.data
