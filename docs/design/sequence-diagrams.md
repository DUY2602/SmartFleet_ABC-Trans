# Area A1 Sequence Diagrams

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
  Browser->>Flask: GET /orders/{id}/assessment
  Flask->>FastAPI: GET order; GET assessment
  FastAPI-->>Browser: Rendered outcome via Flask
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

Frontend tests use the same principle with an injected `ApiClient` stub, so neither test layer
contacts a live FastAPI server or Supabase project.
