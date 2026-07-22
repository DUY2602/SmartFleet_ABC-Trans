# Order Lifecycle

```mermaid
stateDiagram-v2
  [*] --> PENDING_APPROVAL: Order created [Long]
  PENDING_APPROVAL --> PENDING_CLARIFICATION: Missing service type [Long]
  PENDING_APPROVAL --> APPROVED_PENDING_PAYMENT: Sufficient available capacity [Long]
  PENDING_APPROVAL --> REJECTED: Requested volume exceeds capacity [Long]
  PENDING_CLARIFICATION --> APPROVED_PENDING_PAYMENT: Corrected data then reassessed [Long service capability]
  PENDING_CLARIFICATION --> REJECTED: Corrected data still exceeds capacity [Long service capability]

  APPROVED_PENDING_PAYMENT --> CONFIRMED_FOR_DISPATCH: Payment workflow [A2 integration]
  CONFIRMED_FOR_DISPATCH --> DISPATCHED: Vehicle and driver assigned [A3 integration]
  DISPATCHED --> COMPLETED: DELIVERED and PAID, completion endpoint [A1 guard with A2/A4 data]
  COMPLETED --> COMPLETED: Repeat completion is idempotent [Long]

  REJECTED --> [*]
  COMPLETED --> [*]
```

Long implements creation, assessment, the assessment-state guard, and guarded/idempotent
completion. The current API has no order-update endpoint, so the UI creates a corrected new order
after clarification; the reassessment transition is supported by the service/RPC contract for a
future trusted integration that updates the stored snapshot. Payment confirmation, dispatch, and
delivery milestone transitions belong to the other areas and are shown only as integration
dependencies—not as currently implemented A1 endpoints.
