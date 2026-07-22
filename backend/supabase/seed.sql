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

INSERT INTO public.customers (
    customer_id, name, account_class, credit_limit, created_at, updated_at
)
VALUES
    (1, 'Nguyen Minh Anh', 'INDIVIDUAL', 5000000.00,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, 'Tran Gia Bao', 'INDIVIDUAL', 12000000.00,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, 'Saigon Retail Company', 'B2B', 250000000.00,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, 'Mekong Foods Distribution', 'B2B', 500000000.00,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (customer_id) DO UPDATE SET
    name = EXCLUDED.name,
    account_class = EXCLUDED.account_class,
    credit_limit = EXCLUDED.credit_limit,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.vehicles (
    vehicle_id, plate_number, capacity_volume, status, branch_id, created_at, updated_at
)
VALUES
    (1, '51C-10001', 12.000, 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, '51C-10002', 18.000, 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, '51C-10003', 8.000, 'IN_USE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, '51C-20001', 10.000, 'AVAILABLE', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (5, '51C-20002', 16.000, 'MAINTENANCE', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (6, '61C-30001', 20.000, 'AVAILABLE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (7, '61C-30002', 24.000, 'IN_USE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (8, '61C-30003', 6.000, 'MAINTENANCE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (vehicle_id) DO UPDATE SET
    plate_number = EXCLUDED.plate_number,
    capacity_volume = EXCLUDED.capacity_volume,
    status = EXCLUDED.status,
    branch_id = EXCLUDED.branch_id,
    updated_at = EXCLUDED.updated_at;

INSERT INTO public.drivers (
    driver_id, full_name, license_class, status, branch_id, created_at, updated_at
)
VALUES
    (1, 'Le Quoc Tuan', 'C', 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (2, 'Pham Van Nam', 'FC', 'AVAILABLE', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (3, 'Vo Minh Khoa', 'C', 'ASSIGNED', 1,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (4, 'Hoang Duc Huy', 'C', 'AVAILABLE', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (5, 'Bui Thanh Son', 'FC', 'OFF_DUTY', 2,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (6, 'Dang Anh Viet', 'C', 'AVAILABLE', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (7, 'Nguyen Tien Dat', 'FC', 'ASSIGNED', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z'),
    (8, 'Tran Quang Vinh', 'C', 'OFF_DUTY', 3,
        '2026-07-20T00:00:00Z', '2026-07-20T00:00:00Z')
ON CONFLICT (driver_id) DO UPDATE SET
    full_name = EXCLUDED.full_name,
    license_class = EXCLUDED.license_class,
    status = EXCLUDED.status,
    branch_id = EXCLUDED.branch_id,
    updated_at = EXCLUDED.updated_at;

SELECT setval(
    pg_get_serial_sequence('public.branches', 'branch_id'),
    (SELECT MAX(branch_id) FROM public.branches),
    true
);
SELECT setval(
    pg_get_serial_sequence('public.customers', 'customer_id'),
    (SELECT MAX(customer_id) FROM public.customers),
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
