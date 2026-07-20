# API

**FastAPI Route Handlers** — RESTful endpoints that expose the system's capabilities to the frontend and external clients.

## Role & Purpose

This directory contains all API route definitions organized by domain. Each module corresponds to one or more phases of the 5-phase logistics workflow, providing CRUD operations and business-specific endpoints. Routes are registered with the FastAPI app via APIRouter instances.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `orders.py` | Endpoints for order creation, validation, approval, and lifecycle management (Phase 1) |
| `payments.py` | Endpoints for payment processing, invoicing, and financial transactions (Phase 2 & 5) |
| `dispatch.py` | Endpoints for fleet assignment, driver allocation, and vehicle scheduling (Phase 3) |
| `tracking.py` | Endpoints for real-time GPS tracking, status updates, and trip monitoring (Phase 4) |
| `reports.py` | Endpoints for generating operational and financial reports (Phase 5) |

## Design Patterns

- **APIRouter per domain** — Clean separation of concerns
- **Dependency injection** — Shared dependencies (DB sessions, auth) via FastAPI's `Depends()`
- **Pydantic validation** — Request/response schemas ensure data integrity