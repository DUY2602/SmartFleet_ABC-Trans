# SmartFleet backend

The backend is the FastAPI REST and business-logic layer for the team-built SmartFleet workflow.
It validates HTTP contracts, delegates workflow rules to services, and accesses Supabase/PostgreSQL
through a server-side dependency.

## Implemented areas

| Area | Routes | Service responsibility |
|---|---|---|
| A1 Order and assessment | `app/api/order_routes.py` | Order validation, capacity assessment, pricing, and lifecycle guards |
| A2 Payment | `app/api/payment_routes.py` | Simulated Gateway, COD, and Postpaid strategies |
| A3 Dispatch | `app/api/dispatch_routes.py` | Resource eligibility, assignment, shipment creation, and reservation |
| A4 Tracking and POD | `app/api/tracking_routes.py` | Tracking events, milestones, protected POD, resource release, and completion |

Shared route groups also expose authentication, customers, branches, aggregate lifecycle reads, and
resource-intelligence explanations. Reporting is not implemented.

## Structure

| Path | Responsibility |
|---|---|
| `app/api/` | FastAPI route controllers |
| `app/services/` | Business rules and persistence orchestration |
| `app/schemas/` | Pydantic request and response contracts |
| `app/models/` | Typed database-record models |
| `app/core/` | Configuration, enums, envelopes, exceptions, and database dependency |
| `supabase/` | PostgreSQL schema, RPCs, and seed data |
| `tests/` | Fake-database API, service, integration, and end-to-end regression coverage |

## Run locally

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

Copy `.env.example` to `.env` before using database-backed routes. Configure only a disposable
Supabase project and keep its server-side service-role key out of Git. The application and `/health`
can start without database credentials; database-backed routes cannot.

Swagger UI is available at <http://127.0.0.1:8000/docs>. If port 8000 is occupied, select another
port and update `BACKEND_PORT` and `FASTAPI_URL` consistently.

## Verify

```bash
python -m compileall -q backend frontend
python -m pytest -q
python -m ruff check backend frontend
python -m ruff format --check backend frontend
```

The default automated suite substitutes a focused fake for Supabase, so it requires no cloud
credentials. See [`../docs/api_contract.md`](../docs/api_contract.md) and
[`../docs/integration-handoff.md`](../docs/integration-handoff.md) for contracts and integration
notes. The root README contains current test counts, coverage, limitations, and contribution
boundaries.
