# Supabase

**Database & Backend-as-a-Service Integration** — Supabase client configuration, schema migrations, and database management.

## Role & Purpose

This directory manages the integration with Supabase, which serves as the primary database (PostgreSQL) and provides additional backend services such as authentication, real-time subscriptions, and storage. It contains the Supabase client initialization, migration scripts, and seed data definitions that define the database schema for the entire 5-phase logistics workflow.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `client.py` | Supabase client initialization — configured with project URL and service role key |
| `migrations/` | SQL migration scripts for schema versioning and table creation |
| `seed.sql` | Seed data for development/testing — sample orders, vehicles, drivers, payments |
| `schema.sql` | Full database schema definition — tables, indexes, constraints, and RLS policies |

## Workflow Coverage

- **All 5 phases** — The database underpins every phase of the logistics workflow
- **Phase 1:** `orders` table with approval status tracking
- **Phase 2:** `payments` and `invoices` tables
- **Phase 3:** `vehicles`, `drivers`, and `dispatches` tables
- **Phase 4:** `tracking_events` table with geospatial indexing
- **Phase 5:** `reports` table for generated report metadata

## Supabase Features Used

- **PostgreSQL** — Relational data storage with full SQL capabilities
- **Row Level Security (RLS)** — Fine-grained access control per table
- **Realtime** — Live updates for tracking and status changes
- **Authentication** — User management and JWT-based auth