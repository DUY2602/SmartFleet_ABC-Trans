# Area A1 Architecture

```mermaid
flowchart TB
  Browser[Browser: HTML forms] --> Flask[Flask frontend routes]
  Flask --> ApiClient[ApiClient: server-side HTTP]
  ApiClient --> Routes[FastAPI Area A1 routes]
  Routes --> Schemas[Pydantic request/response schemas]
  Routes --> Service[Order service]
  Service --> Enums[Shared enums]
  Service --> Client[Injectable Supabase client]
  Client --> DB[(Supabase PostgreSQL)]
  Service --> AssessRPC[Assessment transactional RPC]
  Service --> CompleteRPC[Completion guard RPC]
  AssessRPC --> DB
  CompleteRPC --> DB
  Routes --> Envelope[Response and exception helpers]

  OtherRouters[Payment / dispatch / tracking router seams] -. share core .-> Envelope
  OtherRouters -. consume Order contract .-> Routes

  Pytest[Pytest] --> TestClient[FastAPI TestClient]
  TestClient --> Override[Dependency override]
  Override --> Fake[Focused Fake Supabase]
  Fake -. reproduces RPC contract .-> Service
  Pytest --> FlaskStub[Injected Flask ApiClient stub]
  FlaskStub --> Flask
```

## Responsibilities

- The browser submits server-rendered forms only to Flask. JavaScript adds convenience behavior but
  never receives a FastAPI base URL or duplicates assessment rules.
- Flask owns presentation, CSRF validation, temporary demo customer choices, and safe error UX.
- `ApiClient` applies timeouts and converts FastAPI envelopes and transport failures into one stable
  frontend result type.
- FastAPI routes validate transport data and remain thin; `OrderService` owns existence checks,
  assessment priority, capacity calculation, state guards, and completion orchestration.
- Pydantic schemas and shared enums keep the REST and SQL contracts aligned. Response/error helpers
  apply the same envelope to success, validation, business, HTTP, and unexpected errors.
- The Supabase dependency is created lazily and can be replaced in tests, so imports, `/health`, and
  the default suite do not need credentials or a network.
- Assessment and status update are one PostgreSQL RPC transaction. Completion also uses an RPC so
  shipment and payment prerequisites are read and the order is updated under one database lock.

The other team routers remain deliberately empty integration seams; this diagram does not imply
that Payment, Dispatch, Tracking/POD, or Reporting routes are implemented.
