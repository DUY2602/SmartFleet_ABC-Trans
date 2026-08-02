# Supabase live verification

## Latest verified result

Passed on 31 July 2026 against the configured development project:
`ORD-12 -> PAY-8 -> assignment 5 -> SHP-4 -> tracking 3 -> POD 2 -> COMPLETED`.
Seeded admin/customer/driver login passed, invalid GPS returned 422, and unauthorized customer and
driver access returned 403. Final report screenshots remain to be captured.

Use this checklist only against the team’s Supabase development project. Never paste keys into chat, screenshots, source files, reports, or ZIP packages.

## 1. Server credential

- Set `SUPABASE_URL` to the project URL.
- Set `SUPABASE_SERVICE_ROLE_KEY` to either a current `sb_secret_...` server key or a legacy JWT whose decoded `role` claim is `service_role`.
- Do not use `sb_publishable_...`, `anon`, or a JWT whose role claim is `anon`.
- Restart both backend and frontend after editing `.env`; running Python processes do not reload credentials reliably.

## 2. Schema and deterministic data

Run these files in order in the Supabase SQL Editor:

1. `backend/supabase/schema.sql`
2. `backend/supabase/seed.sql`
3. `backend/supabase/live_compatibility.sql`

The compatibility script repairs nullable email/password fields left by older deployments and restores privileges only to `service_role`. It intentionally does not grant operational tables to `anon`.

Expected verification result:

- `profiles_missing_email = 0`
- `profiles_missing_password_hash = 0`
- `service_role` has privileges on profiles, orders, payments, dispatch assignments, shipments, tracking, and POD tables.

## 3. Start and health checks

- Start backend: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
- Start frontend: `python -m frontend`
- Verify `GET http://127.0.0.1:8000/health` returns HTTP 200.
- Verify `GET /api/v1/branches`, `/api/v1/customers`, and `/api/v1/orders` return success envelopes.
- Confirm backend logs contain neither `permission denied` nor Pydantic validation errors.

## 4. Authentication

- Sign in with the deterministic admin, customer, and driver accounts documented in `DEVELOPER_ACCOUNTS.md`.
- If a deterministic password fails, rerun `seed.sql`; do not change the application to accept the wrong live hash.
- Confirm logout clears the session and protected pages redirect to login.
- Confirm an unknown role is rejected with a friendly message.

## 5. Live A1–A4 workflow

### A1 — Order and assessment

- Customer opens an empty order form.
- Invalid address/weight/volume input displays field-level recovery text and preserves entered values.
- Customer creates an order and sees its order identifier.
- Customer cannot assess it.
- Admin assesses the order.
- Clarification/rejection shows the reason; approved order moves to payment.
- Verify processed orders cannot be deleted and correction uses a new/corrected request as documented.

### A2 — Payment

- Customer chooses gateway and completes a successful payment.
- Confirm the UI displays the returned `payment_id`, never the order ID as a payment identifier.
- Run gateway failure three times; verify attempt count increases and the third failure reaches the terminal business state.
- Confirm COD/postpaid changes the order to confirmed-for-dispatch according to the existing business rule.
- Confirm admin/assigned driver COD actions are role and assignment constrained.

### A3 — Dispatch

- Admin opens a confirmed-for-dispatch order.
- Available vehicle and driver lists are filtered by the origin branch.
- Invalid or unavailable selections show friendly correction text.
- Successful assignment returns a dispatch assignment and creates/links a shipment.
- Confirm the UI uses the returned shipment identifier for shipment/tracking operations.

### A4 — Tracking and POD

- Assigned driver can open only assigned deliveries.
- Driver creates tracking, updates picked-up/in-transit/delivered milestones, and sees each event.
- Customer can view but cannot mutate tracking.
- POD is locked until delivery.
- Invalid POD evidence URL is rejected without losing the signature.
- Valid POD completes delivery and the parent order.

## 6. Isolation and error handling

- Customer A cannot view Customer B’s order/payment/tracking data.
- Unassigned Driver A cannot view Driver B’s shipment.
- Customer and driver cannot open admin dispatch actions.
- Temporarily stop the backend and verify the frontend shows a recovery message without hostnames, SQL, table names, stack traces, or credentials.
- Restore the backend and verify retry/navigation recovers without stale form submission.

## 7. Evidence for the report

Capture screenshots only after the live checks pass. Include the role in the caption and redact email/phone data when unnecessary.

- Public landing page and A1–A4 workflow preview.
- Login and customer registration validation.
- Customer empty dashboard and populated dashboard.
- Customer order validation and successful creation.
- Admin assessment before/after.
- Gateway success receipt with payment ID.
- Gateway failure attempt and terminal third-failure state.
- COD/postpaid confirmed-for-dispatch state.
- Admin vehicle/driver selection plus dispatch confirmation.
- Driver assigned-deliveries dashboard.
- Tracking milestone update and customer read-only view.
- POD validation and successful completion.
- Unauthorized/forbidden friendly error.
- Mobile landing, dashboard, order form, dispatch and tracking views.
