# Models

**Domain Models** — Internal Python records for the Smart Fleet Management System.

## Role & Purpose

This directory contains lightweight internal records used by the A1&ndash;A4 service layers. The
PostgreSQL schema is the database source of truth, and API validation/serialization remains in
`app/schemas/`.

## Key Components

| File | Responsibility |
|------|----------------|
| `order.py` | `Customer`, `Branch`, `Order`, and `OrderAssessment` records |
| `payment.py` | Payment method, payment, and receipt records |
| `dispatch.py` | Vehicle, driver, assignment, and shipment records |
| `tracking.py` | Tracking stream, point, and POD records |

## Design Patterns

- **Framework-light records** — Domain types do not open database connections or perform queries
- **SQL source of truth** — Foreign keys and relational constraints live in `supabase/schema.sql`
- **Shared enum imports** — Status values come from `app/core/enums.py`
