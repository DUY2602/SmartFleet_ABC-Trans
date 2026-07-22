# Tests

**Automated Test Suite** — Unit and integration tests for the Smart Fleet Management System backend.

## Role & Purpose

This directory contains foundation and Area A1 tests for core helpers, validation, services, API
routes, OpenAPI, CORS, and database-failure handling. It does not claim coverage for unimplemented
other-area workflows.

## Key Components

| File | Responsibility |
|------|----------------|
| `conftest.py` | FastAPI dependency override and deterministic fake fixture |
| `fakes/fake_supabase.py` | Focused table/RPC behavior used without live Supabase |
| `test_order_api.py` | A1 endpoint and integration-contract tests |
| `test_order_service.py` | Assessment and service-rule tests |
| `test_order_schemas.py` | Pydantic validation tests |
| `test_final_audit.py` | OpenAPI, CORS, malformed response, and RPC failure checks |

## Workflow Coverage

- **Shared core:** health, settings, enums, envelopes, and exception handlers.
- **Area A1:** customer, branch, order, assessment, and guarded completion behavior.
- **Integration boundaries:** fake payment/shipment states exercise completion only; they do not test
  the other members' route implementations.

## Running Tests

```bash
python -m pytest -q backend/tests
