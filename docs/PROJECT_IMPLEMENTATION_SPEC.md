
# PROJECT_IMPLEMENTATION_SPEC.md

Version: 1.0

Purpose

This document is the SINGLE SOURCE OF TRUTH for implementing Assignment 3.

Every AI coding assistant (Antigravity Agent, Copilot, Cursor Agent, Claude Code, etc.) MUST follow this specification before generating any code.

This document was extracted from:

- Assignment 3 specification
- Team framework
- Sprint task allocation
- Existing repository source code
- Existing database schema
- Existing implementations from Long (A1)
- Existing implementations from Huy (A4)

The AI MUST NOT redesign the architecture.

The AI MUST NOT optimize existing patterns.

The AI MUST imitate the existing project implementation.

---

# 1. PROJECT ARCHITECTURE

The project is organized as four logical layers.

Browser
↓

Flask Frontend

↓

FastAPI Backend

↓

Supabase PostgreSQL

Business logic exists ONLY inside the backend Service layer.

Database logic exists ONLY inside Supabase.

Models NEVER access database.

Schemas NEVER access database.

Routers NEVER contain business logic.

---

# 2. TEAM MODULE OWNERSHIP

Area A1

Owner

Nguyen Hoang Long

Responsible for

- Customer
- Branch
- Order
- Assessment
- Order Completion

Files

backend/app/models/order.py

backend/app/schemas/order_schema.py

backend/app/services/order_service.py

backend/app/api/order_routes.py

frontend/order/*

---

Area A2

Owner

Khang

Responsible for

Payment

Receipt

Payment Method

Files

backend/app/models/payment.py

backend/app/schemas/payment_schema.py

backend/app/services/payment_service.py

backend/app/api/payment_routes.py

---

Area A3

Owner

Duy

Responsible for

Dispatch

Vehicle

Driver

Assignment

---

Area A4

Owner

Huy

Responsible for

Shipment

Tracking

Tracking Point

Proof of Delivery

---

# 3. IMPLEMENTATION DEPENDENCY

Order

↓

Payment

↓

Dispatch

↓

Tracking

Order is the foundation.

Payment MUST follow Order.

Tracking depends on Payment.

Dispatch depends on Order.

Tracking depends on Dispatch.

Never reverse these dependencies.

---

# 4. FILE OWNERSHIP

Payment module MAY modify

backend/app/models/payment.py

backend/app/schemas/payment_schema.py

backend/app/services/payment_service.py

backend/app/api/payment_routes.py

backend/tests/test_payment_service.py

backend/tests/test_payment_api.py

backend/tests/fakes/fake_supabase.py

---

Payment module MUST NEVER modify

backend/app/models/order.py

backend/app/services/order_service.py

backend/app/api/order_routes.py

backend/app/models/tracking.py

backend/app/services/tracking_service.py

backend/app/schemas/tracking_schema.py

backend/app/api/tracking_routes.py

backend/app/core/*

backend/supabase/schema.sql

---

# 5. DATABASE OWNERSHIP

Payment module may READ

orders

Payment module may WRITE

payment_methods

payments

receipts

Payment module MUST NEVER write

shipments

tracking_points

proof_of_deliveries

dispatch_assignments

vehicles

drivers

---

# 6. PROJECT DECISION PRIORITY

Whenever conflicts appear,

the following priority MUST be used.

Priority 1

Framework

↓

Priority 2

Sprint Plan

↓

Priority 3

Existing Order implementation

↓

Priority 4

Database Schema

↓

Priority 5

Tracking implementation

↓

Priority 6

AI reasoning

AI reasoning is always the LAST priority.

The AI MUST NEVER override the framework.

---

# 7. GENERAL AI RULES

The AI is NOT allowed to redesign the project.

The AI is NOT allowed to optimize architecture.

The AI is NOT allowed to invent patterns.

The AI is NOT allowed to create helper files.

The AI is NOT allowed to create utility modules.

The AI is NOT allowed to create BaseService.

The AI is NOT allowed to create BaseRepository.

The AI is NOT allowed to introduce dependency injection patterns not already present.

The AI must COPY existing implementation patterns.

Not create new ones.

---

# 8. COPY STRATEGY

Whenever implementing Payment,

always ask

"Does Order already implement this pattern?"

If YES

↓

Copy it.

↓

Replace Order business logic with Payment business logic.

If NO

↓

Check Tracking.

If still NO

↓

Check Framework.

If Framework does not require it,

DO NOT IMPLEMENT.

---

# 9. SOURCE OF TRUTH

The implementation must always be based on

Framework

Sprint

Existing source code

Database schema

Never based on assumptions.

Never based on AI preference.

Never based on best practices alone.

Consistency with the repository is more important than theoretical perfection.


---

# 10. FOLDER RESPONSIBILITIES

The backend follows a strict layered architecture.

Each folder has a single responsibility.

Business logic must never leak across layers.

============================================================

backend/app/models/

Purpose

Represent database tables only.

Responsibilities

- Define Pydantic BaseModel classes.
- Map one model field to one database column.
- Use the same naming as schema.sql.
- Represent data only.

Allowed

✓ BaseModel
✓ Type annotations
✓ Enum fields
✓ Decimal
✓ AwareDatetime
✓ __all__

Forbidden

✗ Business logic

✗ Database queries

✗ Helper methods

✗ Validators

✗ API response generation

✗ Service calls

Every model should remain a pure data container.

============================================================

backend/app/schemas/

Purpose

Represent API request and response payloads.

Responsibilities

- Validate client input.
- Define API output structures.
- Perform lightweight field validation.

Allowed

✓ BaseModel

✓ Request DTO

✓ Response DTO

✓ field_validator

✓ Field(...)

Forbidden

✗ Database access

✗ Business rules

✗ Calling services

✗ Supabase queries

✗ Mapping database records

Schemas exist only for communication with API clients.

============================================================

backend/app/services/

Purpose

Contain all business logic.

Responsibilities

- Validate business rules.
- Read from database.
- Write to database.
- Call Supabase RPC functions.
- Raise BusinessError.
- Convert database results into models.

Allowed

✓ Supabase queries

✓ RPC

✓ Business validation

✓ Mapping

✓ Static methods

Forbidden

✗ APIRouter

✗ HTML rendering

✗ Jinja

✗ HTTP response construction

Services are the only layer allowed to contain business logic.

============================================================

backend/app/api/

Purpose

Expose REST endpoints.

Responsibilities

- Declare routes.
- Receive validated schemas.
- Inject dependencies.
- Call service methods.
- Wrap responses using ApiResponse.

Allowed

✓ APIRouter

✓ Depends

✓ Annotated

✓ Query

✓ Path

✓ HTTP Status

✓ success_response()

Forbidden

✗ Business logic

✗ Database queries

✗ Complex validation

Routers should remain thin.

============================================================

backend/app/core/

Purpose

Shared infrastructure.

Contains

Enums

Exceptions

Config

Response wrappers

Supabase configuration

Authentication helpers

Payment MUST NEVER modify anything inside backend/app/core/.

============================================================

backend/supabase/

Purpose

Database definition.

Contains

Tables

Indexes

Constraints

Functions

Triggers

Seed data

The Payment module MUST follow schema.sql.

Never modify schema.sql during Assignment 3.

---

# 11. IMPORT CONVENTION

The import order MUST match the existing repository.

Always group imports in the following order.

Python Standard Library

Example

from decimal import Decimal

from typing import Any

---

Third Party Libraries

Example

from pydantic import BaseModel

from pydantic import AwareDatetime

from pydantic import Field

---

Project Core

Example

from backend.app.core.enums import PaymentStatus

from backend.app.core.exceptions import BusinessError

from backend.app.core.response import ApiResponse

---

Project Models

Example

from backend.app.models.payment import Payment

---

Project Schemas

Example

from backend.app.schemas.payment_schema import PaymentResponse

---

Services

Only when required.

Never create circular imports.

---

Rules

Always use absolute imports.

Never use relative imports.

Correct

from backend.app.models.order import Order

Wrong

from ..models.order import Order

Wrong

from models.order import Order

---

# 12. NAMING CONVENTION

Classes

PascalCase

Example

PaymentService

PaymentResponse

ReceiptResponse

---

Functions

snake_case

Example

create_payment()

get_receipt()

---

Variables

snake_case

Example

payment_id

order_id

receipt_reference

---

Database

Exactly match schema.sql.

Never rename database columns.

---

Files

snake_case.py

Example

payment_service.py

payment_schema.py

payment_routes.py

---

Enums

Never redefine.

Always reuse backend.app.core.enums.

---

# 13. TYPE CONVENTION

Money

Decimal

Never float.

---

Timestamp

AwareDatetime

Never string.

---

Nullable

type | None

Example

gateway_detail: dict[str, Any] | None

---

Identifiers

int

---

JSON

dict[str, Any]

---

Collections

list[T]

---

Enums

Always use enum types.

Never use raw strings.

---

# 14. MODEL CONVENTION

Payment models MUST imitate order.py.

Rules

Every class inherits BaseModel.

No methods.

No validators.

No helper functions.

No database access.

No business logic.

Field names exactly match schema.sql.

Use Decimal for financial values.

Use AwareDatetime for timestamps.

Export using __all__.

Do not invent fields.

Do not omit NOT NULL columns.

---

# 15. SCHEMA CONVENTION

Payment schemas MUST imitate order_schema.py.

Rules

Separate Request models from Response models.

Validate client input.

Never contain database logic.

Never perform business validation.

Use field_validator only when the same validation style already exists in the project.

Never create schemas for entities that are not exposed through API endpoints.

Schema classes are driven by API contracts,
NOT by database tables.

When an endpoint does not exist,
do not invent request/response schemas.

Never expose internal database models directly.



---

# 16. SERVICE IMPLEMENTATION CONVENTION

PaymentService MUST be implemented by COPYING the structure of
backend/app/services/order_service.py.

Do NOT redesign the service architecture.

The goal is to make PaymentService appear as if it was written by
the same developer who wrote OrderService.

============================================================

General Rules

Service classes are stateless.

Never instantiate a Service class.

Every public method must be declared as

@staticmethod

Example

class PaymentService:

    @staticmethod
    def create_payment(...):

    ...

============================================================

Responsibilities

Service layer is responsible for

✓ Business validation

✓ Reading database

✓ Writing database

✓ Calling RPC

✓ Mapping database rows

✓ Raising BusinessError

✓ Returning domain models or DTOs

Service layer is NOT responsible for

✗ HTTP routing

✗ API Response wrapping

✗ HTML rendering

✗ Session handling

============================================================

Business Validation

Business rules belong ONLY inside the Service layer.

Never move business validation into

Models

Schemas

Routers

============================================================

Database Access

All Supabase access must happen here.

Never query Supabase inside

models

schemas

routers

============================================================

BusinessError

Every business failure must raise

BusinessError

Never return

None

False

{}

[]

Example

raise BusinessError(
    status_code=404,
    message="Payment not found",
    error_code="PAYMENT_NOT_FOUND"
)

============================================================

RPC Usage

If schema.sql already provides an RPC,

reuse it.

Never reimplement existing SQL logic in Python.

============================================================

Return Type

Return

Domain Models

or

DTO dictionaries

following the same style used by OrderService.

---

# 17. ROUTER IMPLEMENTATION CONVENTION

Payment routes MUST imitate

backend/app/api/order_routes.py

============================================================

Responsibilities

Receive requests.

Validate schemas.

Inject dependencies.

Call Service methods.

Wrap responses.

Nothing else.

============================================================

Allowed

✓ APIRouter

✓ Depends

✓ Annotated

✓ Path

✓ Query

✓ HTTPException mapping

✓ success_response()

============================================================

Forbidden

✗ Business rules

✗ Database queries

✗ SQL

✗ RPC

✗ Complex validation

============================================================

Dependency Injection

Always follow the same dependency style used by Order routes.

Never invent another dependency style.

============================================================

Response

Always return

ApiResponse[T]

using

success_response()

Never return raw dictionaries.

Never return raw BaseModels.

Never manually build JSON responses.

---

# 18. SUPABASE QUERY CONVENTION

All queries MUST imitate the existing repository.

============================================================

Read

client.table("payments") 
    .select("*")
    .eq("payment_id", payment_id)
    .execute()

============================================================

Insert

client.table("payments") 
    .insert(payload)
    .execute()

============================================================

Update

client.table("payments") 
    .update(payload)
    .eq("payment_id", payment_id)
    .execute()

============================================================

Delete

client.table("payments") 
    .delete()
    .eq("payment_id", payment_id)
    .execute()

============================================================

RPC

client.rpc(
    "rpc_name",
    payload
).execute()

============================================================

Rules

Always call execute().

Always read data from response.data.

Never execute raw SQL.

Never concatenate SQL strings.

---

# 19. RESPONSE CONVENTION

Every successful endpoint MUST return

ApiResponse[T]

generated using

success_response()

Example

return success_response(

    data=response,

    message="Payment created successfully."

)

============================================================

Error responses

BusinessError

must be allowed to propagate.

Never catch BusinessError only to rebuild it.

============================================================

Never return

dict

list

tuple

raw model

without ApiResponse.

---

# 20. EXCEPTION CONVENTION

Business failures

↓

BusinessError

Configuration failures

↓

SupabaseConfigurationError

Unexpected failures

↓

Existing FastAPI global handlers

============================================================

Never expose

Stack traces

SQL messages

Internal exceptions

============================================================

Always use stable error codes.

Example

PAYMENT_NOT_FOUND

PAYMENT_ALREADY_EXISTS

INVALID_PAYMENT_STATUS

ORDER_NOT_PAYABLE

---

# 21. PAYMENT IMPLEMENTATION CONTRACT

Payment module owns ONLY

payment_methods

payments

receipts

============================================================

Payment MAY READ

orders

============================================================

Payment MUST NEVER modify

orders

tracking

dispatch

frontend

core

============================================================

Payment MUST NEVER introduce

new database tables

new enums

new folders

new architectures

new helper frameworks

============================================================

Payment MUST follow

Framework

↓

Sprint

↓

Order implementation

↓

Database schema

---

# 22. IMPLEMENTATION CHECKLIST

Every Payment file must pass all checks below.

MODELS

✓ Matches schema.sql

✓ BaseModel only

✓ No methods

✓ No validators

✓ Uses Decimal

✓ Uses AwareDatetime

✓ Uses __all__

============================================================

SCHEMAS

✓ Request models

✓ Response models

✓ Validation only

✓ No database access

✓ No business logic

============================================================

SERVICES

✓ Static methods

✓ BusinessError

✓ Supabase queries

✓ No routing

✓ No HTML

============================================================

ROUTERS

✓ APIRouter

✓ Depends

✓ ApiResponse

✓ success_response

✓ Thin layer

---

# 23. AI DECISION RULES

Before writing any code,

the AI MUST execute this decision process.

Step 1

Does Order already implement this?

YES

↓

Copy it.

NO

↓

Step 2

Does Tracking implement this?

YES

↓

Reuse the same pattern.

NO

↓

Step 3

Does Framework require it?

YES

↓

Implement exactly as specified.

NO

↓

STOP.

Report the conflict.

Never invent a solution.

---

# 24. GOLDEN RULE

The objective is NOT to produce the best software.

The objective is to produce code that is indistinguishable from the
existing codebase.

If two solutions are technically equivalent,

always choose the one that most closely resembles
Long's implementation.

Repository consistency is more important than personal preference,
optimization, or AI-generated architecture.



---

# 25. PAYMENT IMPLEMENTATION ROADMAP

The Payment module MUST be implemented in the following order.

Never change this order.

============================================================

STEP 1

Implement

backend/app/models/payment.py

Reference

backend/app/models/order.py

Goal

Represent database tables using BaseModel.

Status

Completed.

============================================================

STEP 2

Implement

backend/app/schemas/payment_schema.py

Reference

backend/app/schemas/order_schema.py

Goal

Create Request and Response DTOs.

Validation only.

No business logic.

============================================================

STEP 3

Implement

backend/app/services/payment_service.py

Reference

backend/app/services/order_service.py

Goal

Implement all Payment business logic.

Database access.

BusinessError.

Supabase.

RPC.

============================================================

STEP 4

Implement

backend/app/api/payment_routes.py

Reference

backend/app/api/order_routes.py

Goal

Expose REST endpoints.

No business logic.

============================================================

STEP 5

Implement

backend/tests/test_payment_service.py

Reference

Existing Order tests.

Goal

Verify business rules.

============================================================

STEP 6

Implement

backend/tests/test_payment_api.py

Reference

Existing API tests.

Goal

Verify endpoint behavior.

---

# 26. PAYMENT DEPENDENCY GRAPH

Payment depends on

Order

Payment never depends on

Dispatch

Tracking

Frontend

============================================================

Allowed imports

backend.app.core.*

backend.app.models.payment

backend.app.models.order

backend.app.schemas.payment_schema

backend.app.services.order_service

============================================================

Forbidden imports

backend.app.services.tracking_service

backend.app.services.dispatch_service

frontend.*

backend.app.api.order_routes

backend.app.api.tracking_routes

---

# 27. COPY MATRIX

The Payment module MUST imitate the following files.

============================================================

payment.py

↓

Copy structure from

order.py

============================================================

payment_schema.py

↓

Copy structure from

order_schema.py

============================================================

payment_service.py

↓

Copy structure from

order_service.py

============================================================

payment_routes.py

↓

Copy structure from

order_routes.py

============================================================

Only business logic changes.

Everything else should remain stylistically identical.

---

# 28. WHAT THE AI MUST NEVER DO

Never create files outside Sprint.

Never rename existing modules.

Never introduce Repository pattern.

Never introduce Unit of Work.

Never introduce BaseService.

Never introduce generic CRUD helpers.

Never introduce dependency injection frameworks.

Never introduce utility packages.

Never introduce helper modules.

Never introduce decorators not already used.

Never introduce middleware.

Never introduce asynchronous architecture if existing code is synchronous.

Never change folder structure.

Never reorganize imports differently from existing files.

Never optimize teammate code.

Never reformat teammate code.

Never rewrite Order module.

Never rewrite Tracking module.

---

# 29. CONFLICT HANDLING

Whenever conflicts exist between

Framework

Sprint

Existing code

Database schema

the AI MUST NOT make a decision.

Instead,

report

Conflict

Reason

Affected files

Suggested options

Wait for user confirmation.

The AI must never silently resolve conflicts.

---

# 30. CODE REVIEW CHECKLIST

Before considering any implementation complete,
verify all items below.

============================================================

Architecture

✓ Correct layer

✓ Correct ownership

✓ Correct dependencies

============================================================

Imports

✓ Absolute imports

✓ Correct ordering

✓ No circular imports

============================================================

Models

✓ Matches schema.sql

✓ BaseModel

✓ Decimal

✓ AwareDatetime

✓ __all__

✓ No methods

============================================================

Schemas

✓ Request DTO

✓ Response DTO

✓ Validation only

✓ No database logic

============================================================

Services

✓ Static methods

✓ BusinessError

✓ Supabase

✓ No router logic

============================================================

Routers

✓ APIRouter

✓ Depends

✓ success_response

✓ ApiResponse

✓ Thin layer

============================================================

Ownership

✓ No teammate files modified

✓ No framework violation

✓ No Sprint violation

---

# 31. AGENT EXECUTION MODE

When implementing code,
the AI MUST operate in IMPLEMENTATION MODE.

Implementation Mode means

Do not analyze architecture.

Do not summarize repository.

Do not explain design patterns.

Do not redesign classes.

Do not optimize code.

Do not invent abstractions.

Do not generate documentation.

Do not create examples unless requested.

Only perform the requested implementation.

---

# 32. AGENT WORKFLOW

For every implementation request,
follow exactly this workflow.

Step 1

Locate the equivalent implementation in Order.

↓

Step 2

Copy its structure.

↓

Step 3

Replace business entities with Payment.

↓

Step 4

Check against Framework.

↓

Step 5

Check against Sprint ownership.

↓

Step 6

Check schema.sql compatibility.

↓

Step 7

Generate code.

Never skip any step.

---

# 33. SUCCESS CRITERIA

An implementation is considered successful ONLY IF

✓ It follows the Framework.

✓ It follows the Sprint plan.

✓ It matches the repository style.

✓ It respects module ownership.

✓ It introduces no new architecture.

✓ It can be merged without requiring structural refactoring.

The primary objective is repository consistency,
not architectural perfection.

---

# 34. TEMPORARY DOCUMENT NOTICE

This document exists ONLY to guide AI coding assistants
during Assignment 3 development.

It is NOT part of the production application.

It MUST NOT be committed to GitHub.

It MUST NOT be submitted as part of the assignment.

After all Payment tasks have been completed and merged,
this file should be deleted from the project workspace.

---

END OF PROJECT_IMPLEMENTATION_SPEC.md

---

END OF PART 3
