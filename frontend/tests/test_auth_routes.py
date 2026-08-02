from frontend import create_app
from frontend.api_client import ApiResult


def success(data, status_code=200, message="OK"):
    return ApiResult(True, status_code, data, message, None)


def failure(status_code, message, error_code, data=None):
    return ApiResult(False, status_code, data, message, error_code)


def test_login_page_and_authenticated_redirect(guest_client, flask_client):
    response = guest_client.get("/login")
    authenticated = flask_client.get("/login")

    assert response.status_code == 200
    assert b"Sign in" in response.data
    assert authenticated.status_code == 302
    assert "/dashboard/" in authenticated.headers["Location"]


def test_login_requires_both_fields(guest_client, stub_api):
    response = guest_client.post("/login", data={"email": "", "password": ""})

    assert response.status_code == 200
    assert b"Email and password are required" in response.data
    assert stub_api.calls == []


def test_login_maps_known_authentication_failures(guest_client, stub_api):
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        failure(404, "private", "ACCOUNT_NOT_FOUND"),
    )
    response = guest_client.post(
        "/login",
        data={"email": "missing@example.vn", "password": "password"},
    )
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        failure(401, "private", "INVALID_CREDENTIALS"),
    )
    wrong_password = guest_client.post(
        "/login",
        data={"email": "user@example.vn", "password": "wrong"},
    )

    assert b"Account not found" in response.data
    assert b"Incorrect password" in wrong_password.data
    assert b"private" not in response.data + wrong_password.data


def test_login_hides_backend_failure_and_rejects_malformed_success(guest_client, stub_api):
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        failure(500, "database connection detail", "DATABASE_ERROR"),
    )
    backend_failure = guest_client.post(
        "/login",
        data={"email": "user@example.vn", "password": "password"},
    )
    stub_api.queue("POST", "/api/v1/auth/login", success({"role": "admin"}))
    malformed = guest_client.post(
        "/login",
        data={"email": "admin@example.vn", "password": "password"},
    )

    assert b"database connection detail" not in backend_failure.data
    assert b"could not complete" in backend_failure.data
    assert malformed.status_code == 503
    assert b"invalid response" in malformed.data


def test_login_establishes_customer_and_driver_sessions(guest_client, stub_api):
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        success({"user_id": 1, "name": "Customer", "role": "customer"}),
    )
    response = guest_client.post(
        "/login",
        data={"email": "customer@example.vn", "password": "password"},
    )

    assert response.status_code == 302
    with guest_client.session_transaction() as browser_session:
        assert browser_session["user_id"] == 1
        assert browser_session["user_role"] == "customer"

    guest_client.post("/logout")
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        success(
            {
                "user_id": 4,
                "driver_id": 4,
                "name": "Driver",
                "role": "driver",
            }
        ),
    )
    driver_response = guest_client.post(
        "/login",
        data={"email": "driver@example.vn", "password": "password"},
    )

    assert driver_response.status_code == 302
    with guest_client.session_transaction() as browser_session:
        assert browser_session["driver_id"] == 4


def test_login_rejects_driver_without_driver_id(guest_client, stub_api):
    stub_api.queue(
        "POST",
        "/api/v1/auth/login",
        success({"user_id": 4, "name": "Driver", "role": "driver"}),
    )

    response = guest_client.post(
        "/login",
        data={"email": "driver@example.vn", "password": "password"},
    )

    assert response.status_code == 503
    with guest_client.session_transaction() as browser_session:
        assert "user_id" not in browser_session


def test_registration_local_and_backend_validation(guest_client, stub_api):
    local = guest_client.post(
        "/register",
        data={"name": "", "email": "bad", "password": "123"},
    )
    stub_api.queue(
        "POST",
        "/api/v1/customers",
        failure(
            422,
            "Request validation failed",
            "VALIDATION_ERROR",
            [{"loc": ["body", "email"], "msg": "Email already exists"}],
        ),
    )
    backend = guest_client.post(
        "/register",
        data={"name": "Test User", "email": "test@example.vn", "password": "valid"},
    )

    assert local.status_code == 422
    assert b"Full name is required" in local.data
    assert b"valid email" in local.data
    assert b"at least 4 characters" in local.data
    assert backend.status_code == 422
    assert b"Email already exists" in backend.data


def test_registration_hides_database_detail(guest_client, stub_api):
    stub_api.queue(
        "POST",
        "/api/v1/customers",
        failure(500, "private SQL detail", "DATABASE_ERROR"),
    )

    response = guest_client.post(
        "/register",
        data={"name": "Test User", "email": "test@example.vn", "password": "valid"},
    )

    assert response.status_code == 422
    assert b"private SQL detail" not in response.data
    assert b"could not create" in response.data


def test_logout_clears_session(flask_client):
    response = flask_client.post("/logout")

    assert response.status_code == 302
    with flask_client.session_transaction() as browser_session:
        assert "user_id" not in browser_session
        assert "user_role" not in browser_session


def test_register_get_and_authenticated_redirect(guest_client, flask_client):
    register = guest_client.get("/register")
    authenticated = flask_client.get("/register")

    assert register.status_code == 200
    assert b"Create your account" in register.data
    assert authenticated.status_code == 302


def test_login_rejects_non_object_success_and_retains_email(guest_client, stub_api):
    stub_api.queue("POST", "/api/v1/auth/login", success(["invalid"]))

    response = guest_client.post(
        "/login",
        data={"email": "keep@example.vn", "password": "password"},
    )

    assert response.status_code == 200
    assert b"invalid response" in response.data
    assert b'value="keep@example.vn"' in response.data


def test_auth_mutations_reject_missing_csrf(stub_api):
    app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "testing",
            "SECRET_KEY": "csrf-auth-test",
            "CSRF_ENABLED": True,
            "API_CLIENT": stub_api,
        }
    )
    client = app.test_client()

    assert client.post("/login", data={"email": "a@b.vn", "password": "x"}).status_code == 400
    assert (
        client.post(
            "/register",
            data={"name": "A", "email": "a@b.vn", "password": "valid"},
        ).status_code
        == 400
    )
    with client.session_transaction() as browser_session:
        browser_session.update({"user_id": 1, "user_name": "Admin", "user_role": "admin"})
    assert client.post("/logout").status_code == 400
