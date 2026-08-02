# SmartFleet ABC-Trans - Current Project Status

Verified: 31 July 2026

This file supersedes earlier A1-only status notes. Detailed historical design and handoff records
remain under `docs/`.

## Overall status

| Area | Backend | Frontend | Automated tests | Live evidence |
|---|---|---|---|---|
| A1 Order & Assessment | Complete | Complete | Pass | Pass |
| A2 Payment Processing | Complete for simulated payment | Complete | Pass | Pass |
| A3 Fleet Dispatch | Complete | Complete | Pass | Pass |
| A4 Tracking & POD | Complete | Complete | Pass | Pass |
| A5 Reporting | Not selected | Not implemented | N/A | N/A |

The four required connected business areas are implemented and passed a controlled live Supabase
flow. The remaining submission blocker is collection of report screenshots/video evidence.

## Verified technical results

- `python -m compileall -q backend frontend`: passed
- `python -m pytest -q`: **323 passed**
- Complete measured suite coverage: **93%**
- Application-only coverage (`backend/app` + `frontend`, tests omitted): **91%**
- Frontend-only coverage (frontend tests omitted): **92%**
- `python -m ruff check backend frontend`: passed
- `python -m ruff format --check backend frontend`: passed
- `npm run css:build`: passed
- External warning: one Starlette TestClient deprecation warning

## Important completed corrections

- New orders remain `PENDING_APPROVAL` until the assessment use case runs.
- Capacity assessment requires one suitable vehicle because one dispatch has one vehicle.
- Gateway payment supports success, simulated failure, retry, and rejection after the third
  failed attempt.
- COD and Postpaid use deferred settlement and may proceed to dispatch.
- Dispatch assignment, resource reservation, shipment creation, and order transition run in one
  PostgreSQL RPC transaction.
- Tracking UI uses the shipment ID resolved from the order aggregate.
- Admin/driver controls can start tracking, add GPS points, and update milestones.
- Terminal shipment milestones release the assigned vehicle and driver.
- POD uses the real shipment ID and triggers guarded completion.
- Driver login returns `driver_id`, allowing the driver dashboard to load assignments.
- Customer order access, assessment, dispatch, payment, tracking, and POD UI permissions are
  constrained by role/ownership.
- All Jinja templates compile, and every static `url_for` target resolves to a registered route.
- The public landing and login screens were browser-rendered at a 500 px narrow viewport without
  visible clipping; the mobile header actions remain on one line.
- The public landing, authentication, command center, and A1-A4 task pages now share the approved
  Fleet Telematics Console visual system and connected shipment-stage rail.
- Desktop and narrow-viewport screenshots were browser-rendered with no JavaScript console errors.
- Admin/customer/driver Action Centres now expose role-specific queues and contextual next actions.
- Order detail, payment, dispatch confirmation, and tracking share a seven-step aggregate lifecycle
  timeline using correct `ORD-`, `PAY-`, and `SHP-` identifiers.
- Dispatch resource intelligence shows eligible/ineligible vehicles and drivers with branch,
  availability, capacity and reasons; selectors contain only eligible resources.
- Tracking renders valid GPS points as a refresh-based schematic route with start/latest marker,
  last-updated time, event history, invalid-coordinate handling, and terminal-control lockout.
- Clarification creates a linked corrected request using snapshot metadata without a database schema
  change; payment surfaces a truthful three-attempt ledger from the existing counter.

## Required manual actions

1. Capture the verified four-area browser scenario:
   order -> assessment -> payment -> dispatch -> tracking -> POD -> completion.
2. Capture failure scenarios:
   clarification, capacity rejection, invalid input, three gateway failures, unavailable fleet,
   invalid milestone, and POD before delivery.
3. Capture compilation output, home screen, empty forms, successful input, invalid input,
   corrected input, outputs, and final state for the report/video.
4. Update the report's commit hash, test count, screenshots, and known limitations.

## Submission blockers

- Live Supabase execution: **passed** for `ORD-12 -> PAY-8 -> SHP-4 -> POD -> COMPLETED`,
  including invalid GPS 422 and unauthorized customer/driver 403 checks.
- Screenshot or narrated video evidence: pending
- Final Git commit/PR review: pending
- Report synchronization with this code version: pending
- Signed cover sheet and contribution document: pending

## Non-blocking limitations

- Reporting is optional and not part of the selected four areas.
- Payment is intentionally simulated.
- Tracking uses a schematic coordinate route rather than an external road-map provider.
- No order edit/cancel endpoint.
- Production security hardening is outside the prototype scope.
