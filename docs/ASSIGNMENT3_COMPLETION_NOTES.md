# Assignment 3 completion notes

This file records the final code-level state after the A1&ndash;A4 frontend audit. The supplied
workspace has no `.git` metadata, so no new commit or push is claimed.

## Implemented business areas

### A1 — Order and assessment

- New orders start in `PENDING_APPROVAL`.
- Admin assessment approves or rejects an order.
- Capacity assessment checks the largest available individual vehicle because one
  dispatch assignment uses one vehicle.
- Customer routes bind orders to the signed-in customer and prevent access to
  another customer's order.

### A2 — Payment

- Gateway payments support successful and failed simulated outcomes.
- Failed gateway payments can be retried up to three times.
- The third failure rejects the order and prevents further retries.
- COD and postpaid strategies confirm an approved order for dispatch without
  requiring real online payment processing.
- Receipt creation is available only for paid payments.
- Payment access and COD confirmation are role restricted.

### A3 — Dispatch

- Dispatch validates order state, vehicle availability and capacity, and driver
  availability.
- Assignment and shipment creation use the
  `create_dispatch_assignment_and_shipment` database RPC so the write is atomic.
- The confirmation screen displays the selected driver, vehicle, and shipment.
- Dispatch actions are restricted to administrators.

### A4 — Tracking and proof of delivery

- Tracking pages resolve and use the shipment ID instead of incorrectly using the
  order ID.
- An administrator or assigned driver can start tracking, add GPS points, update
  milestones, and upload proof of delivery.
- Milestone transitions are validated.
- `DELIVERED` and `DELIVERY_FAILED` release the assigned vehicle and driver through
  the `update_shipment_milestone` database RPC.
- Customers can view tracking and proof-of-delivery data for their own orders.

## Supporting changes

- Login responses now include `driver_id`, allowing the driver dashboard to load
  assignments correctly.
- Driver dashboard statistics and delivery links are reachable.
- Frontend CSS scripts call the Tailwind CLI through Node and work across platforms.
- Role-aware navigation prevents driver/customer/admin controls from leaking into the wrong view.
- All forms provide initial, invalid, retained-correction, success, empty, and safe error states
  where relevant.
- Template compilation and endpoint-reference tests prevent dead Jinja routes.
- Real integration defects in dispatch/tracking aggregate serialization and paid-order completion
  were corrected without rewriting the backend design.
- README and project status documentation now reflect the implemented system.

## Verification result

Verified on 31 July 2026:

- Python compilation: passed.
- Automated tests: 323 passed.
- Complete measured suite coverage: 93%.
- Application-only coverage: 91%.
- Frontend-only coverage: 92%.
- Ruff lint and format checks: passed.
- Tailwind CSS build: passed.

## Work still required outside this source package

1. Apply `backend/supabase/schema.sql`, `seed.sql`, and `live_compatibility.sql` to the team's
   development Supabase project.
2. Configure a local `.env` from `.env.example`.
3. Execute the four end-to-end business scenarios against that live project.
4. Capture screenshots of setup, valid input, invalid input, updates, and successful
   output for the Assignment 3 report.
5. Update the report's sequence diagrams and design-to-code mapping so they match
   the final services, routes, and RPCs.

## Professional website redesign pass

- The approved direction is Fleet Telematics Console with the Route Tape Command Center
  composition.
- The public surface now demonstrates the connected A1-A4 mechanism instead of a generic SaaS
  card grid.
- Authenticated navigation is role aware and links to live order-status work queues.
- A reusable shipment-stage rail appears on order, payment, dispatch, tracking, POD, and dashboard
  surfaces.
- Login, registration, error/recovery, status badges, flash messages, and the command dashboard
  use the same operational design language.
- Four additional role/navigation/design-system tests were added.
- Browser evidence is stored under `submission/screenshots/`.
