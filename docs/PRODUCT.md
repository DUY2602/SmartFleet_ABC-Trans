# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- Customers create transport orders, select payment methods, and follow their own shipments.
- Administrators assess orders, settle operational payments, and assign vehicles and drivers.
- Drivers manage only their assigned deliveries, tracking milestones, and proof of delivery.
- The immediate evaluation audience is a university assessor observing a short live demonstration
  of the complete workflow.

## Product Purpose

SmartFleet demonstrates a continuous logistics workflow from order creation through assessment,
payment, dispatch, tracking, proof of delivery, and guarded order completion. Success means the
three roles can use the implemented business functions through a clear, credible web interface
against the team's live Supabase project.

## Positioning

The product's defining mechanism is one connected, role-aware transaction lifecycle: each action
reveals the next valid action while preserving the original order, payment, assignment, shipment,
tracking, and POD identifiers for auditability.

## Operating Context

The product is used during a live Assignment 3 demonstration and by a small logistics team. The
demonstration switches between customer, administrator, and driver accounts and must show both
successful paths and friendly validation/authorization failures without exposing technical errors.

## Capabilities and Constraints

- Selected scope is A1 Order & Assessment, A2 Payment, A3 Dispatch, and A4 Tracking & POD.
- Gateway outcomes are simulated; COD and Postpaid are deferred-settlement strategies.
- Administrators may edit or delete an order only while it is awaiting assessment. Assessment
  and every downstream A2-A4 record lock the order as an immutable audit record; clarification
  requires a corrected new request.
- Supabase/PostgreSQL is the live persistence target; Flask renders the UI and FastAPI owns
  validation/application services.
- The browser must not receive Supabase service credentials or call Supabase directly.
- Reporting is not a selected fifth business area.
- Existing database schema, identifiers, and Assignment 1&ndash;2 business rules must be preserved.
- Role-based Action Centres surface the next valid A1–A4 action for admin, customer, and driver.
- A unified lifecycle read model connects order, assessment, payment, dispatch, tracking, POD, and
  completion without repeated browser-to-API calls.
- Dispatch intelligence explains branch, availability, and volume-capacity eligibility while the
  mutation remains authoritative.
- Tracking uses refresh-based schematic GPS visualisation; no WebSocket or external map is claimed.
- Clarification corrections retain the original locked order and store an optional
  `corrected_from_order_id` inside the existing search snapshot JSON.

## Brand Commitments

The product name is SmartFleet Logistics / ABC-Trans. Voice is operational, confident, concise,
and honest about prototype limitations. It must not fabricate customers, performance metrics,
support contacts, or real financial processing.

## Evidence on Hand

- Working A1&ndash;A4 source, schemas, seed data, and automated tests in this repository.
- Live Supabase configuration is available locally in `.env`; its values are secret and must never
  be rendered, logged, committed, or packaged.
- No approved testimonial, customer logo, operational photograph, production SLA, or real-payment
  evidence is available.

## Product Principles

1. Make the next valid action unmistakable.
2. Expose the complete connected workflow without exposing implementation details.
3. Keep role boundaries and record identifiers visible enough to prove correctness.
4. Treat empty, invalid, loading, success, and unavailable states as first-class product moments.
5. Prefer credible operational clarity over fabricated marketing claims.

## Accessibility & Inclusion

The interface must remain keyboard-usable, retain visible focus states, use text in addition to
color for statuses, provide explicit labels and errors, and work at mobile and desktop widths.
