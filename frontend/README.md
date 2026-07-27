# Frontend

**Flask Web Application** — User interface and presentation layer for the Smart Fleet Management System.

## Role & Purpose

The frontend now acts as a public logistics demo site with an admin-protected operations area. Built with Flask and Jinja2, it makes server-side HTTP requests to FastAPI and renders accessible HTML for the browser. Payment, dispatch, tracking/POD, and reporting pages are not implemented.

## Key Components

| File / Directory | Responsibility |
|-----------------|----------------|
| `__init__.py` | Flask application factory — creates and configures the Flask app instance |
| `routes.py` | Public home page plus admin login/logout routes |
| `order/routes.py` | Admin-protected order, customer, assessment, and recent-order UI routes |
| `api_client.py` | Envelope-aware FastAPI HTTP client with timeout and transport handling |
| `config.py` | Frontend-only environment configuration and documented seeded customers |
| `static/` | Static assets — CSS stylesheets, JavaScript files, images, and other client-side resources |
| `templates/` | Jinja2 HTML templates — reusable components, layouts, and page templates |

## Implemented Workflow

- Browse the public logistics brand experience without exposing operational data.
- Authenticate as an admin to load branches, create validated orders, and review the backend outcome.
- Review and filter recent orders after signing in.
- Display backend validation/business errors and safe transport errors.

Communication follows `Browser → Flask → FastAPI → Supabase`; browser JavaScript never calls the
backend API directly.

## Running

```bash
python -m frontend
```

The frontend connects to FastAPI through `FASTAPI_URL` (default `http://127.0.0.1:8000`) and uses
`API_TIMEOUT_SECONDS` for every call. Copy `.env.example` to `.env` before local development.
Replace the development `FLASK_SECRET_KEY` outside development. Set `ADMIN_PASSWORD` for the admin
login screen. Outside development/testing, the factory rejects the fallback and marks the signed
session cookie Secure. All state-changing forms include a per-session CSRF token.

Run all backend and frontend tests and lint from the repository root:

```bash
python -m pytest -q
python -m ruff check backend frontend
```

FastAPI has no customer-list endpoint. The new-order page therefore uses the four deterministic
customers from `backend/supabase/seed.sql`, plus at most ten minimal non-sensitive customers stored
in the current signed Flask session after creation. Production should replace this with a customer
search/list API or a proper admin CRM workflow.
