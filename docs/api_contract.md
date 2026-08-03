# Area A1 API Contract

Area A1 is implemented under `/api/v1`. Payment, dispatch, tracking/POD, reporting, and frontend
routes are outside this contract.

## Response Envelope

Successful responses use:

```json
{
  "status": "success",
  "data": {},
  "message": "Operation completed",
  "error_code": null
}
```

Errors use the corresponding non-200 HTTP status and:

```json
{
  "status": "error",
  "data": null,
  "message": "Safe description",
  "error_code": "STABLE_ERROR_CODE"
}
```

## Endpoints

| Method | Path | Success | Behavior |
|--------|------|---------|----------|
| `POST` | `/customers` | `201` | Create one customer |
| `GET` | `/branches` | `200` | List branches by ascending ID |
| `POST` | `/orders` | `201` | Create a `PENDING_APPROVAL` order |
| `GET` | `/orders/{order_id}` | `200` | Retrieve the stable order record |
| `GET` | `/orders?customer_id=&status=` | `200` | Filter orders, newest first |
| `POST` | `/orders/{order_id}/assess` | `200` | Assess a pending/clarification order |
| `GET` | `/orders/{order_id}/assessment` | `200` | Retrieve the current assessment |
| `PATCH` | `/orders/{order_id}/complete` | `200` | Complete only when delivered and paid |

All paths in this table are relative to `/api/v1`.

## Create Customer

```json
{
  "name": "Example Customer",
  "account_class": "INDIVIDUAL",
  "credit_limit": 0
}
```

Names are trimmed and must remain nonblank. Credit limit must be non-negative.

## Create Order

```json
{
  "customer_id": 1,
  "origin_branch_id": 1,
  "search_criteria": {
    "pickup_location": "District 1, Ho Chi Minh City",
    "dropoff_location": "Thu Duc City",
    "weight_kg": 120,
    "volume_m3": 8.5,
    "service_type": "STANDARD"
  }
}
```

IDs must be positive, locations are trimmed, weight and volume must be positive, and service type
is either `STANDARD`, `EXPRESS`, or omitted. The normalized object is stored as the JSONB search
snapshot. Creation does not run assessment.

`PATCH /orders/{order_id}` replaces the editable customer, branch, and search criteria only while
the order is `PENDING_APPROVAL`. Otherwise it returns `409 ORDER_NOT_EDITABLE`.

`DELETE /orders/{order_id}` removes only a `PENDING_APPROVAL` order with no assessment, payment,
dispatch, or shipment records. Processed orders return `409 ORDER_NOT_DELETABLE`; inconsistent
pending orders that already have workflow history return `409 ORDER_HAS_WORKFLOW_RECORDS`.

## Assessment Rules

Rules execute in this priority order:

1. Missing or blank `service_type` produces `CLARIFICATION`, reason
   `Service type requires clarification`, and `PENDING_CLARIFICATION`.
2. Available vehicle capacity is summed only at the order's origin branch and only for vehicles
   with `AVAILABLE` status. Requested volume strictly greater than the total produces `REJECTED`.
   Equal capacity is sufficient. No available vehicles means zero capacity.
3. Otherwise the order is `APPROVED` and moves to `APPROVED_PENDING_PAYMENT` with a null reason.

Only `PENDING_APPROVAL` and `PENDING_CLARIFICATION` orders are assessable. Assessment persistence
and status update use `record_order_assessment_and_update_status` atomically.

## Completion Integration

`GET /orders/{order_id}` is the stable read contract for payment, dispatch, and tracking areas.

`PATCH /orders/{order_id}/complete` is the integration command for payment and tracking/POD. It
uses `complete_order_if_ready` and completes only when the one shipment is `DELIVERED` and the one
payment is `PAID`. Otherwise it returns `409 ORDER_NOT_READY_TO_COMPLETE`. Repeating completion on
an already completed order is successful and does not invoke the RPC again.

## Error Codes

| HTTP | Code | Meaning |
|------|------|---------|
| `422` | `VALIDATION_ERROR` | Invalid request, path, or query data |
| `404` | `CUSTOMER_NOT_FOUND` | Customer reference does not exist |
| `404` | `BRANCH_NOT_FOUND` | Branch reference does not exist |
| `404` | `ORDER_NOT_FOUND` | Order does not exist |
| `404` | `ASSESSMENT_NOT_FOUND` | Order exists but has no assessment |
| `409` | `ORDER_NOT_ASSESSABLE` | Current state prohibits assessment |
| `409` | `ORDER_NOT_EDITABLE` | Assessment or downstream processing already locks the order |
| `409` | `ORDER_NOT_DELETABLE` | Current state prohibits deletion |
| `409` | `ORDER_HAS_WORKFLOW_RECORDS` | A pending order already has dependent workflow history |
| `409` | `ORDER_NOT_READY_TO_COMPLETE` | Delivery or payment prerequisite is absent |
| `500` | `DATABASE_ERROR` | Safe database/client failure |
| `500` | `INTERNAL_SERVER_ERROR` | Unexpected server failure |

## Flask Consumer

The Area A1 Flask frontend consumes these endpoints through server-side HTTP only. Its routes are
under `/orders`; it does not expose order completion as a customer action. Validation detail data
is mapped to matching form fields, while transport failures use `BACKEND_UNAVAILABLE`,
`BACKEND_TIMEOUT`, or `INVALID_BACKEND_RESPONSE` without exposing internal URLs or response bodies.

The administrator form uses the server-side customer and branch directory endpoints; customers
never receive the full customer directory in the browser.
