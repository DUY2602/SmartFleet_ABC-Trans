# Supabase

**Database & Backend-as-a-Service Integration** — Supabase client configuration, schema migrations, and database management.

## Role & Purpose

This directory contains the PostgreSQL schema and deterministic demo seed for Supabase. The current
application uses database tables and RPCs only; authentication, real-time subscriptions, and storage
are not implemented or claimed.

## Key Components

| File | Responsibility |
|------|----------------|
| `../app/core/supabase_client.py` | Lazy server-side Supabase client dependency |
| `seed.sql` | Deterministic branches, customers, vehicles, and drivers for development |
| `schema.sql` | Full database schema definition — tables, indexes, constraints, triggers, and RPCs |

## Workflow Coverage

- **All 5 phases** — The database underpins every phase of the logistics workflow
- **Phase 1:** `orders` table with approval status tracking
- **Phase 2:** `payment_methods`, `payments`, and `receipts`
- **Phase 3:** `vehicles`, `drivers`, and `dispatch_assignments`
- **Phase 4:** `shipments`, `trackings`, `tracking_points`, and `proof_of_deliveries`
- **Phase 5:** `report_generation_logs`

## Supabase Features Used

- **PostgreSQL** — Relational data storage with full SQL capabilities
- **JSONB** — Order search snapshots and payment-method detail records
- **Transactional functions** — Atomic assessment/status updates and guarded completion

## Applying the Database Files

1. Create a Supabase project for development.
2. Open its SQL editor.
3. Run `schema.sql` in full.
4. Run `seed.sql` in full.
5. Copy the project URL and an appropriate server-side key into the local `.env` file.

The current `schema.sql` includes development grants for the `anon` role so the existing server-side
API can read and write the demo tables without hitting permission errors. Re-run the schema after any
changes to refresh those grants in your Supabase project.

The seed uses deterministic integer IDs and advances the associated identity sequences. It does
not create orders, payments, shipments, credentials, or production-like secrets.

## Security and RLS

The assignment demo assumes all database access goes through the FastAPI server. RLS is therefore
documented but not enabled by `schema.sql`; enabling RLS without complete policies would make the
server integration fail unexpectedly. Before any direct browser access is allowed, enable RLS and
define least-privilege policies for every exposed table. Never send a service-role key to Flask
templates or browser JavaScript.

No live Supabase execution is implied by these repository files. Verify schema and seed execution
separately against the intended non-production project.

## Area A1 Assessment Compatibility

Approved assessments use a `NULL` reason, while rejected and clarification assessments store a
human-readable reason. Prompt 3 therefore makes `order_assessments.reason` nullable and includes a
rerunnable `ALTER COLUMN ... DROP NOT NULL` statement for databases that previously applied the
Prompt 2 schema. The one-assessment-per-order unique constraint and RPC upsert remain unchanged.
