from frontend.api_client import ApiResult


def success(data, status_code=200, message="OK"):
    return ApiResult(True, status_code, data, message, None)


def failure(status_code, message, error_code, data=None):
    return ApiResult(False, status_code, data, message, error_code)


def order_data(customer_id=1, status="APPROVED_PENDING_PAYMENT"):
    return {
        "order_id": 9,
        "customer_id": customer_id,
        "origin_branch_id": 1,
        "status": status,
        "search_criteria_snapshot": {
            "pickup_location": "District 1",
            "dropoff_location": "Thu Duc",
        },
    }


def queue_payment_page(stub_api, payment=None):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_id": 4, "order_id": 9, "method_type": "GATEWAY"}),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/payment",
        success({"payment": payment}),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/assessment",
        success({"estimated_price": "125.00"}),
    )


def test_gateway_success_is_recorded_as_paid(customer_client, stub_api):
    queue_payment_page(stub_api)
    stub_api.queue(
        "POST",
        "/api/v1/payments",
        success({"payment_id": 10, "status": "PAID"}, 201, "Payment created"),
    )

    response = customer_client.post(
        "/payments/9/process",
        data={"amount": "125.00"},
    )

    assert response.status_code == 302
    assert stub_api.calls[-1]["json"]["status"] == "PAID"


def test_failed_gateway_payment_can_be_retried(customer_client, stub_api):
    queue_payment_page(
        stub_api,
        {
            "payment_id": 10,
            "order_id": 9,
            "method_id": 4,
            "amount": "125.00",
            "status": "FAILED",
            "attempt_count": 1,
        },
    )
    stub_api.queue(
        "POST",
        "/api/v1/payments",
        success({"payment_id": 10, "status": "PAID"}, 201, "Payment retried"),
    )

    response = customer_client.post(
        "/payments/9/process",
        data={"amount": "125.00"},
    )

    assert response.status_code == 302
    assert stub_api.calls[-1]["json"]["status"] == "PAID"


def test_setup_payment_restricts_owner_and_shows_existing_method(
    customer_client, flask_client, stub_api
):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data(customer_id=2)))
    forbidden = customer_client.get("/payments/9/setup")
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    admin_forbidden = flask_client.get("/payments/9/setup")
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_id": 4, "order_id": 9, "method_type": "COD"}),
    )
    existing = customer_client.get("/payments/9/setup")

    assert forbidden.status_code == 403
    assert admin_forbidden.status_code == 403
    assert existing.status_code == 200
    assert b"already has a payment method" in existing.data


def test_setup_payment_handles_missing_method_and_backend_error(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        failure(404, "Not found", "PAYMENT_METHOD_NOT_FOUND"),
    )
    empty = customer_client.get("/payments/9/setup")
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        failure(500, "private SQL detail", "DATABASE_ERROR"),
    )
    failed = customer_client.get("/payments/9/setup")

    assert empty.status_code == 200
    assert b"Select a payment method" in empty.data
    assert failed.status_code == 503
    assert b"private SQL detail" not in failed.data


def test_setup_payment_redirects_when_order_is_not_awaiting_payment(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/orders/9",
        success(order_data(status="CONFIRMED_FOR_DISPATCH")),
    )

    response = customer_client.get("/payments/9/setup")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/orders/9/detail")
    assert len(stub_api.calls) == 1


def test_setup_payment_validates_and_retains_method(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    invalid = customer_client.post("/payments/9/setup", data={"method_type": "cash"})
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "POST",
        "/api/v1/payments/methods",
        failure(422, "Provider is unavailable", "VALIDATION_ERROR"),
    )
    backend = customer_client.post(
        "/payments/9/setup",
        data={"method_type": "GATEWAY"},
    )

    assert invalid.status_code == 422
    assert b"Select a valid payment method" in invalid.data
    assert backend.status_code == 422
    assert b"Provider is unavailable" in backend.data
    assert b'value="GATEWAY" required checked' in backend.data


def test_setup_payment_existing_conflict_redirects_to_process(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "POST",
        "/api/v1/payments/methods",
        failure(409, "Exists", "PAYMENT_METHOD_ALREADY_EXISTS"),
    )

    response = customer_client.post(
        "/payments/9/setup",
        data={"method_type": "COD"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/payments/9/process")


def test_process_payment_redirects_when_method_missing(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        failure(404, "Not found", "PAYMENT_METHOD_NOT_FOUND"),
    )

    response = customer_client.get("/payments/9/process")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/payments/9/setup")


def test_payment_order_database_failure_is_safe_service_error(customer_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/orders/9",
        failure(500, "private SQL detail", "DATABASE_ERROR"),
    )

    response = customer_client.get("/payments/9/process")

    assert response.status_code == 503
    assert b"private SQL detail" not in response.data


def test_process_payment_handles_aggregate_failure_and_invalid_amount(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_id": 4, "order_id": 9, "method_type": "GATEWAY"}),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/payment",
        failure(500, "private", "DATABASE_ERROR"),
    )
    failed = customer_client.get("/payments/9/process")
    queue_payment_page(stub_api)
    invalid = customer_client.post("/payments/9/process", data={"amount": "bad"})

    assert failed.status_code == 503
    assert b"private" not in failed.data
    assert invalid.status_code == 422
    assert b"Enter a valid payment amount" in invalid.data


def test_process_payment_prevents_duplicate_nonfailed_payment(customer_client, stub_api):
    queue_payment_page(stub_api, {"payment_id": 10, "status": "PAID"})

    response = customer_client.post("/payments/9/process", data={"amount": "125"})

    assert response.status_code == 302
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_pending_gateway_can_be_completed_without_duplicate_payment(customer_client, stub_api):
    queue_payment_page(
        stub_api,
        {
            "payment_id": 10,
            "order_id": 9,
            "method_id": 4,
            "amount": "125.00",
            "status": "PENDING",
            "attempt_count": 0,
        },
    )
    stub_api.queue(
        "PATCH",
        "/api/v1/payments/10/status",
        success({"payment_id": 10, "status": "PAID"}),
    )

    response = customer_client.post("/payments/9/process", data={"amount": "125.00"})

    assert response.status_code == 302
    assert stub_api.calls[-1]["method"] == "PATCH"
    assert stub_api.calls[-1]["json"] == {"status": "PAID"}
    assert not any(call["method"] == "POST" for call in stub_api.calls)


def test_pending_gateway_page_explains_dispatch_is_locked(customer_client, stub_api):
    queue_payment_page(
        stub_api,
        {
            "payment_id": 10,
            "order_id": 9,
            "method_id": 4,
            "amount": "125.00",
            "status": "PENDING",
            "attempt_count": 0,
        },
    )

    response = customer_client.get("/payments/9/process")

    assert response.status_code == 200
    assert b"Payment authorization is incomplete" in response.data
    assert b"dispatch remains locked" in response.data
    assert b"Complete payment authorization" in response.data


def test_third_gateway_failure_has_terminal_message(customer_client, stub_api):
    queue_payment_page(
        stub_api,
        {"payment_id": 10, "status": "FAILED", "attempt_count": 2},
    )
    stub_api.queue(
        "POST",
        "/api/v1/payments",
        success({"payment_id": 10, "status": "FAILED", "attempt_count": 3}, 201),
    )

    response = customer_client.post(
        "/payments/9/process",
        data={"amount": "125", "simulate_failure": "yes"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    with customer_client.session_transaction() as browser_session:
        flashes = browser_session["_flashes"]
    assert "third gateway attempt failed" in flashes[-1][1].lower()


def test_receipt_owner_validation_and_creation(customer_client, stub_api):
    payment = {
        "payment_id": 10,
        "order_id": 9,
        "amount": "125",
        "status": "PAID",
    }
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({"payment": payment}))
    stub_api.queue(
        "GET",
        "/api/v1/payments/10/receipt",
        failure(404, "Not found", "RECEIPT_NOT_FOUND"),
    )
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_type": "GATEWAY"}),
    )
    invalid = customer_client.post("/payments/9/receipt", data={"receipt_reference": ""})
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({"payment": payment}))
    stub_api.queue(
        "GET",
        "/api/v1/payments/10/receipt",
        failure(404, "Not found", "RECEIPT_NOT_FOUND"),
    )
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_type": "GATEWAY"}),
    )
    stub_api.queue(
        "POST",
        "/api/v1/payments/10/receipt",
        success({"receipt_id": 3}, 201),
    )
    created = customer_client.post(
        "/payments/9/receipt",
        data={"receipt_reference": "INV-2026-001"},
    )

    assert invalid.status_code == 422
    assert b"Enter a receipt reference" in invalid.data
    assert created.status_code == 302
    assert stub_api.calls[-1]["path"] == "/api/v1/payments/10/receipt"


def test_receipt_blocks_other_customer(customer_client, stub_api):
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data(customer_id=2)))

    response = customer_client.get("/payments/9/receipt")

    assert response.status_code == 403
    assert len(stub_api.calls) == 1


def test_receipt_load_failure_does_not_offer_create_action(customer_client, stub_api):
    payment = {
        "payment_id": 10,
        "order_id": 9,
        "amount": "125",
        "status": "PAID",
    }
    stub_api.queue("GET", "/api/v1/orders/9", success(order_data()))
    stub_api.queue("GET", "/api/v1/orders/9/payment", success({"payment": payment}))
    stub_api.queue(
        "GET",
        "/api/v1/payments/10/receipt",
        failure(500, "private receipt query", "DATABASE_ERROR"),
    )
    stub_api.queue(
        "GET",
        "/api/v1/payments/methods/order/9",
        success({"method_type": "GATEWAY"}),
    )

    response = customer_client.get("/payments/9/receipt")

    assert response.status_code == 503
    assert b"private receipt query" not in response.data
    assert b"Issue receipt" not in response.data


def test_confirm_cod_rejects_wrong_method_and_confirms_pending(flask_client, stub_api):
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/payment",
        success(
            {
                "method": {"method_type": "POSTPAID"},
                "payment": {"payment_id": 10, "status": "PENDING"},
            }
        ),
    )
    wrong_method = flask_client.post("/payments/9/confirm-cod")
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/payment",
        success(
            {
                "method": {"method_type": "COD"},
                "payment": {"payment_id": 10, "status": "PENDING"},
            }
        ),
    )
    stub_api.queue(
        "PATCH",
        "/api/v1/payments/10/status",
        success({"payment_id": 10, "status": "PAID"}),
    )
    confirmed = flask_client.post("/payments/9/confirm-cod")

    assert wrong_method.status_code == 302
    assert not any(call["method"] == "PATCH" for call in stub_api.calls[:-1])
    assert confirmed.status_code == 302
    assert stub_api.calls[-1]["json"] == {"status": "PAID"}


def test_driver_can_confirm_only_assigned_cod(flask_app, stub_api):
    client = flask_app.test_client()
    with client.session_transaction() as browser_session:
        browser_session.update(
            {
                "user_id": 4,
                "driver_id": 4,
                "user_name": "Driver Four",
                "user_role": "driver",
            }
        )
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/dispatch",
        success({"driver": {"driver_id": 3}}),
    )
    forbidden = client.post("/payments/9/confirm-cod")
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/dispatch",
        success({"driver": {"driver_id": 4}}),
    )
    stub_api.queue(
        "GET",
        "/api/v1/orders/9/payment",
        success(
            {
                "method": {"method_type": "COD"},
                "payment": {"payment_id": 10, "status": "PENDING"},
            }
        ),
    )
    stub_api.queue(
        "PATCH",
        "/api/v1/payments/10/status",
        success({"payment_id": 10, "status": "PAID"}),
    )
    allowed = client.post("/payments/9/confirm-cod")

    assert forbidden.status_code == 403
    assert allowed.status_code == 302
    assert allowed.headers["Location"].endswith("/tracking/9")
