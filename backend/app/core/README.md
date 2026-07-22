# Core

**Application Core Configuration** — Shared utilities, security, database setup, and foundational configuration.

## Role & Purpose

The core module provides database dependency wiring, environment configuration, shared enums,
response helpers, and exception handling. Authentication and authorization are not implemented.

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
- **Area A1:** the order service uses the lazy Supabase dependency and shared status values.
- **Future areas:** may reuse this foundation, but must add and document their own authentication,
  authorization, and audit requirements.
