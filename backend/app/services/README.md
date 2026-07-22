# Services

**Business Logic Layer** — Core domain logic, algorithms, and orchestration for the Smart Fleet Management System.

## Role & Purpose

The services directory currently contains A1 business and Supabase data-access logic. It separates
rules from HTTP routes and accepts an injected client so the behavior is testable without a network.

## Key Components

| File | Responsibility |
|------|----------------|
| `order_service.py` | Implemented customer/branch access, order lifecycle, assessment, and completion (Area A1) |
Other-area service files are not implemented.

## Design Patterns

- **Service Layer Pattern** — Encapsulates business logic away from HTTP concerns
- **Supabase-compatible protocol** — Focused data-access boundary for testability

Area A1 services accept a Supabase-compatible client argument. They never construct a live client,
which allows API and service tests to use the focused in-memory fake.
