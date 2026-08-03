# SmartFleet ABC-Trans

SmartFleet is a server-rendered logistics management prototype for SWE30003 Assignment 3. It
implements four connected business areas with FastAPI, Flask, and Supabase PostgreSQL:

1. Order creation and assessment
2. Payment processing
3. Fleet dispatch
4. Shipment tracking and proof of delivery

## Architecture

```text
Browser -> Flask/Jinja UI -> FastAPI REST API -> Services -> Supabase/PostgreSQL
```

The browser never connects to Supabase directly. Flask owns presentation and sessions, FastAPI
owns validation and application controllers, service modules own business rules, and PostgreSQL
RPCs protect multi-record state transitions.

## Implemented workflow

```text
PENDING_APPROVAL
  -> APPROVED_PENDING_PAYMENT | PENDING_CLARIFICATION | REJECTED
  -> CONFIRMED_FOR_DISPATCH
  -> DISPATCHED
  -> COMPLETED
```

- A1 validates an order, checks whether one available vehicle can carry the requested volume,
  records an assessment, and stores the calculated price.
- A2 supports simulated Gateway, COD, and Postpaid strategies. Gateway failures can be retried
  up to three times. COD and Postpaid may continue to dispatch with deferred settlement.
- A3 atomically creates an assignment and shipment, reserves the vehicle and driver, and changes
  the order to `DISPATCHED`.
- A4 creates a tracking stream, records validated coordinates, enforces milestone transitions,
  releases fleet resources at a terminal milestone, records POD, and completes a delivered paid
  order.

No real banking transaction is performed, in accordance with the assignment simplification.

## Project structure

| Path | Purpose |
|---|---|
| `backend/app/api/` | FastAPI controllers |
| `backend/app/services/` | Business logic and payment strategies |
| `backend/app/schemas/` | Validated request and response DTOs |
| `backend/app/models/` | Models for persisted records |
| `backend/supabase/` | PostgreSQL schema and deterministic seed data |
| `backend/tests/` | API, service, integration, and E2E tests |
| `frontend/` | Flask application, routes, templates, CSS, and JavaScript |
| `frontend/tests/` | UI controller and API client tests |
| `docs/` | Design, evidence, integration, and verification notes |

## Requirements

- Python 3.12
- Node.js 20 or later
- A disposable Supabase project for live execution

## Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   npm ci
   npm run css:build
   ```

3. Copy `.env.example` to `.env` and configure a non-production Supabase URL and server-side
   service-role key. Never commit `.env`.

4. In the Supabase SQL editor, run:

   1. `backend/supabase/schema.sql`
   2. `backend/supabase/seed.sql`

5. Start both applications:

   ```bash
   python -m uvicorn backend.app.main:app --reload --port 8000
   python -m frontend
   ```

   On Windows, `start.bat` opens both processes.

6. Open:

   - Web UI: <http://127.0.0.1:5000>
   - Swagger UI: <http://127.0.0.1:8000/docs>

Demo accounts are documented in `DEVELOPER_ACCOUNTS.md`.

## Quality checks

```bash
python -m compileall -q backend frontend
python -m pytest -q
python -m ruff check backend frontend
python -m ruff format --check backend frontend
npm run css:build
```

Verified on 31 July 2026:

- Python compilation: passed
- Automated tests: **323 passed**
- Coverage across the complete measured suite: **93%**
- Application-only coverage (`backend/app` + `frontend`, tests omitted): **91%**
- Frontend-only coverage (frontend tests omitted): **92%**
- Ruff lint: passed
- Ruff formatting: passed
- Tailwind CSS build: passed

The single test warning is emitted by the current Starlette/FastAPI TestClient dependency and is
not an application failure.

## Main API groups

- `/api/v1/auth`
- `/api/v1/customers`
- `/api/v1/branches`
- `/api/v1/orders`
- `/api/v1/order-lifecycles` (aggregate A1–A4 read model)
- `/api/v1/payments`
- `/api/v1/dispatches`
- `/api/v1/dispatches/resource-intelligence` (read-only eligibility explanation)
- `/api/v1/trackings`

OpenAPI at `/docs` is the source of truth for exact request and response schemas.

## Current limitations

- A controlled live Supabase A1-A4 verification passed on 31 July 2026 using development order
  `ORD-12`, payment `PAY-8`, shipment `SHP-4`, tracking, delivery, POD, and guarded completion.
  Automated end-to-end tests remain isolated through the repository fake database.
- Payment is simulated; no external banking or card gateway is called.
- Reporting is an optional fifth area and is not implemented.
- Administrators can edit or delete only orders still awaiting assessment. Assessment and all
  downstream payment, dispatch, tracking, and POD work lock the order as an audit record. A
  clarification outcome still requires a corrected linked request.
- Tracking keeps the customer-entered pickup and delivery addresses as the authoritative route.
  The browser Geolocation API supplies only an explicit, optional driver-requested GPS fix, rendered
  on a Leaflet map with a local route fallback when tiles cannot load. POD uses a protected image
  upload instead of an operator-entered URL. Updates are refresh-based; no WebSocket or background
  tracking is implied. See `docs/tracking-pod-business-case.md` for the workflow rules.
- Authentication is suitable for an assignment demonstration, not production deployment. RLS,
  managed identity, password reset, rate limiting, and least-privilege authorization remain
  production hardening work.
- Remaining report screenshots/video evidence must be captured manually from the verified live
  development flow.

## Submission packaging

Exclude `.env`, `.venv`, `node_modules`, caches, and local coverage files. Include source code,
`requirements.txt`, `package-lock.json`, the built `frontend/static/css/tailwind.css`, SQL scripts,
README, tests, and the report evidence required by the marking sheet.
