# Tracking and proof-of-delivery business case

## Decision

The shipment route and the device position are different business facts and must not replace one
another:

- `pickup_location` and `dropoff_location` from the customer's order snapshot are the authoritative
  planned route. When the customer selects both addresses, their coordinates are stored in the same
  snapshot so the tracking view can place the pickup and delivery pins without redefining either
  address. They remain visible throughout pickup, transit, delivery, and audit.
- Shipment milestones (`PICKED_UP`, `IN_TRANSIT`, `DELIVERED`, `DELIVERY_FAILED`) are the
  authoritative operational workflow.
- GPS points are optional, driver-initiated telemetry. They answer “where was the device when the
  driver chose to share a position?” They do not change the customer's delivery address, prove route
  compliance by themselves, or block a milestone transition.
- Proof of delivery is an uploaded handover image plus the recipient's name. It is not a URL entered
  by an operator.

## Workflow

| Shipment state | Primary information | Primary action | GPS role |
| --- | --- | --- | --- |
| Not dispatched | Customer route and dispatch requirement | Assign driver and vehicle | Unavailable |
| `PICKED_UP` | Pickup address and customer delivery address | Mark as in transit after departure | Optional position evidence |
| `IN_TRANSIT` | Customer delivery address | Mark delivered or report a delivery issue | Optional position evidence; never a destination |
| `DELIVERED` without POD | Delivery address and evidence requirement | Upload handover photo and recipient name | Read-only historical context |
| `DELIVERED` with POD | Recipient, timestamp, protected image | Review evidence | Read-only historical context |
| `DELIVERY_FAILED` | Failure outcome and audit trail | Operational follow-up outside this flow | Read-only historical context |

### Cross-area workflow authority

- The order status is the single gate shared by the Action Centre, order detail and dispatch page.
  `APPROVED_PENDING_PAYMENT` never permits resource assignment; `CONFIRMED_FOR_DISPATCH` is the
  only state that opens A3.
- A pending gateway payment is incomplete and keeps the order in A2. The customer can finish the
  existing authorization without creating a duplicate payment. Pending COD and postpaid records are
  deferred-settlement methods and may advance the order to A3 by design.
- A vehicle and driver are exclusive while any linked shipment is `PICKED_UP` or `IN_TRANSIT`.
  Eligibility checks active shipments as well as the mutable resource status flag. Finishing one
  shipment releases a resource only when no other active shipment still references it.

## Why this design

1. **Fewer delivery errors.** Drivers see the customer's address as the destination instead of a raw
   coordinate that may be stale, inaccurate, or unrelated to the intended entrance.
2. **Clear accountability.** Milestones express the business outcome; GPS supports an audit without
   silently redefining that outcome.
3. **Lower cognitive load.** The page presents one context-sensitive action instead of a generic
   status selector and manual latitude/longitude fields.
4. **Better evidence quality.** A file control lets a driver take or select the actual photo, previews
   it before submission, and prevents arbitrary external links from becoming delivery evidence.
5. **Controlled access.** Uploaded POD files use random server filenames and are served through an
   authenticated, order-authorized route. The configured private upload directory is excluded from
   Git.

## Validation and constraints

- Accepted POD formats: JPEG, PNG, and WebP.
- Maximum POD image size: 5 MB by default (`POD_UPLOAD_MAX_BYTES`).
- The server validates both the declared media type and the image signature; the browser `accept`
  value is a convenience, not a security boundary.
- POD submission is allowed only after `DELIVERED` and remains subject to existing payment and order
  completion rules.
- GPS capture requires an explicit user action and browser location permission. No background or
  continuous tracking is implied.
- The map draws pickup marker A, delivery marker B, the planned driving route and its distance when
  the order snapshot contains both coordinate pairs. Recorded GPS is rendered as a separate
  telemetry trail and latest-position marker.
- The planned route changes appearance with the authoritative milestone: pickup is emphasized at
  `PICKED_UP`, the route is visibly active at `IN_TRANSIT`, and the destination is completed at
  `DELIVERED`. This communicates workflow progress without inventing a device location.
- Legacy orders saved before coordinate capture are resolved server-side through GoGoDuk using the
  saved pickup and delivery addresses. Successful lookups are cached in the web process, the API key
  is not included in the tracking page, and the derived coordinates affect rendering only; the
  historical order snapshot is not silently rewritten. If the provider is unavailable or cannot
  resolve an address, the UI preserves the authoritative address text and shows a retryable state
  instead of guessing a pin.

## Current storage boundary

The existing backend contract stores a `photo_evidence_url`. The Flask application now uses that
field for a protected internal evidence route while storing the binary file under
`POD_UPLOAD_DIR` (default: the Flask instance directory). A production deployment should mount that
directory on persistent private storage, or replace it with an object-storage adapter while keeping
the same authorization checks.
