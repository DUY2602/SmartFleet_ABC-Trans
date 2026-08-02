-- Deterministic development data for ABC-Trans SmartFM.
-- Safe to rerun after schema.sql. No credentials or production data are included.

INSERT INTO public.branches (
    branch_id, branch_name, location_area, created_at, updated_at
)
VALUES
    (1, 'Ho Chi Minh Central', 'District 1, Ho Chi Minh City',
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, 'Thu Duc', 'Thu Duc City, Ho Chi Minh City',
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, 'Binh Duong', 'Thu Dau Mot, Binh Duong',
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (branch_id) DO UPDATE SET
    branch_name = EXCLUDED.branch_name,
    location_area = EXCLUDED.location_area,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.profiles (
    customer_id, name, email, password_hash, role, account_class, credit_limit, created_at, updated_at
)
VALUES
    (1, 'Nguyen Minh Anh', 'minhanh@example.vn',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'customer', 'INDIVIDUAL', 5000000.00, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, 'Tran Gia Bao', 'giabao@example.vn',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'customer', 'INDIVIDUAL', 12000000.00, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, 'Saigon Retail Company', 'info@saigonretail.vn',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'customer', 'B2B', 250000000.00, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, 'Mekong Foods Distribution', 'ops@mekongfoods.vn',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'customer', 'B2B', 500000000.00, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (100, 'System Admin', 'admin@smartfleet.vn',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'admin', 'INDIVIDUAL', 0, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (customer_id) DO UPDATE SET
    name = EXCLUDED.name,
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    role = EXCLUDED.role,
    account_class = EXCLUDED.account_class,
    credit_limit = EXCLUDED.credit_limit,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.vehicles (
    vehicle_id, plate_number, capacity_volume, status, branch_id, created_at, updated_at
)
VALUES
    (1, '51C-10001', 12, 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, '51C-10002', 18, 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, '51C-10003', 8, 'IN_USE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, '51C-20001', 10, 'AVAILABLE', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (5, '51C-20002', 16, 'MAINTENANCE', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (6, '61C-30001', 20, 'AVAILABLE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (7, '61C-30002', 24, 'IN_USE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (8, '61C-30003', 6, 'MAINTENANCE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (vehicle_id) DO UPDATE SET
    plate_number = EXCLUDED.plate_number,
    capacity_volume = EXCLUDED.capacity_volume,
    status = EXCLUDED.status,
    branch_id = EXCLUDED.branch_id,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.drivers (
    driver_id, full_name, email, phone, password_hash, license_class, status, branch_id, created_at, updated_at
)
VALUES
    (1, 'Le Quoc Tuan', 'tuan.lq@smartfleet.vn', '0901000001',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'C', 'AVAILABLE', 1, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, 'Pham Van Nam', 'nam.pv@smartfleet.vn', '0901000002',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'FC', 'AVAILABLE', 1, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, 'Vo Minh Khoa', 'khoa.vm@smartfleet.vn', '0901000003',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'C', 'ASSIGNED', 1, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, 'Hoang Duc Huy', 'huy.hd@smartfleet.vn', '0902000001',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'C', 'AVAILABLE', 2, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (5, 'Bui Thanh Son', 'son.bt@smartfleet.vn', '0902000002',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'FC', 'OFF_DUTY', 2, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (6, 'Dang Anh Viet', 'viet.da@smartfleet.vn', '0903000001',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'C', 'AVAILABLE', 3, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (7, 'Nguyen Tien Dat', 'dat.nt@smartfleet.vn', '0903000002',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'FC', 'ASSIGNED', 3, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (8, 'Tran Quang Vinh', 'vinh.tq@smartfleet.vn', '0903000003',
     '78ab00e8fef3da3162e57f82612308f9448e31d361aa1d58457bd0530395edfa',
     'C', 'OFF_DUTY', 3, '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (driver_id) DO UPDATE SET
    full_name = EXCLUDED.full_name,
    email = EXCLUDED.email,
    phone = EXCLUDED.phone,
    password_hash = EXCLUDED.password_hash,
    license_class = EXCLUDED.license_class,
    status = EXCLUDED.status,
    branch_id = EXCLUDED.branch_id,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.orders (
    order_id, customer_id, origin_branch_id, status, search_criteria_snapshot,
    created_at, updated_at
)
VALUES
    (1, 1, 1, 'PENDING_APPROVAL',
     '{"pickup_location":"123 Nguyen Hue, Ben Nghe, District 1, HCMC","dropoff_location":"456 Le Loi, Hiep Phu, Thu Duc City","weight_kg":120,"volume_m3":8.5,"service_type":"STANDARD"}',
     '2026-07-28T08:00:00Z', '2026-07-28T08:00:00Z'),
    (2, 2, 2, 'APPROVED_PENDING_PAYMENT',
     '{"pickup_location":"789 Vo Nguyen Giap, Linh Trung, Thu Duc City","dropoff_location":"321 Nguyen Ai Quoc, Tan Phong, Bien Hoa","weight_kg":500,"volume_m3":15,"service_type":"STANDARD"}',
     '2026-07-28T09:00:00Z', '2026-07-28T09:00:00Z'),
    (3, 3, 1, 'CONFIRMED_FOR_DISPATCH',
     '{"pickup_location":"15 Ton Duc Thang, Ben Nghe, District 1, HCMC","dropoff_location":"50 Phu Loi, Phu Hoa, Thu Dau Mot","weight_kg":2000,"volume_m3":10,"service_type":"EXPRESS"}',
     '2026-07-28T10:00:00Z', '2026-07-28T10:00:00Z'),
    (4, 4, 3, 'DISPATCHED',
     '{"pickup_location":"888 Binh Duong Boulevard, Chanh Nghia, Thu Dau Mot","dropoff_location":"200 Nguyen Trai, Ninh Kieu, Can Tho","weight_kg":3000,"volume_m3":20,"service_type":"STANDARD"}',
     '2026-07-28T11:00:00Z', '2026-07-28T11:00:00Z'),
    (5, 1, 1, 'COMPLETED',
     '{"pickup_location":"123 Nguyen Hue, Ben Nghe, District 1, HCMC","dropoff_location":"456 Le Loi, Hiep Phu, Thu Duc City","weight_kg":80,"volume_m3":6,"service_type":"STANDARD"}',
     '2026-07-28T12:00:00Z', '2026-07-28T12:00:00Z')
ON CONFLICT (order_id) DO UPDATE SET
    customer_id = EXCLUDED.customer_id,
    origin_branch_id = EXCLUDED.origin_branch_id,
    status = EXCLUDED.status,
    search_criteria_snapshot = EXCLUDED.search_criteria_snapshot,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.order_assessments (order_id, outcome, reason)
VALUES
    (2, 'APPROVED', NULL),
    (3, 'APPROVED', NULL),
    (4, 'APPROVED', NULL),
    (5, 'APPROVED', NULL)
ON CONFLICT (order_id) DO UPDATE SET
    outcome = EXCLUDED.outcome,
    reason = EXCLUDED.reason,
    created_at = NOW();

INSERT INTO public.payment_methods (method_id, order_id, method_type)
VALUES
    (1, 3, 'COD'),
    (2, 4, 'GATEWAY'),
    (3, 5, 'GATEWAY')
ON CONFLICT (order_id) DO UPDATE SET method_type = EXCLUDED.method_type;

INSERT INTO public.payments (payment_id, order_id, method_id, amount, status)
VALUES
    (1, 3, 1, 15000000.00, 'PAID'),
    (2, 4, 2, 25000000.00, 'PAID'),
    (3, 5, 3, 2500000.00, 'PAID')
ON CONFLICT (payment_id) DO UPDATE SET status = EXCLUDED.status;

INSERT INTO public.receipts (receipt_id, payment_id, receipt_reference, issued_timestamp)
VALUES
    (1, 1, 'RCP-20260728-001', '2026-07-28T12:00:00Z'),
    (2, 2, 'RCP-20260728-002', '2026-07-28T13:00:00Z'),
    (3, 3, 'RCP-20260728-003', '2026-07-28T14:00:00Z')
ON CONFLICT (receipt_id) DO NOTHING;

INSERT INTO public.dispatch_assignments (assignment_id, order_id, vehicle_id, driver_id)
VALUES
    (1, 3, 3, 3),
    (2, 4, 6, 6),
    (3, 5, 1, 1)
ON CONFLICT (order_id) DO UPDATE SET
    vehicle_id = EXCLUDED.vehicle_id,
    driver_id = EXCLUDED.driver_id;

INSERT INTO public.shipments (shipment_id, order_id, assignment_id, current_milestone, estimated_eta)
VALUES
    (1, 4, 2, 'PICKED_UP', '2026-07-29T12:00:00Z'),
    (2, 5, 3, 'DELIVERED', '2026-07-28T15:00:00Z')
ON CONFLICT (order_id) DO UPDATE SET
    current_milestone = EXCLUDED.current_milestone,
    estimated_eta = EXCLUDED.estimated_eta;

INSERT INTO public.trackings (tracking_id, shipment_id, stream_status)
VALUES
    (1, 1, 'LIVE'),
    (2, 2, 'UNAVAILABLE')
ON CONFLICT (tracking_id) DO NOTHING;

INSERT INTO public.tracking_points (tracking_id, latitude, longitude, timestamp)
VALUES
    (2, 10.7715, 106.6952, '2026-07-28T13:00:00Z'),
    (2, 10.8000, 106.6800, '2026-07-28T13:30:00Z'),
    (2, 10.8250, 106.6650, '2026-07-28T14:00:00Z'),
    (2, 10.8450, 106.7500, '2026-07-28T14:30:00Z'),
    (2, 10.8615, 106.7660, '2026-07-28T15:00:00Z');

INSERT INTO public.proof_of_deliveries (shipment_id, recipient_signature, photo_evidence_url)
VALUES
    (2, 'Nguyen Van B', '/proofs/pod_005.jpg')
ON CONFLICT (shipment_id) DO NOTHING;

SELECT setval(
    pg_get_serial_sequence('public.branches', 'branch_id'),
    (SELECT MAX(branch_id) FROM public.branches),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.vehicles', 'vehicle_id'),
    (SELECT MAX(vehicle_id) FROM public.vehicles),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.drivers', 'driver_id'),
    (SELECT MAX(driver_id) FROM public.drivers),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.profiles', 'customer_id'),
    (SELECT MAX(customer_id) FROM public.profiles),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.orders', 'order_id'),
    (SELECT MAX(order_id) FROM public.orders),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.payment_methods', 'method_id'),
    (SELECT MAX(method_id) FROM public.payment_methods),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.payments', 'payment_id'),
    (SELECT MAX(payment_id) FROM public.payments),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.receipts', 'receipt_id'),
    (SELECT MAX(receipt_id) FROM public.receipts),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.dispatch_assignments', 'assignment_id'),
    (SELECT MAX(assignment_id) FROM public.dispatch_assignments),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.shipments', 'shipment_id'),
    (SELECT MAX(shipment_id) FROM public.shipments),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.trackings', 'tracking_id'),
    (SELECT MAX(tracking_id) FROM public.trackings),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.tracking_points', 'point_id'),
    (SELECT MAX(point_id) FROM public.tracking_points),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.proof_of_deliveries', 'pod_id'),
    (SELECT MAX(pod_id) FROM public.proof_of_deliveries),
    true
);
