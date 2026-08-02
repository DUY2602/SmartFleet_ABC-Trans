from frontend.api_client import ApiResult


def success(data, status_code=200):
    return ApiResult(True, status_code, data, "OK", None)


def failure(status_code, message, error_code):
    return ApiResult(False, status_code, None, message, error_code)


def test_customer_account_shows_profile_and_recent_orders(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/customers/1",
        success(
            {
                "customer_id": 1,
                "name": "Nguyen Minh Anh",
                "email": "minhanh@example.vn",
                "account_class": "INDIVIDUAL",
                "credit_limit": "5000000",
                "created_at": "2026-07-01T10:00:00+00:00",
                "updated_at": "2026-07-02T10:00:00+00:00",
            }
        ),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        success(
            {
                "orders": [
                    {
                        "order_id": 9,
                        "status": "DISPATCHED",
                        "created_at": "2026-07-03T10:00:00+00:00",
                        "search_criteria_snapshot": {
                            "pickup_location": "District 1",
                            "dropoff_location": "Thu Duc",
                        },
                    }
                ]
            }
        ),
    )

    response = customer_client.get("/account/")

    assert response.status_code == 200
    assert b"minhanh@example.vn" in response.data
    assert b"District 1" in response.data
    assert b"/tracking/9" in response.data
    assert stub_api.calls[-1]["params"] == {"customer_id": 1}


def test_customer_account_has_clear_empty_state(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/customers/1",
        success(
            {
                "customer_id": 1,
                "name": "Nguyen Minh Anh",
                "email": "minhanh@example.vn",
                "account_class": "INDIVIDUAL",
                "credit_limit": 0,
            }
        ),
    )
    stub_api.queue("GET", "/api/v1/orders", success({"orders": []}))

    response = customer_client.get("/account/")

    assert response.status_code == 200
    assert b"No orders yet" in response.data
    assert b"Create order" in response.data


def test_customer_account_hides_backend_details(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/customers/1",
        failure(500, "private SQL detail", "DATABASE_ERROR"),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders",
        failure(500, "another private detail", "DATABASE_ERROR"),
    )

    response = customer_client.get("/account/")

    assert response.status_code == 200
    assert b"Account data unavailable" in response.data
    assert b"private SQL detail" not in response.data
    assert b"another private detail" not in response.data


def test_account_rejects_admin_and_redirects_guest(flask_client, guest_client):
    forbidden = flask_client.get("/account/")
    redirected = guest_client.get("/account/")

    assert forbidden.status_code == 403
    assert redirected.status_code == 302
    assert "/login" in redirected.headers["Location"]
