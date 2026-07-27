# SmartFleet_ABC-Trans

**Smart Fleet Management System** — A full-stack logistics platform built with FastAPI (backend), Flask (frontend), and Supabase (database).

## System Overview

This system manages the complete 5-phase logistics workflow:

1. **Order & Approval** — Create, validate, and approve transport orders.
2. **Payment Processing** — Handle payment transactions, invoicing, and financial reconciliation.
3. **Fleet Dispatch** — Assign vehicles and drivers to approved orders.
4. **Tracking & Execution** — Real-time GPS tracking, status updates, and trip monitoring.
5. **Finalize Payment & Reporting** — Complete financial settlement and generate operational reports.

## Project Structure

| Directory | Purpose |
|-----------|---------|
| `backend/` | FastAPI application — API layer, business logic, database models, and services |
| `frontend/` | Flask web application — UI routes, templates, static assets, and client-side logic |
| `requirements.txt` | Python dependencies for the entire project |
| `.env.example` | Environment variable template (Supabase URL, API keys, etc.) |
| `docs/` | API contract, design diagrams, evidence plans, handoff, and readiness reports |

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic, direct `supabase-py` access
- **Frontend:** Python, Flask, Jinja2, HTML/CSS/JS
- **Database:** Supabase (PostgreSQL)

## Getting Started

1. Install Python 3.12 and clone the repository.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies: `python -m pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and add a server-side `SUPABASE_SERVICE_ROLE_KEY` when database
   access is needed. Set `ADMIN_PASSWORD` for the admin login screen. The health endpoint and
   default tests work without credentials.
5. Run `backend/supabase/schema.sql`, followed by `backend/supabase/seed.sql`, in the
   Supabase SQL editor.
6. **Quick start (Windows):** Double-click `start.bat` to launch both servers at once.
7. **Manual start:**
   - Backend: `python -m uvicorn backend.app.main:app --reload --port 8000`
   - Frontend: `python -m frontend`
8. Open Swagger UI at <http://127.0.0.1:8000/docs> or the web app at <http://127.0.0.1:5000>.

If port `8000` is already in use, either stop the process using it or start the backend on a different port, for example `--port 8001`, and update `FASTAPI_URL` accordingly.

## Development Checks

```bash
python -m pytest -q
python -m ruff check backend frontend
```

## Current Module Status

- Shared FastAPI core and response/error conventions: implemented.
- Supabase schema and deterministic development seed: implemented as SQL source files.
- Area A1 customer, branch, order, assessment, and guarded completion endpoints: implemented.
- Flask Area A1 order, assessment, customer, and recent-order screens: implemented.
- Payment, Dispatch, Tracking/POD, and Reporting business routes/pages: not implemented by A1.

The SQL files are designed for the Supabase SQL editor. Their presence in the repository does
not mean they have been executed against a live project.

## Area A1 API

The eight implemented Area A1 endpoints and their integration rules are documented in
[`docs/api_contract.md`](docs/api_contract.md). Default API tests replace the Supabase dependency
with a focused fake, so they do not require credentials or network access.

Start the separate server-rendered frontend with `python -m frontend`, then open
<http://127.0.0.1:5000>. Browser JavaScript does not call FastAPI; Flask makes all API requests
server-side using `FASTAPI_URL` and a finite timeout.

## Area A1 Architecture and Workflow

Long's A1 scope includes customer creation, branch lookup, order creation/retrieval/filtering,
deterministic assessment, assessment retrieval, and guarded idempotent completion. Flask provides
new-customer, new-order, order-confirmation, assessment-result, and recent-order pages. Assessment
is POST-only, protected by CSRF, and uses backend rules rather than browser logic.

The browser communicates with Flask, Flask calls FastAPI server-side, the service uses an injectable
Supabase client, and PostgreSQL RPCs make assessment/status persistence and completion checks
transactional. See:

- [Area A1 API contract](docs/api_contract.md)
- [Architecture diagram](docs/design/architecture-diagram.md)
- [Class diagram](docs/design/class-diagram.md)
- [Order lifecycle](docs/design/order-state-diagram.md)
- [Sequence diagrams](docs/design/sequence-diagrams.md)
- [UI design notes](docs/ui-design-notes.md)
- [Integration handoff](docs/integration-handoff.md)
- [Database readiness](docs/database-readiness.md)
- [Submission readiness](docs/submission-readiness.md)

## Known Limitations

- The API has no customer-list endpoint; the demo UI uses the four deterministic seed IDs plus a
  bounded list of minimal session-created customers.
- The API has no order-update endpoint, so clarification creates a corrected new order in the UI.
- No A2-A5 customer workflow or authentication/RLS policy is implemented.
- SQL source files, fake-backed tests, and local startup checks do not prove live Supabase execution.
- Screenshot evidence and live non-production database verification must be completed manually.

Teammates should treat `GET /api/v1/orders/{order_id}`, the shared enums/snapshot keys, and
`PATCH /api/v1/orders/{order_id}/complete` as the integration contracts. Changes to those contracts
must be coordinated and documented.
