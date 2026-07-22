# App

**FastAPI Application Package** — The heart of the backend containing all route handlers, business logic, data models, and configuration.

## Role & Purpose

This package contains the shared FastAPI foundation and implemented Area A1 logic. Its submodules
separate routes, configuration, lightweight domain records, Pydantic schemas, and services. Other
area routers are integration seams, not completed features.

## Key Components

| Subdirectory | Responsibility |
|--------------|----------------|
| `api/` | Implemented A1 routes plus empty payment, dispatch, and tracking router seams |
| `core/` | Configuration, lazy Supabase dependency, enums, envelopes, and exception handlers |
| `models/` | Internal domain records used between Supabase data and API schemas |
| `schemas/` | Pydantic models for request/response validation and serialization |
| `services/` | Implemented Area A1 business and data-access logic |
| `main.py` | FastAPI application entry point — creates the app instance, includes routers |
