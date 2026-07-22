# Frontend

**Flask Web Application** — User interface and presentation layer for the Smart Fleet Management System.

## Role & Purpose

The frontend provides the Area A1 order and assessment interface. Built with Flask and Jinja2, it makes server-side HTTP requests to FastAPI and renders accessible HTML for the browser. Payment, dispatch, tracking/POD, and reporting pages are not implemented.

## Key Components

| File / Directory | Responsibility |
|-----------------|----------------|
| `__init__.py` | Flask application factory — creates and configures the Flask app instance |
| `routes.py` | Root redirect into the Area A1 workflow |
| `order/routes.py` | Order, customer, assessment, and recent-order UI routes |
| `api_client.py` | Envelope-aware FastAPI HTTP client with timeout and transport handling |
| `config.py` | Frontend-only environment configuration and documented seeded customers |
| `static/` | Static assets — CSS stylesheets, JavaScript files, images, and other client-side resources |
| `templates/` | Jinja2 HTML templates — reusable components, layouts, and page templates |

## Implemented Workflow

- Create a customer or select one of the deterministic development seed customers.
- Load branches from FastAPI and create a validated order.
- Confirm assessment through a POST form and view the backend outcome.
- Review and filter recent orders.
- Display backend validation/business errors and safe transport errors.

Communication follows `Browser → Flask → FastAPI → Supabase`; browser JavaScript never calls the
backend API directly.

## Running

```bash
python -m frontend
```

The frontend connects to FastAPI through `FASTAPI_URL` (default `http://127.0.0.1:8000`) and uses
`API_TIMEOUT_SECONDS` for every call. Copy `.env.example` to `.env` before local development.
Replace the development `FLASK_SECRET_KEY` outside development. Outside development/testing, the
factory rejects the fallback and marks the signed session cookie Secure. All state-changing forms
include a per-session CSRF token.

Run all backend and frontend tests and lint from the repository root:

```bash
python -m pytest -q
python -m ruff check backend frontend
```

FastAPI has no customer-list endpoint. The new-order page therefore uses the four deterministic
customers from `backend/supabase/seed.sql`, plus at most ten minimal non-sensitive customers stored
in the current signed Flask session after creation. Production should replace this with a customer
search/list API.
