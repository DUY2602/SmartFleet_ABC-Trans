# App

**FastAPI Application Package** — The heart of the backend containing all route handlers, business logic, data models, and configuration.

## Role & Purpose

This package encapsulates the entire backend application logic. It is organized into submodules that separate concerns across API routing, core configuration, database models, Pydantic schemas, and service-layer business logic. Each submodule aligns with one or more phases of the 5-phase logistics workflow.

## Key Components

| Subdirectory | Responsibility |
|--------------|----------------|
| `api/` | FastAPI route definitions — endpoints for orders, payments, dispatch, tracking, and reports |
| `core/` | Application configuration, security, database session, and shared utilities |
| `models/` | SQLAlchemy ORM models representing database tables |
| `schemas/` | Pydantic models for request/response validation and serialization |
| `services/` | Business logic layer — dispatch algorithms, payment processing, reporting engines |
| `main.py` | FastAPI application entry point — creates the app instance, includes routers |