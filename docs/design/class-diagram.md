# SmartFM Domain Class Diagram

This diagram mirrors the tables and one-per-order assumptions in
[`backend/supabase/schema.sql`](../../backend/supabase/schema.sql). Types are abbreviated to keep
the integration relationships readable.

```mermaid
classDiagram
direction LR

class Customer {
  +BIGINT customer_id
  +TEXT name
  +AccountClass account_class
  +NUMERIC credit_limit
}
class Branch {
  +BIGINT branch_id
  +TEXT branch_name
  +TEXT location_area
}
class Order {
  +BIGINT order_id
  +BIGINT customer_id
  +BIGINT origin_branch_id
  +OrderStatus status
  +JSONB search_criteria_snapshot
  +TEXT pickup_location_extracted
}
class OrderAssessment {
  +BIGINT assessment_id
  +BIGINT order_id
  +AssessmentOutcome outcome
  +TEXT reason
}
class Vehicle {
  +BIGINT vehicle_id
  +TEXT plate_number
  +NUMERIC capacity_volume
  +VehicleStatus status
  +BIGINT branch_id
}
class Driver {
  +BIGINT driver_id
  +TEXT full_name
  +TEXT license_class
  +DriverStatus status
  +BIGINT branch_id
}
class PaymentMethod {
  +BIGINT method_id
  +BIGINT order_id
  +MethodType method_type
  +JSONB gateway_detail
  +JSONB postpaid_detail
}
class Payment {
  +BIGINT payment_id
  +BIGINT order_id
  +BIGINT method_id
  +NUMERIC amount
  +PaymentStatus status
}
class Receipt {
  +BIGINT receipt_id
  +BIGINT payment_id
  +TEXT receipt_reference
}
class DispatchAssignment {
  +BIGINT assignment_id
  +BIGINT order_id
  +BIGINT vehicle_id
  +BIGINT driver_id
}
class Shipment {
  +BIGINT shipment_id
  +BIGINT order_id
  +BIGINT assignment_id
  +ShipmentMilestone current_milestone
}
class Tracking {
  +BIGINT tracking_id
  +BIGINT shipment_id
  +TrackingStreamStatus stream_status
}
class TrackingPoint {
  +BIGINT point_id
  +BIGINT tracking_id
  +NUMERIC latitude
  +NUMERIC longitude
  +TIMESTAMPTZ timestamp
}
class ProofOfDelivery {
  +BIGINT pod_id
  +BIGINT shipment_id
  +TEXT recipient_signature
  +TEXT photo_evidence_url
}
class ReportGenerationLog {
  +BIGINT report_log_id
  +ReportType report_type
  +BIGINT branch_id
  +BIGINT manager_id
}

Customer "1" --> "0..*" Order : places
Branch "1" --> "0..*" Order : originates
Order "1" --> "0..1" OrderAssessment : assessed by
Branch "1" --> "0..*" Vehicle : holds
Branch "1" --> "0..*" Driver : employs
Order "1" --> "0..1" PaymentMethod : selects
Order "1" --> "0..1" Payment : settles
Payment "1" --> "0..1" Receipt : issues
Order "1" --> "0..1" DispatchAssignment : receives
DispatchAssignment "0..*" --> "1" Vehicle : uses
DispatchAssignment "0..*" --> "1" Driver : assigns
Order "1" --> "0..1" Shipment : produces
DispatchAssignment "1" --> "0..1" Shipment : starts
Shipment "1" --> "0..1" Tracking : streams
Tracking "1" --> "0..*" TrackingPoint : records
Shipment "1" --> "0..1" ProofOfDelivery : proves
Branch "0..1" --> "0..*" ReportGenerationLog : scopes
```

Long owns the `Customer`, `Branch`, `Order`, and `OrderAssessment` API behavior. The remaining
entities are shared schema contracts for Khang, Duy, and Huy. `Order` is the central aggregate:
payment, dispatch, shipment, tracking, and completion all refer back to its integer ID and status.
For this university assignment, the schema intentionally enforces at most one assessment, payment
method, payment, dispatch assignment, and shipment per order. This simplifies integration but is
not a claim that the model supports production history or reassignment.
