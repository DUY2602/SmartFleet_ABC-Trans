from backend.app.core.enums import MethodType, OrderStatus, PaymentStatus

PAYMENT_METHODS_URL = "/api/v1/payments/methods"
PAYMENTS_URL = "/api/v1/payments"


class TestCreatePaymentMethodApi:
    def test_creates_method(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=1)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 1,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["order_id"] == 1
        assert data["data"]["method_type"] == MethodType.GATEWAY.value

    def test_409_on_duplicate_method(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=1)
        api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 1,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 1,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        assert resp.status_code == 409
        assert resp.json()["error_code"] == "PAYMENT_METHOD_ALREADY_EXISTS"

    def test_404_on_missing_order(self, api_client):
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 999,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        assert resp.status_code == 404

    def test_422_on_invalid_body(self, api_client):
        resp = api_client.post(PAYMENT_METHODS_URL, json={})
        assert resp.status_code == 422


class TestCreatePaymentApi:
    def test_gateway_paid_returns_201(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=10, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 10,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        method = resp.json()["data"]

        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 10,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PAID.value,
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["status"] == PaymentStatus.PAID.value

    def test_400_on_invalid_order_state(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=99, status=OrderStatus.PENDING_APPROVAL.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 99,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        method = resp.json()["data"]

        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 99,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PAID.value,
            },
        )
        assert resp.status_code == 400
        assert resp.json()["error_code"] == "ORDER_NOT_PAYABLE"


class TestUpdatePaymentStatusApi:
    def test_cod_verify(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=20, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 20,
                "method_type": MethodType.COD.value,
            },
        )
        method = resp.json()["data"]
        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 20,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PENDING.value,
            },
        )
        payment = resp.json()["data"]

        resp = api_client.patch(
            f"{PAYMENTS_URL}/{payment['payment_id']}/status",
            json={
                "status": PaymentStatus.PAID.value,
            },
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == PaymentStatus.PAID.value

    def test_404_when_payment_does_not_exist(self, api_client):
        resp = api_client.patch(
            f"{PAYMENTS_URL}/9999/status",
            json={
                "status": PaymentStatus.PAID.value,
            },
        )
        assert resp.status_code == 404


class TestCreateReceiptApi:
    def test_creates_receipt(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=30, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 30,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        method = resp.json()["data"]
        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 30,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PAID.value,
            },
        )
        payment = resp.json()["data"]

        resp = api_client.post(
            f"{PAYMENTS_URL}/{payment['payment_id']}/receipt",
            json={
                "receipt_reference": "REC-API-001",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["data"]["receipt_reference"] == "REC-API-001"

    def test_409_on_duplicate_receipt(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=31, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 31,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        method = resp.json()["data"]
        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 31,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PAID.value,
            },
        )
        payment = resp.json()["data"]
        api_client.post(
            f"{PAYMENTS_URL}/{payment['payment_id']}/receipt",
            json={
                "receipt_reference": "REC-API-002",
            },
        )
        resp = api_client.post(
            f"{PAYMENTS_URL}/{payment['payment_id']}/receipt",
            json={
                "receipt_reference": "REC-API-002",
            },
        )
        assert resp.status_code == 409


class TestGetPaymentApi:
    def test_returns_payment(self, api_client, fake_supabase):
        fake_supabase.add_order(order_id=40, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        resp = api_client.post(
            PAYMENT_METHODS_URL,
            json={
                "order_id": 40,
                "method_type": MethodType.GATEWAY.value,
            },
        )
        method = resp.json()["data"]
        resp = api_client.post(
            PAYMENTS_URL,
            json={
                "order_id": 40,
                "method_id": method["method_id"],
                "amount": "100.00",
                "status": PaymentStatus.PAID.value,
            },
        )
        payment = resp.json()["data"]

        resp = api_client.get(f"{PAYMENTS_URL}/{payment['payment_id']}")
        assert resp.status_code == 200
        assert resp.json()["data"]["order_id"] == 40

    def test_404_when_no_payment(self, api_client):
        resp = api_client.get(f"{PAYMENTS_URL}/999")
        assert resp.status_code == 404
