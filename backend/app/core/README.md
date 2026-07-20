# Core

**Application Core Configuration** — Shared utilities, security, database setup, and foundational configuration.

## Role & Purpose

The core module provides the foundational infrastructure for the entire FastAPI application. It handles cross-cutting concerns such as database connectivity, authentication/authorization, environment configuration, and reusable utility functions. All other modules (api, services, models) depend on this package.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `config.py` | Application settings loaded from environment variables (Supabase URL, API keys, etc.) |
| `database.py` | Database session setup, engine configuration, and dependency for DB injection |
| `security.py` | Authentication helpers, JWT handling, API key validation, and password hashing |
| `dependencies.py` | Shared FastAPI dependency injection functions (e.g., `get_db`, `get_current_user`) |

## Workflow Coverage

- **Cross-cutting** — Security and config apply to all 5 phases
- **Phase 1 (Order & Approval):** Auth guards for order management endpoints
- **Phase 2 (Payment Processing):** Secure access to payment/financial routes
- **Phase 5 (Finalize Payment & Reporting):** Audit logging and access control for reports