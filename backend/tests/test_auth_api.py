def test_driver_login_returns_driver_id(api_client):
    response = api_client.post(
        "/api/v1/auth/login",
        json={
            "email": "driver1@smartfleet.vn",
            "password": "password",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["role"] == "driver"
    assert response.json()["data"]["driver_id"] == 1


def test_invalid_driver_password_is_rejected(api_client):
    response = api_client.post(
        "/api/v1/auth/login",
        json={
            "email": "driver1@smartfleet.vn",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401
    assert response.json()["error_code"] == "INVALID_CREDENTIALS"
