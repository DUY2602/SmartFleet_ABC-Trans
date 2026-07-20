# Models

**SQLAlchemy ORM Models** — Database table definitions and relationships for the Smart Fleet Management System.

## Role & Purpose

This directory defines the database schema using SQLAlchemy ORM models. Each model corresponds to a database table and encapsulates the fields, constraints, and relationships that store the system's persistent data. These models are used throughout the API layer, services, and database migrations.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `order.py` | `Order` model — order details, status, customer info, approval workflow (Phase 1) |
| `payment.py` | `Payment` / `Invoice` models — transaction records, payment status, invoice data (Phase 2 & 5) |
| `vehicle.py` | `Vehicle` model — fleet inventory, vehicle specifications, availability (Phase 3) |
| `driver.py` | `Driver` model — driver profiles, licenses, certifications, assignment history (Phase 3) |
| `dispatch.py` | `Dispatch` / `Assignment` models — trip assignments linking orders to vehicles/drivers (Phase 3) |
| `tracking.py` | `TrackingEvent` model — GPS coordinates, timestamps, status logs (Phase 4) |
| `report.py` | `Report` model — generated report metadata, parameters, output references (Phase 5) |

## Design Patterns

- **Declarative Base** — All models inherit from SQLAlchemy's `declarative_base()`
- **Relationship mapping** — Foreign keys and relationships for efficient querying
- **Enum status fields** — Structured status tracking (e.g., `OrderStatus`, `PaymentStatus`)