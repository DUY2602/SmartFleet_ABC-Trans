from backend.app.core.enums import (
    AccountClass,
    MethodType,
    OrderStatus,
    PaymentStatus,
    ShipmentMilestone,
)
from backend.app.schemas.dispatch_schema import DispatchCreateRequest
from backend.app.schemas.order_schema import (
    CustomerCreateRequest,
    OrderCreateRequest,
    SearchCriteriaRequest,
)
from backend.app.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentMethodCreateRequest,
    ReceiptCreateRequest,
)
from backend.app.schemas.tracking_schema import (
    ProofOfDeliveryCreateRequest,
    TrackingPointCreateRequest,
)
from backend.app.services import order_service
from backend.app.services.dispatch_service import DispatchService
from backend.app.services.payment_service import PaymentService
from backend.app.services.tracking_service import TrackingService


def test_e2e_full_flow(fake_supabase):
    client = fake_supabase

    # ── 1. Create a customer ──
    req = CustomerCreateRequest(
        name="E2E Test User",
        email="e2e@test.vn",
        password="password",
        account_class=AccountClass.INDIVIDUAL,
    )
    customer = order_service.create_customer(client, req)
    assert customer.customer_id > 0
    print(f"[1] Customer created: #{customer.customer_id}")

    # ── 2. Create an order ──
    order_req = OrderCreateRequest(
        customer_id=customer.customer_id,
        origin_branch_id=1,
        search_criteria=SearchCriteriaRequest(
            pickup_location="123 Test Street, District 1, HCMC",
            dropoff_location="456 Test Ave, Thu Duc City",
            weight_kg=500,
            volume_m3=10,
            service_type="STANDARD",
        ),
    )
    order = order_service.create_order(client, order_req)
    assert order.status == OrderStatus.PENDING_APPROVAL
    order_id = order.order_id
    print(f"[2] Order created: #{order_id} (status={order.status.value})")

    # ── 3. Get order by id ──
    fetched = order_service.get_order(client, order_id)
    assert fetched.order_id == order_id
    assert fetched.status == OrderStatus.PENDING_APPROVAL
    print(f"[3] Order fetched: status={fetched.status.value}")

    # ── 4. Assess and approve the order ──
    assessment, assessed_status = order_service.assess_order(client, order_id)
    assert assessment.outcome.value == "APPROVED"
    assert assessed_status == OrderStatus.APPROVED_PENDING_PAYMENT
    print(f"[4] Order assessed: status={assessed_status.value}")

    # ── 5. Create payment method ──
    method_req = PaymentMethodCreateRequest(order_id=order_id, method_type=MethodType.COD)
    method = PaymentService.create_payment_method(client, method_req)
    assert method.method_type == MethodType.COD
    print(f"[5] Payment method created: #{method.method_id} ({method.method_type.value})")

    # ── 6. Create payment ──
    payment_req = PaymentCreateRequest(
        order_id=order_id,
        method_id=method.method_id,
        amount=5000000.00,
        status=PaymentStatus.PAID,
    )
    payment = PaymentService.create_payment(client, payment_req)
    assert payment.status == PaymentStatus.PAID
    print(f"[6] Payment created: #{payment.payment_id} (status={payment.status.value})")

    # ── 8. Create receipt ──
    receipt_req = ReceiptCreateRequest(
        payment_id=payment.payment_id,
        receipt_reference="RCP-E2E-001",
    )
    receipt = PaymentService.create_receipt(client, receipt_req)
    assert receipt.receipt_reference == "RCP-E2E-001"
    print(f"[8] Receipt created: #{receipt.receipt_id} ({receipt.receipt_reference})")

    # ── 9. Verify order was auto-confirmed (COD strategy) ──
    order_after_payment = order_service.get_order(client, order_id)
    assert order_after_payment.status == OrderStatus.CONFIRMED_FOR_DISPATCH
    print(f"[9] Order auto-confirmed: status={order_after_payment.status.value}")

    # ── 10. Create dispatch assignment ──
    dispatch_req = DispatchCreateRequest(order_id=order_id, vehicle_id=1, driver_id=1)
    assignment, shipment = DispatchService.create_dispatch_assignment(client, dispatch_req)
    assert assignment.order_id == order_id
    assert shipment.current_milestone == ShipmentMilestone.PICKED_UP
    print(
        f"[10] Dispatch: assignment #{assignment.assignment_id}, shipment #{shipment.shipment_id}"
    )

    # ── 11. Create tracking ──
    tracking = TrackingService.create_tracking(client, shipment.shipment_id)
    assert tracking.shipment_id == shipment.shipment_id
    assert tracking.stream_status.value == "LIVE"
    print(f"[11] Tracking created: #{tracking.tracking_id} (stream={tracking.stream_status.value})")

    # ── 12. Add tracking points ──
    points_data = [
        (10.7715, 106.6952),
        (10.8000, 106.6800),
        (10.8250, 106.6650),
        (10.8615, 106.7660),
    ]
    for lat, lng in points_data:
        pt_req = TrackingPointCreateRequest(latitude=lat, longitude=lng)
        pt = TrackingService.add_tracking_point(client, tracking.tracking_id, pt_req)
        assert pt.tracking_id == tracking.tracking_id
    print(f"[12] Tracking points added: {len(points_data)} points")

    # ── 13. Update shipment milestone to IN_TRANSIT ──
    updated = TrackingService.update_milestone(
        client, shipment.shipment_id, ShipmentMilestone.IN_TRANSIT
    )
    assert updated["current_milestone"] == ShipmentMilestone.IN_TRANSIT.value
    print(f"[13] Milestone updated: {updated['current_milestone']}")

    # ── 14. Update to DELIVERED ──
    updated = TrackingService.update_milestone(
        client, shipment.shipment_id, ShipmentMilestone.DELIVERED
    )
    assert updated["current_milestone"] == ShipmentMilestone.DELIVERED.value
    print(f"[14] Milestone updated: {updated['current_milestone']}")

    # ── 15. Create proof of delivery ──
    pod_req = ProofOfDeliveryCreateRequest(
        recipient_signature="Nguyen Van A",
        photo_evidence_url="/proofs/e2e_test.jpg",
    )
    pod = TrackingService.create_pod(client, shipment.shipment_id, pod_req)
    assert pod.recipient_signature == "Nguyen Van A"
    print(f"[15] POD created: #{pod.pod_id} (signed by {pod.recipient_signature})")

    # ── 16. Complete order ──
    final_status = order_service.complete_order(client, order_id)
    assert final_status == OrderStatus.COMPLETED
    print(f"[16] Order completed: status={final_status.value}")

    # ── 17. Verify dispatch read (by order_id) ──
    from backend.app.services.dispatch_service import get_dispatch_by_order

    dispatch_data = get_dispatch_by_order(client, order_id)
    assert dispatch_data is not None
    assert dispatch_data["assignment"]["order_id"] == order_id
    assert dispatch_data["vehicle"]["vehicle_id"] == 1
    assert dispatch_data["driver"]["driver_id"] == 1
    assert dispatch_data["shipment"]["shipment_id"] == shipment.shipment_id
    vehicle_plate = dispatch_data["vehicle"]["plate_number"]
    driver_name = dispatch_data["driver"]["full_name"]
    print(f"[17] Dispatch read OK: vehicle={vehicle_plate}, driver={driver_name}")

    # ── 18. Verify tracking read (by order_id) ──
    from backend.app.services.tracking_service import get_tracking_by_order

    tracking_data = get_tracking_by_order(client, order_id)
    assert tracking_data is not None
    assert tracking_data["shipment"]["order_id"] == order_id
    assert len(tracking_data["tracking"]["points"]) == len(points_data)
    assert tracking_data["pod"]["recipient_signature"] == "Nguyen Van A"
    print(f"[18] Tracking read OK: {len(tracking_data['tracking']['points'])} points, POD present")

    print("\n=== E2E FLOW COMPLETE: ALL 18 STEPS PASSED ===")
