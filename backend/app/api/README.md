# API

**FastAPI Route Handlers** — RESTful endpoints that expose the system's capabilities to the frontend and external clients.

## Role & Purpose

This directory contains all API route definitions organized by domain. Each module corresponds to one or more phases of the 5-phase logistics workflow, providing CRUD operations and business-specific endpoints. Routes are registered with the FastAPI app via APIRouter instances.

## Key Components

| File | Responsibility |
|------|----------------|
| `order_routes.py` | Endpoints for order creation, assessment, and lifecycle management (Phase 1) |
| `payment_routes.py` | Empty router seam reserved for Khang |
| `dispatch_routes.py` | Empty router seam reserved for Duy |
| `tracking_routes.py` | Empty router seam reserved for Huy |
| `router.py` | Aggregate router included once by `app/main.py` under the API version prefix |

## Design Patterns

- **APIRouter per domain** — Clean separation of concerns
- **Dependency injection** — Supabase client replacement via FastAPI's `Depends()`
- **Pydantic validation** — Request/response schemas ensure data integrity

## Implemented Area A1 Routes

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/v1/customers` | Create a customer |
| `GET` | `/api/v1/branches` | List branches |
| `POST` | `/api/v1/orders` | Create an order without automatic assessment |
| `GET` | `/api/v1/orders/{order_id}` | Retrieve the stable cross-area order contract |
| `GET` | `/api/v1/orders` | List and filter orders |
| `POST` | `/api/v1/orders/{order_id}/assess` | Assess a pending order atomically |
| `GET` | `/api/v1/orders/{order_id}/assessment` | Retrieve the current assessment |
| `PATCH` | `/api/v1/orders/{order_id}/complete` | Complete a delivered and paid order |

Payment, dispatch, tracking/POD, and reporting routers remain intentionally empty.
