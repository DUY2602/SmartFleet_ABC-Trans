# Frontend

**Flask Web Application** — User interface and presentation layer for the Smart Fleet Management System.

## Role & Purpose

The frontend provides the web-based user interface for operators, dispatchers, and managers to interact with the fleet management system. Built with Flask and Jinja2 templating, it renders dashboards, forms, and views that consume the FastAPI backend APIs. The frontend covers all 5 phases of the logistics workflow, from order creation to final reporting.

## Key Components

| File / Directory | Responsibility |
|-----------------|----------------|
| `__init__.py` | Flask application factory — creates and configures the Flask app instance |
| `routes.py` | Route definitions — maps URLs to view functions for each workflow phase |
| `static/` | Static assets — CSS stylesheets, JavaScript files, images, and other client-side resources |
| `templates/` | Jinja2 HTML templates — reusable components, layouts, and page templates |

## Workflow Mapping

- **Phase 1 (Order & Approval):** Order creation form, order list, approval dashboard
- **Phase 2 (Payment Processing):** Payment entry form, invoice viewer, transaction history
- **Phase 3 (Fleet Dispatch):** Dispatch board, vehicle/driver assignment interface
- **Phase 4 (Tracking & Execution):** Live tracking map, trip status dashboard
- **Phase 5 (Finalize Payment & Reporting):** Settlement summary, report viewer

## Running

```bash
python -m frontend
```

The frontend connects to the backend via the `FASTAPI_URL` environment variable (default: `http://localhost:8000`).