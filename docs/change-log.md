# Nguyen Hoang Long - Area A1 Change Log

Dates record the implementation workspace date. No commit hashes are listed because these phases
were not committed as part of the prompted work.

## Prompt 1 - Repository analysis

- **Date:** 2026-07-22
- **Main files:** repository scaffold, dependency files, READMEs, and planned module locations.
- **Decisions:** inspect actual files before choosing structure; preserve teammate-owned scaffolding.
- **Problems found:** almost no executable application code, no established runtime, database, or
  test foundation.
- **Fixes:** none; this was intentionally an inspection-only phase.
- **Verification:** repository tree, entry-point candidates, dependencies, and Git state reviewed.
- **Integration impact:** produced the implementation order used by all later phases.

## Prompt 2 - Shared core and Supabase foundation

- **Date:** 2026-07-22
- **Main files:** `backend/app/core/`, `backend/app/main.py`, aggregate routers,
  `backend/supabase/schema.sql`, `backend/supabase/seed.sql`, project configuration and tests.
- **Decisions:** FastAPI, direct `supabase-py`, SQL as source of truth, Pydantic Settings, string
  enums shared in Python, PostgreSQL `CHECK` constraints, deterministic integer seed IDs, lazy
  dependency-injected database client, and standard response envelopes.
- **Problems found:** missing packages, package initializers, environment template, schema, seed,
  application entry point, and foundation tests.
- **Fixes:** implemented the shared core, 15-table integration schema, two transactional RPCs,
  deterministic branch/customer/vehicle/driver seeds, docs, and isolated foundation tests.
- **Verification:** compile, Pytest, Ruff, import/startup, `/health`, and diff checks passed. SQL was
  not executed against live PostgreSQL.
- **Integration impact:** Khang, Duy, and Huy received stable enums, routers, IDs, and shared tables.

## Prompt 3 - Area A1 backend

- **Date:** 2026-07-22
- **Main files:** `models/order.py`, `schemas/order_schema.py`, `services/order_service.py`,
  `api/order_routes.py`, fake Supabase, API/service/schema tests, and API contract.
- **Decisions:** thin routes; all business rules in services; nullable approved-assessment reason;
  missing service type as deterministic clarification; one assessment per order with RPC upsert;
  reassessment only from `PENDING_CLARIFICATION`; idempotent guarded completion.
- **Problems found:** Prompt 2's assessment reason was initially incompatible with approved `NULL`
  reasons; Area A1 domain and route layers were absent.
- **Fixes:** made the reason nullable with a rerunnable compatibility statement and implemented all
  eight endpoints with stable errors and fake-database tests.
- **Verification:** 71 tests passed at phase completion; Ruff, startup, health, and all eight
  OpenAPI operations were verified.
- **Integration impact:** teammates can read stable order fields and coordinate completion through
  `PATCH /api/v1/orders/{order_id}/complete`.

## Prompt 4 - Area A1 Flask frontend

- **Date:** 2026-07-22
- **Main files:** Flask factory/config/API client/security/routes, Jinja templates, CSS, minimal JS,
  frontend tests, UI notes, and integration log.
- **Decisions:** server-side Flask-to-FastAPI calls, explicit POST-only assessment, PRG after order
  creation, CSRF on mutations, no customer-facing completion, no browser FastAPI calls.
- **Problems found:** no customer-list endpoint and no order-edit endpoint for clarification.
- **Fixes:** customer choices match the four deterministic seeds; newly created minimal customers
  are retained in a ten-entry signed-session list. Clarification links to a corrected new order
  instead of pretending to edit the original.
- **Verification:** 116 total tests passed; Flask stub-backed pages, route map, FastAPI regression,
  lint, compile, and process shutdown were verified. No screenshots or live database flow claimed.
- **Integration impact:** Area A1 became demonstrable without implementing A2-A5 pages.

## Prompt 5 - Final audit and documentation

- **Date:** 2026-07-22
- **Main files:** final audit tests, Flask factory, fake Supabase, READMEs, diagrams, evidence,
  handoff, database readiness, reflection, and submission report.
- **Decisions:** retain the working architecture and fix only evidenced defects; label live and
  screenshot evidence conservatively.
- **Problems found:** non-development sessions did not automatically request Secure cookies;
  backend/core documentation still described Area A1 as deferred and implied authentication/RLS
  behavior not implemented; final evidence and design deliverables were missing.
- **Fixes:** enabled Secure session cookies outside development/testing, added focused edge/security
  tests, corrected stale documentation, and completed the requested design/evidence/handoff set.
- **Verification:** see `submission-readiness.md` and the final Prompt 5 report for executed command
  results. Live Supabase and screenshot capture remain manual steps.
- **Integration impact:** teammates have explicit stable contracts, ownership boundaries, database
  assumptions, and non-silent-change warnings.
