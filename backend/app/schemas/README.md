# Schemas

**Pydantic Models** — Request/response validation and serialization schemas for all API endpoints.

## Role & Purpose

This directory defines Pydantic schemas that enforce data validation, serialization, and documentation for FastAPI endpoints. Each schema ensures that incoming requests contain valid, well-structured data and that outgoing responses conform to a consistent contract. These schemas also auto-generate OpenAPI documentation.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `order.py` | `OrderCreate`, `OrderUpdate`, `OrderResponse` — order request/response schemas (Phase 1) |
| `payment.py` | `PaymentRequest`, `PaymentResponse`, `InvoiceSchema` — payment data contracts (Phase 2 & 5) |
| `dispatch.py` | `DispatchCreate`, `AssignmentResponse` — dispatch assignment schemas (Phase 3) |
| `tracking.py` | `TrackingEventCreate`, `TrackingEventResponse` — GPS/location data schemas (Phase 4) |
| `report.py` | `ReportRequest`, `ReportResponse` — report generation parameters and results (Phase 5) |
| `user.py` | `UserCreate`, `UserResponse`, `LoginRequest` — authentication and user management |

## Design Patterns

- **Pydantic V2** — Modern Pydantic with `BaseModel` and `model_validator`
- **Nested schemas** — Complex payloads composed of reusable sub-schemas
- **Config with `from_attributes`** — Seamless ORM-to-Pydantic conversion