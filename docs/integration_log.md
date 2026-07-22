# Integration Log

## 2026-07-22 — Area A1 backend implemented

- Implemented customer creation, branch listing, order creation/retrieval/filtering, assessment,
  assessment retrieval, and guarded completion.
- Khang, Duy, and Huy can consume `GET /api/v1/orders/{order_id}` as the stable order read contract.
- Payment and tracking/POD integrations can call `PATCH /api/v1/orders/{order_id}/complete` after
  their records satisfy `PAID` and `DELIVERED`.
- Assessment and order status are persisted through the existing transactional assessment RPC.
- Approved assessments now persist a nullable reason. `schema.sql` documents and applies this
  compatibility change for new and previously initialized Prompt 2 databases.
- Default service and API tests use a focused fake Supabase client; no live database is required.
- Live Supabase schema execution, seed execution, and RPC verification are still pending and are
  not claimed by this entry.
- Flask Area A1 pages remain unimplemented and are deferred to Prompt 4.

## 2026-07-22 — Area A1 Flask frontend implemented

- Implemented the Flask application factory, module entry point, frontend-only configuration,
  response-envelope API client, display filters, CSRF-protected blueprint, templates, CSS, and
  optional form JavaScript.
- The browser communicates only with Flask; Flask calls FastAPI server-side with a finite timeout.
- Implemented new order, order-created confirmation, assessment trigger/result, recent orders, and
  customer creation pages. No complete-order, payment, dispatch, tracking/POD, or reporting UI was
  added.
- Development customer choices match the deterministic `seed.sql` records. Newly created choices
  retain only ID, name, and account class in the signed browser session.
- Frontend tests use an injected stub API client. No live Supabase workflow or real database form
  submission is claimed.
- UI screenshot capture remains pending; no screenshot evidence is claimed by this entry.

## 2026-07-22 — Prompt 5 final audit and handoff prepared

- Re-audited the eight A1 operations, assessment and completion rules, SQL/RPC signatures, Flask
  workflow, CSRF/session behavior, route maps, and test isolation.
- Corrected production session-cookie behavior so cookies request the `Secure` attribute outside
  development/testing. Added focused tests for CSRF, CORS, session bounds, malformed database/RPC
  responses, OpenAPI response metadata, and safe frontend failures.
- Added class, architecture, state, and sequence diagrams; API/UI evidence plans; demo script;
  database-readiness report; Long reflection; change log; and teammate integration handoff.
- Corrected stale backend/core documentation that previously described implemented A1 work as
  deferred or implied authentication/RLS behavior that is not present.
- Automated and local startup results are recorded in `submission-readiness.md`. Live Supabase RPC
  execution and screenshot capture remain pending and are not claimed.
