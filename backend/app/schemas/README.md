# Schemas

**Pydantic Models** — Request/response validation and serialization schemas for all API endpoints.

## Role & Purpose

This directory defines Pydantic schemas that enforce data validation, serialization, and documentation for FastAPI endpoints. Each schema ensures that incoming requests contain valid, well-structured data and that outgoing responses conform to a consistent contract. These schemas also auto-generate OpenAPI documentation.

## Key Components

| File | Responsibility |
|------|----------------|
| `order_schema.py` | Implemented customer, branch, order, assessment, and completion contracts (Area A1) |
Other-area request/response schema files are not implemented.

## Design Patterns

- **Pydantic V2** — Modern Pydantic with `BaseModel` and `model_validator`
- **Nested schemas** — Complex payloads composed of reusable sub-schemas
- **Normalized input** — Locations are trimmed and supported service types are uppercased
- **Shared enums** — API status and outcome fields import the core enum contract
