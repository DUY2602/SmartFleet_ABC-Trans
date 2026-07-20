# Backend

**FastAPI Application** — The core API layer of the Smart Fleet Management System.

## Role & Purpose

The backend is responsible for exposing RESTful endpoints that drive the entire 5-phase logistics workflow. It handles business logic, data validation, database interactions, and external integrations (e.g., Supabase). All order management, payment processing, fleet dispatch, tracking, and reporting logic is orchestrated here.

## Key Components

| Subdirectory | Responsibility |
|--------------|----------------|
| `app/` | Main FastAPI application package — routes, models, schemas, services, and core configuration |
| `supabase/` | Supabase client configuration, migration scripts, and database schema definitions |
| `tests/` | Unit and integration tests for all backend modules |

## Workflow Mapping

- **Phase 1 (Order & Approval):** Order creation and approval endpoints in `app/api/orders.py`
- **Phase 2 (Payment Processing):** Payment and invoice endpoints in `app/api/payments.py`
- **Phase 3 (Fleet Dispatch):** Dispatch and assignment logic in `app/services/dispatch.py`
- **Phase 4 (Tracking & Execution):** Real-time tracking endpoints in `app/api/tracking.py`
- **Phase 5 (Finalize Payment & Reporting):** Settlement and report generation in `app/services/reporting.py`

## Running

```bash
uvicorn backend.app.main:app --reload