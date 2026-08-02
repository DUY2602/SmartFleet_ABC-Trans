# A1–A4 Sequence Diagrams

## Create and assess an order

```mermaid
sequenceDiagram
  actor User
  participant Browser
  participant Flask
  participant FastAPI
  participant OrderService
  participant Supabase

  User->>Browser: Open new-order page
  Browser->>Flask: GET /orders/new
  Flask->>FastAPI: GET /api/v1/branches
  FastAPI->>OrderService: list_branches(client)
  OrderService->>Supabase: SELECT branches
  Supabase-->>Browser: Branch-backed HTML via service/API/Flask
  User->>Browser: Submit shipment form
  Browser->>Flask: POST /orders/new + CSRF
  Flask->>FastAPI: POST /api/v1/orders
  FastAPI->>OrderService: create_order(request, client)
  OrderService->>Supabase: Verify customer and branch; INSERT order
  Supabase-->>Flask: Success envelope with order_id
  Flask-->>Browser: 302 to GET confirmation (PRG)
  User->>Browser: Select Assess order
  Browser->>Flask: POST /orders/{id}/assess + CSRF
  Flask->>FastAPI: POST /api/v1/orders/{id}/assess
  FastAPI->>OrderService: assess_order(client, id)
  OrderService->>Supabase: SELECT AVAILABLE vehicle capacity at origin
  OrderService->>Supabase: RPC assessment upsert + status update
  Supabase-->>Flask: Assessment success envelope
  Flask-->>Browser: 302 to result
  Browser->>Flask: GET /orders/{id}/detail
  Flask->>FastAPI: GET /api/v1/order-lifecycles/{id}
  FastAPI->>Supabase: Batch lifecycle reads
  FastAPI-->>Browser: Aggregate timeline and outcome via Flask
```

## Role-based Action Centre aggregate read

```mermaid
sequenceDiagram
  actor User
  participant Browser
  participant Flask as Flask Dashboard
  participant API as FastAPI Lifecycle API
  participant Service as LifecycleService
  participant DB as Supabase

  User->>Browser: Open Action Centre
  Browser->>Flask: GET /dashboard/
  Flask->>API: GET /order-lifecycles + customer_id or driver_id
  API->>Service: list_order_lifecycles(scope)
  Service->>DB: Batch-read A1–A4 tables
  DB-->>Service: Orders and connected records
  Service-->>API: Scoped lifecycle list
  API-->>Flask: One aggregate response
  Flask-->>Browser: Role queues + contextual next actions
```

## Clarification correction trace

```mermaid
sequenceDiagram
  actor Customer
  participant Browser
  participant Flask
  participant API as FastAPI Orders API
  participant Service as OrderService
  participant DB as Supabase

  Customer->>Browser: Create correction from clarification
  Browser->>Flask: GET /orders/new?corrected_from=ORD
  Flask->>API: GET /order-lifecycles/ORD
  API-->>Flask: Owned order requiring clarification
  Flask-->>Browser: Prefilled form + immutable-original notice
  Customer->>Browser: Submit corrected values
  Browser->>Flask: POST /orders/new + corrected_from_order_id
  Flask->>API: POST /api/v1/orders
  API->>Service: create_order(request)
  Service->>DB: Recheck original customer and clarification state
  Service->>DB: INSERT new order with JSON trace
  DB-->>Browser: New ORD via PRG; original unchanged
```

## Dispatch intelligence and authoritative assignment

```mermaid
sequenceDiagram
  actor Admin
  participant Browser
  participant Flask
  participant API as FastAPI Dispatch API
  participant Service as DispatchService
  participant RPC as Supabase RPC

  Browser->>Flask: GET /dispatch/{order}/assign
  Flask->>API: GET /dispatches/resource-intelligence?order_id
  API->>Service: get_resource_intelligence(order)
  Service-->>Browser: Branch/status/capacity decisions via API/Flask
  Admin->>Browser: Select eligible vehicle and driver
  Browser->>Flask: POST assignment
  Flask->>API: POST /dispatches
  API->>Service: create_dispatch_assignment(request)
  Service->>Service: Recheck order, branch, status and volume
  Service->>RPC: Atomic assignment + reservation + shipment
  RPC-->>Browser: Assignment and SHP confirmation via API/Flask
```

## Refresh-based tracking visualisation

```mermaid
sequenceDiagram
  actor User as Customer/Admin/Driver
  participant Browser
  participant Flask
  participant API as FastAPI Lifecycle API
  participant DB as Supabase

  User->>Browser: Open or refresh tracking
  Browser->>Flask: GET /tracking/{order}
  Flask->>API: GET /order-lifecycles/{order}
  API->>DB: Read shipment, tracking points and POD
  DB-->>Flask: Time-ordered points via aggregate API
  Flask->>Flask: Exclude invalid coordinates; build route and events
  Flask-->>Browser: SVG route, last update, event history
  opt Assigned driver mutation
    Browser->>Flask: POST point, milestone or POD + CSRF
    Flask->>API: Existing protected tracking endpoint
    API->>DB: Validate and persist mutation
    API-->>Browser: PRG back to refreshed aggregate
  end
```

## Gateway attempt ledger and retry cap

```mermaid
sequenceDiagram
  actor Customer
  participant Browser
  participant Flask
  participant API as FastAPI Payment API
  participant Service as PaymentService
  participant DB as Supabase

  Browser->>Flask: GET /payments/{order}/process
  Flask->>API: GET /order-lifecycles/{order}
  API-->>Browser: PAY identifier, status and attempt_count via Flask
  loop At most three failed attempts
    Customer->>Browser: Submit simulated gateway outcome
    Browser->>Flask: POST payment + CSRF
    Flask->>API: POST /payments
    API->>Service: create or retry payment
    Service->>DB: Persist status and attempt_count
    DB-->>Browser: Updated ledger via PRG
  end
  Service-->>Browser: Third failure rejects; no fourth mutation
```

## Completion integration

```mermaid
sequenceDiagram
  participant Tracking as Tracking/POD Area
  participant Payment as Payment Area
  participant API as FastAPI A1
  participant Service as OrderService
  participant RPC as Supabase RPC

  Payment->>RPC: Persist payment.status = PAID
  Tracking->>RPC: Persist shipment.current_milestone = DELIVERED
  alt Either integrating area coordinates completion
    Tracking->>API: PATCH /api/v1/orders/{id}/complete
  else Payment area coordinates completion
    Payment->>API: PATCH /api/v1/orders/{id}/complete
  end
  API->>Service: complete_order(client, id)
  Service->>RPC: complete_order_if_ready(p_order_id)
  RPC->>RPC: Lock order; check shipment and payment
  alt Both prerequisites satisfied
    RPC-->>Service: completed = true
    Service-->>API: COMPLETED
    API-->>Tracking: 200 success envelope
  else A prerequisite is missing
    RPC-->>Service: completed = false
    Service-->>API: BusinessError
    API-->>Tracking: 409 ORDER_NOT_READY_TO_COMPLETE
  end
```

## Isolated backend tests

```mermaid
sequenceDiagram
  participant Pytest
  participant Client as FastAPI TestClient
  participant Override as Dependency Override
  participant Fake as Fake Supabase

  Pytest->>Fake: Arrange deterministic rows and RPC outcome
  Pytest->>Override: Replace get_supabase_client
  Pytest->>Client: Send HTTP request
  Client->>Override: Resolve database dependency
  Override-->>Client: Fake Supabase
  Client->>Fake: Table/RPC operations
  Fake-->>Client: Supabase-compatible data
  Client-->>Pytest: Status + standard envelope
  Pytest->>Pytest: Assert data, transitions, safe errors
```

Frontend tests use the same principle with an injected `ApiClient` stub, so neither automated test
layer contacts a live FastAPI server or Supabase project. Live verification remains a separate,
explicitly labelled development-environment activity.
