from decimal import Decimal

import pytest

from backend.app.core.enums import MethodType, OrderStatus, PaymentStatus
from backend.app.core.exceptions import BusinessError
from backend.app.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentMethodCreateRequest,
    ReceiptCreateRequest,
)
from backend.app.services.payment_service import PaymentService


def _payment_method_req(order_id=1, method_type=MethodType.GATEWAY):
    return PaymentMethodCreateRequest(
        order_id=order_id,
        method_type=method_type,
    )


def _payment_req(order_id=1, method_id=1, amount=Decimal("100"), status=PaymentStatus.PAID):
    return PaymentCreateRequest(
        order_id=order_id,
        method_id=method_id,
        amount=amount,
        status=status,
    )


class TestCreatePaymentMethod:
    def test_creates_method_for_valid_order(self, fake_supabase):
        fake_supabase.add_order(
            order_id=1, status=OrderStatus.APPROVED_PENDING_PAYMENT.value
        )
        request = _payment_method_req()

        method = PaymentService.create_payment_method(fake_supabase, request)

        assert method.order_id == 1
        assert method.method_type == MethodType.GATEWAY

    def test_raises_404_when_order_not_found(self, fake_supabase):
        request = _payment_method_req(order_id=999)

        try:
            PaymentService.create_payment_method(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "ORDER_NOT_FOUND"

    def test_raises_409_when_method_already_exists(self, fake_supabase):
        fake_supabase.add_order(
            order_id=1, status=OrderStatus.APPROVED_PENDING_PAYMENT.value
        )
        request = _payment_method_req()
        PaymentService.create_payment_method(fake_supabase, request)

        try:
            PaymentService.create_payment_method(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "PAYMENT_METHOD_ALREADY_EXISTS"

    def test_rejects_method_setup_before_assessment_approval(self, fake_supabase):
        fake_supabase.add_order(order_id=2, status=OrderStatus.PENDING_APPROVAL.value)

        with pytest.raises(BusinessError) as error:
            PaymentService.create_payment_method(
                fake_supabase, _payment_method_req(order_id=2)
            )

        assert error.value.status_code == 409
        assert error.value.error_code == "ORDER_NOT_PAYABLE"


class TestCreatePaymentGateway:
    def test_gateway_paid_marks_order_confirmed(self, fake_supabase):
        fake_supabase.add_order(order_id=10, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=10)
        )
        request = _payment_req(order_id=10, method_id=method.method_id)

        payment = PaymentService.create_payment(fake_supabase, request)

        assert payment.status == PaymentStatus.PAID
        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 10)
        assert order_row["status"] == OrderStatus.CONFIRMED_FOR_DISPATCH.value

    def test_gateway_pending_does_not_confirm_order(self, fake_supabase):
        fake_supabase.add_order(order_id=11, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=11)
        )
        request = _payment_req(
            order_id=11, method_id=method.method_id, status=PaymentStatus.PENDING
        )

        PaymentService.create_payment(fake_supabase, request)

        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 11)
        assert order_row["status"] == OrderStatus.APPROVED_PENDING_PAYMENT.value


class TestCreatePaymentCOD:
    def test_cod_confirms_order_on_creation(self, fake_supabase):
        fake_supabase.add_order(order_id=20, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=20, method_type=MethodType.COD)
        )
        request = _payment_req(
            order_id=20, method_id=method.method_id, status=PaymentStatus.PENDING
        )

        PaymentService.create_payment(fake_supabase, request)

        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 20)
        assert order_row["status"] == OrderStatus.CONFIRMED_FOR_DISPATCH.value

    def test_cod_verify_updates_status_and_confirms_order(self, fake_supabase):
        fake_supabase.add_order(order_id=21, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=21, method_type=MethodType.COD)
        )
        request = _payment_req(
            order_id=21, method_id=method.method_id, status=PaymentStatus.PENDING
        )
        payment = PaymentService.create_payment(fake_supabase, request)

        updated = PaymentService.update_payment_status(
            fake_supabase, payment.payment_id, PaymentStatus.PAID
        )

        assert updated.status == PaymentStatus.PAID
        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 21)
        assert order_row["status"] == OrderStatus.CONFIRMED_FOR_DISPATCH.value

    def test_cod_settlement_does_not_regress_dispatched_order(self, fake_supabase):
        fake_supabase.add_order(order_id=22, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=22, method_type=MethodType.COD)
        )
        payment = PaymentService.create_payment(
            fake_supabase,
            _payment_req(
                order_id=22,
                method_id=method.method_id,
                status=PaymentStatus.PENDING,
            ),
        )
        order_row = fake_supabase.find("orders", "order_id", 22)
        order_row["status"] = OrderStatus.DISPATCHED.value

        PaymentService.update_payment_status(fake_supabase, payment.payment_id, PaymentStatus.PAID)

        assert order_row["status"] == OrderStatus.DISPATCHED.value

    def test_cod_settlement_after_pod_completes_order(self, fake_supabase):
        fake_supabase.add_order(order_id=23, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=23, method_type=MethodType.COD)
        )
        payment = PaymentService.create_payment(
            fake_supabase,
            _payment_req(
                order_id=23,
                method_id=method.method_id,
                status=PaymentStatus.PENDING,
            ),
        )
        order_row = fake_supabase.find("orders", "order_id", 23)
        order_row["status"] = OrderStatus.DISPATCHED.value
        shipment = fake_supabase.add_shipment(order_id=23, milestone="DELIVERED")
        fake_supabase.add_pod(shipment_id=shipment["shipment_id"])

        PaymentService.update_payment_status(fake_supabase, payment.payment_id, PaymentStatus.PAID)

        assert order_row["status"] == OrderStatus.COMPLETED.value


class TestCreatePaymentPostpaid:
    def test_postpaid_pending_confirms_order_for_dispatch(self, fake_supabase):
        fake_supabase.add_order(order_id=30, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=30, method_type=MethodType.POSTPAID)
        )
        request = _payment_req(
            order_id=30, method_id=method.method_id, status=PaymentStatus.PENDING
        )

        PaymentService.create_payment(fake_supabase, request)

        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 30)
        assert order_row["status"] == OrderStatus.CONFIRMED_FOR_DISPATCH.value


class TestPaymentRetryLogic:
    def test_first_failure_does_not_reject_order(self, fake_supabase):
        fake_supabase.add_order(order_id=40, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=40)
        )
        request = _payment_req(order_id=40, method_id=method.method_id, status=PaymentStatus.FAILED)

        payment = PaymentService.create_payment(fake_supabase, request)

        assert payment.attempt_count == 1
        order_row = next(r for r in fake_supabase.tables["orders"] if r["order_id"] == 40)
        assert order_row["status"] == OrderStatus.APPROVED_PENDING_PAYMENT.value

    def test_failed_payment_sets_attempt_count(self, fake_supabase):
        fake_supabase.add_order(order_id=41, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=41)
        )
        request = _payment_req(order_id=41, method_id=method.method_id, status=PaymentStatus.FAILED)

        payment = PaymentService.create_payment(fake_supabase, request)

        assert payment.attempt_count == 1
        assert payment.status == PaymentStatus.FAILED

    def test_gateway_can_succeed_after_failed_attempt(self, fake_supabase):
        fake_supabase.add_order(
            order_id=42,
            status=OrderStatus.APPROVED_PENDING_PAYMENT.value,
        )
        method = PaymentService.create_payment_method(
            fake_supabase,
            _payment_method_req(order_id=42),
        )
        failed_request = _payment_req(
            order_id=42,
            method_id=method.method_id,
            status=PaymentStatus.FAILED,
        )
        first = PaymentService.create_payment(fake_supabase, failed_request)

        successful_request = _payment_req(
            order_id=42,
            method_id=method.method_id,
            status=PaymentStatus.PAID,
        )
        retried = PaymentService.create_payment(fake_supabase, successful_request)

        assert retried.payment_id == first.payment_id
        assert retried.status == PaymentStatus.PAID
        assert retried.attempt_count == 1
        order_row = fake_supabase.find("orders", "order_id", 42)
        assert order_row["status"] == OrderStatus.CONFIRMED_FOR_DISPATCH.value

    def test_third_gateway_failure_rejects_order(self, fake_supabase):
        fake_supabase.add_order(
            order_id=43,
            status=OrderStatus.APPROVED_PENDING_PAYMENT.value,
        )
        method = PaymentService.create_payment_method(
            fake_supabase,
            _payment_method_req(order_id=43),
        )
        request = _payment_req(
            order_id=43,
            method_id=method.method_id,
            status=PaymentStatus.FAILED,
        )

        PaymentService.create_payment(fake_supabase, request)
        PaymentService.create_payment(fake_supabase, request)
        payment = PaymentService.create_payment(fake_supabase, request)

        assert payment.attempt_count == 3
        order_row = fake_supabase.find("orders", "order_id", 43)
        assert order_row["status"] == OrderStatus.REJECTED.value


class TestCreatePaymentValidation:
    def test_raises_400_when_order_not_payable(self, fake_supabase):
        fake_supabase.add_order(order_id=50, status=OrderStatus.PENDING_APPROVAL.value)
        request = _payment_req(order_id=50)

        try:
            PaymentService.create_payment(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "ORDER_NOT_PAYABLE"

    def test_raises_404_when_method_not_found(self, fake_supabase):
        fake_supabase.add_order(order_id=51, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        request = _payment_req(order_id=51, method_id=999)

        try:
            PaymentService.create_payment(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "PAYMENT_METHOD_NOT_FOUND"

    def test_raises_400_when_method_mismatch(self, fake_supabase):
        fake_supabase.add_order(order_id=52, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=52)
        )
        request = _payment_req(order_id=52, method_id=method.method_id)
        method_row = fake_supabase.find("payment_methods", "method_id", method.method_id)
        method_row["order_id"] = 999

        try:
            PaymentService.create_payment(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "PAYMENT_METHOD_MISMATCH"

    def test_raises_409_when_payment_already_exists(self, fake_supabase):
        fake_supabase.add_order(order_id=53, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=53, method_type=MethodType.GATEWAY)
        )
        request = _payment_req(
            order_id=53, method_id=method.method_id, status=PaymentStatus.PENDING
        )
        PaymentService.create_payment(fake_supabase, request)

        try:
            PaymentService.create_payment(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "PAYMENT_ALREADY_EXISTS"


class TestCreateReceipt:
    def test_creates_receipt_for_paid_payment(self, fake_supabase):
        fake_supabase.add_order(order_id=60, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=60)
        )
        payment = PaymentService.create_payment(
            fake_supabase, _payment_req(order_id=60, method_id=method.method_id)
        )
        request = ReceiptCreateRequest(payment_id=payment.payment_id, receipt_reference="REC-001")

        receipt = PaymentService.create_receipt(fake_supabase, request)

        assert receipt.payment_id == payment.payment_id
        assert receipt.receipt_reference == "REC-001"

    def test_raises_400_when_payment_not_paid(self, fake_supabase):
        request = ReceiptCreateRequest(payment_id=999, receipt_reference="REC-002")
        fake_supabase.tables["payments"].append(
            {
                "payment_id": 999,
                "order_id": 1,
                "method_id": 1,
                "amount": Decimal("100"),
                "status": PaymentStatus.PENDING.value,
                "attempt_count": 0,
            }
        )

        try:
            PaymentService.create_receipt(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 400
            assert exc.error_code == "PAYMENT_NOT_PAID"

    def test_raises_409_when_receipt_already_exists(self, fake_supabase):
        fake_supabase.add_order(order_id=61, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=61)
        )
        payment = PaymentService.create_payment(
            fake_supabase, _payment_req(order_id=61, method_id=method.method_id)
        )
        request = ReceiptCreateRequest(payment_id=payment.payment_id, receipt_reference="REC-003")
        PaymentService.create_receipt(fake_supabase, request)

        try:
            PaymentService.create_receipt(fake_supabase, request)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 409
            assert exc.error_code == "RECEIPT_ALREADY_EXISTS"


class TestGetPayment:
    def test_returns_payment_by_order_id(self, fake_supabase):
        fake_supabase.add_order(order_id=70, status=OrderStatus.APPROVED_PENDING_PAYMENT.value)
        method = PaymentService.create_payment_method(
            fake_supabase, _payment_method_req(order_id=70)
        )
        created = PaymentService.create_payment(
            fake_supabase, _payment_req(order_id=70, method_id=method.method_id)
        )

        payment = PaymentService.get_payment(fake_supabase, 70)

        assert payment.payment_id == created.payment_id
        assert payment.status == PaymentStatus.PAID

    def test_raises_404_when_payment_not_found(self, fake_supabase):
        try:
            PaymentService.get_payment(fake_supabase, 999)
            pytest.fail("Expected BusinessError")
        except BusinessError as exc:
            assert exc.status_code == 404
            assert exc.error_code == "PAYMENT_NOT_FOUND"
