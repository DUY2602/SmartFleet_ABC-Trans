# SmartFleet ABC-Trans

SmartFleet is a team-built logistics management prototype that connects order assessment,
simulated payment, fleet dispatch, shipment tracking, proof of delivery, and guarded order
completion. The system uses a server-rendered Flask interface, a FastAPI REST API, and a
Supabase-hosted PostgreSQL schema.

![SmartFleet admin workflow dashboard](submission/screenshots/ui-2026-07-31/admin-dashboard.png)

## Portfolio links

- **Source:** [github.com/DUY2602/SmartFleet_ABC-Trans](https://github.com/DUY2602/SmartFleet_ABC-Trans)
- **Live demo:** deployment configuration is reviewable on `codex/portfolio-readiness`; a public URL
  is not claimed until the team provisions a disposable Supabase project and verifies the hosted flow
- **Demo video:** add the final team demo link here when it is publicly available
- **API documentation:** available at `/docs` while the FastAPI service is running

## Architecture

```text
Browser -> Flask/Jinja UI -> FastAPI REST API -> Services -> Supabase/PostgreSQL
```

The browser never connects to Supabase directly. Flask owns presentation and sessions, FastAPI
owns request validation and HTTP controllers, service modules own business rules, and PostgreSQL
RPCs protect multi-record state transitions.

## Implemented workflow

```text
PENDING_APPROVAL
  -> APPROVED_PENDING_PAYMENT | PENDING_CLARIFICATION | REJECTED
  -> CONFIRMED_FOR_DISPATCH
  -> DISPATCHED
  -> COMPLETED
```

- **A1 — Order and assessment:** validates orders, checks whether an available vehicle can carry
  the requested volume, records the assessment, and stores the calculated price.
- **A2 — Payment:** supports simulated Gateway, COD, and Postpaid strategies. Gateway failures can
  be retried up to three times; COD and Postpaid can continue with deferred settlement.
- **A3 — Dispatch:** atomically creates an assignment and shipment, reserves a vehicle and driver,
  and moves the order to `DISPATCHED`.
- **A4 — Tracking and POD:** records validated coordinates and milestones, releases fleet resources
  at a terminal milestone, protects proof-of-delivery uploads, and completes an eligible order.

No real banking transaction is performed.

## Team project and contribution boundaries

The complete A1–A4 workflow is a **team result**. Git history and the repository ownership notes
support the following attribution:

- **Nguyen Hoang Long (`hoanglong212`):** A1 order/assessment API and Flask workflow; shared FastAPI
  foundation; Supabase schema and seed integration; A1 and shared regression tests; design,
  integration, and handoff documentation. Later commits also hardened cross-workflow UI and
  integration behavior.
- **Thien Khang:** A2 payment models, schemas, service, and routes.
- **Duy (`DUY2602`):** A3 dispatch work and later cross-workflow integration.
- **Huy Vo:** A4 tracking models, schemas, and service work.

These boundaries describe repository evidence, not exclusive ownership of every final line. See
[`docs/reflection-long.md`](docs/reflection-long.md) and
[`docs/final-file-ownership.md`](docs/final-file-ownership.md) for the original handoff record.

## Project structure

| Path | Responsibility |
|---|---|
| `backend/app/api/` | FastAPI controllers for auth, orders, payments, dispatch, and tracking |
| `backend/app/services/` | Workflow rules and payment strategies |
| `backend/app/schemas/` | Validated request and response contracts |
| `backend/app/models/` | Typed persisted-record models |
| `backend/supabase/` | PostgreSQL schema, RPCs, and deterministic seed data |
| `backend/tests/` | API, service, integration, and end-to-end tests |
| `frontend/` | Flask application, API clients, routes, templates, CSS, and JavaScript |
| `frontend/tests/` | UI controller and API-client tests |
| `docs/` | Design, evidence, integration, ownership, and verification notes |

## Local setup

### Requirements

- Python 3.12
- Node.js 20 or later
- A disposable Supabase project for live database execution

### Install and configure

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Then install dependencies and build the Tailwind stylesheet:

```bash
python -m pip install -r requirements.txt
npm ci
npm run css:build
```

Copy `.env.example` to `.env`, configure a non-production Supabase URL and server-side service-role
key, then execute these files in the Supabase SQL editor:

1. `backend/supabase/schema.sql`
2. `backend/supabase/seed.sql`

Never commit `.env` or a service-role key.

### Run

Start the API and frontend in separate terminals:

```bash
python -m uvicorn backend.app.main:app --reload --port 8000
python -m frontend
```

On Windows, `start.bat` opens both processes. Browse to:

- Web UI: <http://127.0.0.1:5000>
- Swagger UI: <http://127.0.0.1:8000/docs>

Demo-only accounts are documented in [`docs/DEVELOPER_ACCOUNTS.md`](docs/DEVELOPER_ACCOUNTS.md).
Do not reuse their credentials outside a disposable local environment.

## Quality checks

```bash
python -m compileall -q backend frontend
python -m pytest -q
python -m pytest -q --cov=backend --cov=frontend --cov-report=term
python -m ruff check backend frontend
python -m ruff format --check backend frontend
npm run css:build
```

Verified locally on 23 August 2026:

- Python compilation: passed
- Automated tests: **383 passed**
- Complete measured suite: **93% coverage** (includes test modules)
- Application-only coverage: **88%** (test modules omitted)
- Frontend-only coverage: **86%** (frontend tests omitted)
- Ruff lint and formatting: passed
- Tailwind CSS build: passed
- npm dependency audit: 0 known vulnerabilities

The single test warning comes from the current Starlette/FastAPI `TestClient` dependency and is not
an application failure.

## Deployment

`render.yaml` defines two free-tier Render web services: a FastAPI service connected to Supabase and
a public Flask/Jinja service that reaches the API over Render's private network. Render generates the
Flask session secret. The Supabase URL and service-role key remain manual secret inputs and must come
from a disposable demonstration project, never a personal or production database.

Before approving the Blueprint, apply `backend/supabase/schema.sql` followed by
`backend/supabase/seed.sql` in that Supabase project. The generated Tailwind stylesheet is committed
so the Python-only hosted build does not depend on a Node.js toolchain.

## Main API groups

- `/api/v1/auth`
- `/api/v1/customers`
- `/api/v1/branches`
- `/api/v1/orders`
- `/api/v1/order-lifecycles`
- `/api/v1/payments`
- `/api/v1/dispatches`
- `/api/v1/dispatches/resource-intelligence`
- `/api/v1/trackings`

OpenAPI at `/docs` is the source of truth for exact request and response schemas.

## Current limitations

- A controlled non-production Supabase A1–A4 flow was recorded on 31 July 2026; the automated suite
  remains isolated through a repository fake database and was not re-run against live Supabase in
  this portfolio cleanup.
- Payments are simulations; there is no external banking or card gateway integration.
- Reporting is not implemented.
- Tracking updates are refresh-based; there are no WebSockets or background location updates.
- Authentication is appropriate for an assignment demonstration, not production. Managed identity,
  password reset, rate limiting, stricter least-privilege authorization, and production RLS review
  remain hardening work.
- A Render Blueprint is included, but the public demo remains unverified until team review and
  disposable Supabase credentials are supplied.

## Submission and repository hygiene

The source repository excludes `.env`, `.venv`, `node_modules`, caches, and local coverage output.
The `submission/` and historical verification documents are retained as assessment evidence; they
should not be interpreted as current deployment proof.
