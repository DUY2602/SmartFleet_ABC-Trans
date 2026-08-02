# Core

**Application Core Configuration** — Shared utilities, security, database setup, and foundational configuration.

## Role & Purpose

The core module provides database dependency wiring, environment configuration, shared enums,
response helpers, and exception handling. Login is implemented by the auth service; route and
ownership authorization is enforced in the application and presentation layers for this prototype.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `config.py` | Application settings loaded from environment variables (Supabase URL, API keys, etc.) |
| `supabase_client.py` | Lazy server-side Supabase client and FastAPI dependency |
| `enums.py` | Shared cross-area status and type values |
| `response.py` | Standard success and error response envelope |
| `exceptions.py` | Business errors and reusable FastAPI exception-handler registration |

## Workflow Coverage

- **Cross-cutting:** configuration, enums, response envelopes, and safe errors are available to all
  area routers.
- **Areas A1&ndash;A4:** all services use the lazy Supabase dependency and shared status values.
- **Authorization:** API role headers and Flask session roles are checked at operation boundaries;
  production managed identity and RLS remain explicit hardening work.
