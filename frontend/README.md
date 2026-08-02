# Frontend

The frontend is the Flask/Jinja presentation layer for all four selected business areas. It calls
FastAPI only through the server-side `ApiClient`; browser code never receives Supabase credentials
or calls the application API directly.

## Implemented areas

| Module | Responsibility |
|---|---|
| `auth/` | Customer, administrator, and driver login; customer registration; logout |
| `dashboard/` | Role-specific operational summaries and next actions |
| `customer/` | Customer account and owned-order overview |
| `order/` | A1 order creation, validation, assessment, listing, and details |
| `payment/` | A2 Gateway/COD/Postpaid setup, processing, retry, settlement, and receipt |
| `dispatch/` | A3 administrator vehicle/driver assignment and confirmation |
| `tracking/` | A4 driver updates, customer/admin visibility, GPS, milestones, and POD |

Shared behavior includes CSRF protection, role and ownership checks, safe error messages,
responsive layouts, empty/error/success states, and readable status badges. Order records are not
edited or deleted after creation: a clarification outcome requires a new corrected request so the
original assessment history remains auditable.

## Runtime

```text
Browser -> Flask/Jinja -> ApiClient -> FastAPI -> Supabase/PostgreSQL
```

```bash
python -m frontend
```

`FASTAPI_URL` defaults to `http://127.0.0.1:8000`. Replace `FLASK_SECRET_KEY` outside local
development. State-changing forms use a per-session CSRF token, and non-development sessions use a
Secure, HTTP-only, SameSite Lax cookie by default.

## Verification

From the repository root:

```bash
python -m pytest -q
python -m ruff check backend frontend
python -m ruff format --check backend frontend
npm run css:build
```

Automated tests use stub/fake clients and do not claim live Supabase execution.
