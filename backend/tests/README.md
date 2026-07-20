# Tests

**Automated Test Suite** — Unit and integration tests for the Smart Fleet Management System backend.

## Role & Purpose

This directory contains all automated tests for the FastAPI backend. Tests are organized to cover every layer of the application — API endpoints, service logic, models, and schemas — ensuring the reliability and correctness of the 5-phase logistics workflow. A comprehensive test suite helps catch regressions early and supports confident refactoring.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `conftest.py` | Pytest fixtures — test database setup, mock clients, sample data factories |
| `test_api/` | Integration tests for API endpoints (orders, payments, dispatch, tracking, reports) |
| `test_services/` | Unit tests for service-layer business logic |
| `test_models/` | Tests for ORM model constraints, relationships, and validations |
| `test_schemas/` | Tests for Pydantic schema validation rules |

## Workflow Coverage

- **Phase 1:** Test order creation, validation, and approval workflows
- **Phase 2:** Test payment processing, invoice generation, and refund logic
- **Phase 3:** Test dispatch assignment algorithms and vehicle/driver allocation
- **Phase 4:** Test tracking event ingestion and status computation
- **Phase 5:** Test report generation and financial reconciliation

## Running Tests

```bash
pytest backend/tests/ -v