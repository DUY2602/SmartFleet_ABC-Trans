# Backend

**FastAPI Application** — The core API layer of the Smart Fleet Management System.

## Role & Purpose

The backend provides the shared FastAPI foundation and the implemented Area A1 REST API. The SQL
schema defines integration tables for the full logistics workflow, but Payment, Dispatch,
Tracking/POD, and Reporting business routes are not yet implemented.

## Key Components

| Subdirectory | Responsibility |
|--------------|----------------|
| `app/` | Main FastAPI application package — routes, models, schemas, services, and core configuration |
| `supabase/` | Supabase client configuration, migration scripts, and database schema definitions |
| `tests/` | Unit and integration tests for all backend modules |

## Workflow Mapping

- **Phase 1 (Order & Approval):** implemented in `app/api/order_routes.py` and
  `app/services/order_service.py`.
- **Payment, Fleet Dispatch, and Tracking/POD:** empty router seams exist for teammates; business
  logic is not claimed by this README.
- **Reporting:** represented in the shared SQL schema only.

## Running

```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```

The API targets Python 3.12. From the repository root, install dependencies with:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` before configuring database access. Use a server-side
`SUPABASE_SERVICE_ROLE_KEY` for the backend. Supabase credentials are optional for application
startup and `/health`, but required when a route invokes the database dependency. Swagger UI is
available at <http://127.0.0.1:8000/docs>.

If `8000` is already occupied, run the API on another port, for example `--port 8001`, and set
`BACKEND_PORT` plus `FASTAPI_URL` to match.

Run the shared foundation checks with:

```bash
python -m pytest -q
python -m ruff check backend frontend
```

The shared core, SQL source files, all eight Area A1 endpoints, and the separate Flask A1 frontend
are implemented. Default tests replace Supabase with a focused fake; live SQL execution remains a
separate non-production verification step. See [`../docs/api_contract.md`](../docs/api_contract.md)
and [`../docs/integration-handoff.md`](../docs/integration-handoff.md).
