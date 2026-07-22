# Models

**Domain Models** — Internal Python records for the Smart Fleet Management System.

## Role & Purpose

This directory contains lightweight internal records used by the A1 service layer. The PostgreSQL
schema is the database source of truth, and API validation/serialization remains in `app/schemas/`.

## Key Components

| File | Responsibility |
|------|----------------|
| `order.py` | Implemented `Customer`, `Branch`, `Order`, and `OrderAssessment` records (Area A1) |
Other-area Python domain files are not implemented here; their shared relational structures are
defined in `backend/supabase/schema.sql`.

## Design Patterns

- **Framework-light records** — Domain types do not open database connections or perform queries
- **SQL source of truth** — Foreign keys and relational constraints live in `supabase/schema.sql`
- **Shared enum imports** — Status values come from `app/core/enums.py`
