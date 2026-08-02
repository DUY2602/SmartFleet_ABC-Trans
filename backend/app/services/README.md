# Services

**Business Logic Layer** — Core domain logic, algorithms, and orchestration for the Smart Fleet Management System.

## Role & Purpose

The services directory contains the A1&ndash;A4 business rules and Supabase data-access logic. It
separates rules from HTTP routes and accepts an injected client so behavior is testable without a
network.

## Key Components

| File | Responsibility |
|------|----------------|
| `order_service.py` | Customer/branch access, order lifecycle, assessment, and completion |
| `payment_service.py` | Payment methods, strategies, retries, settlement, and receipts |
| `dispatch_service.py` | Resource validation, atomic assignment, and shipment creation |
| `tracking_service.py` | Tracking streams, GPS, milestones, POD, and guarded completion |

## Design Patterns

- **Service Layer Pattern** — Encapsulates business logic away from HTTP concerns
- **Supabase-compatible protocol** — Focused data-access boundary for testability

All services accept a Supabase-compatible client argument. They never construct a live client,
which allows API and service tests to use the focused in-memory fake.
