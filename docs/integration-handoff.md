# Area A1 Integration Handoff

All API paths below are relative to `/api/v1` and use the standard envelope. The stable order read
shape is:

```json
{
  "order_id": 123,
  "customer_id": 1,
  "origin_branch_id": 1,
  "status": "APPROVED_PENDING_PAYMENT",
  "search_criteria_snapshot": {
    "pickup_location": "District 1",
    "dropoff_location": "Thu Duc",
    "weight_kg": 120,
    "volume_m3": 8.5,
    "service_type": "STANDARD"
  },
  "pickup_location_extracted": "District 1",
  "created_at": "2026-07-22T00:00:00Z",
  "updated_at": "2026-07-22T00:00:00Z"
}
```

## Khang - Payment

- Read `GET /orders/{order_id}` before accepting payment. A1 approval produces
  `APPROVED_PENDING_PAYMENT`; do not treat `PENDING_APPROVAL`, `PENDING_CLARIFICATION`, or
  `REJECTED` as payable.
- Persist one `payment_methods` row and one `payments` row per order under the current assignment
  schema. The payment's `method_id` and `order_id` composite reference must match.
- After payment is `PAID`, completion may still return 409 until Huy's shipment is `DELIVERED`.
- `PATCH /orders/{order_id}/complete` has no request body. Success is:

```json
{
  "status": "success",
  "data": {"order_id": 123, "status": "COMPLETED"},
  "message": "Order completed successfully",
  "error_code": null
}
```

Calling completion again is safe and returns 200. Missing orders return 404 `ORDER_NOT_FOUND`;
missing prerequisites return 409 `ORDER_NOT_READY_TO_COMPLETE`.

## Duy - Dispatch

- Use `origin_branch_id` to select branch-local resources.
- `search_criteria_snapshot.volume_m3` is the requested load volume. The whole normalized snapshot
  is stable integration data; do not rewrite its keys silently.
- Dispatch should begin only after the expected upstream status. The shared sequence is
  `APPROVED_PENDING_PAYMENT` → `CONFIRMED_FOR_DISPATCH` → `DISPATCHED`, but A1 does not implement
  the first two integration transitions.
- Vehicles expose `capacity_volume`, `status`, and `branch_id`; drivers expose `status`,
  `license_class`, and `branch_id`. Reuse `VehicleStatus`, `DriverStatus`, and `OrderStatus` from
  `backend.app.core.enums` rather than introducing alternate strings.
- The assignment schema permits one dispatch assignment and one shipment per order. Vehicle and
  driver IDs may appear in multiple assignments over time; scheduling conflicts remain Duy's rule.

## Huy - Tracking and POD

- The one shipment per order stores `current_milestone`; completion specifically requires
  `DELIVERED` from `ShipmentMilestone`.
- After recording delivery/POD, call `PATCH /orders/{order_id}/complete`. A 409 is expected and safe
  when Payment has not yet become `PAID`; retry after the prerequisite changes.
- The completion command is idempotent. Do not inspect or depend on private RPC reason fields; use
  the HTTP status, envelope, and stable API error code.
- A missing order returns 404. Database/client failure returns safe 500 `DATABASE_ERROR`.

## Shared assumptions and non-silent changes

- Domain IDs are positive `BIGINT` values represented as JSON integers, not UUIDs.
- Enum strings, order response fields, JSON snapshot keys, one-per-order unique constraints, and RPC
  parameters (`p_order_id`, `p_outcome`, `p_reason`, `p_resulting_status`) are shared contracts.
- Do not rename `record_order_assessment_and_update_status` or `complete_order_if_ready`, change
  status meanings, or make approved assessment reasons non-null without coordinating all consumers,
  SQL, fake behavior, tests, and docs.
- The frontend is not an integration API; teammates call FastAPI, never Flask page routes.
- No authentication/RLS policy is supplied by A1. Keep database keys server-side and coordinate a
  security design before exposing any direct database access.

## Verification boundary

These contracts are covered by isolated tests and local OpenAPI/startup checks. They have not been
executed with Khang's, Duy's, or Huy's completed business modules, and the SQL RPCs have not been
verified against live PostgreSQL in this work. Integration requires an approved non-production
Supabase project with schema and seed applied, then controlled cross-area API tests.
