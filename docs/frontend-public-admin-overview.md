# Frontend role overview

## Public

Visitors can inspect the academic-prototype landing page, register a customer, or sign in. The page
does not claim real customers, delivery volumes, service levels, support addresses, or banking
processing.

## Customer

Customers can view their account and owned orders, create an order, select and process a supported
payment method, inspect receipt/payment state, and view tracking/POD for their own shipments.

## Administrator

Administrators can view all orders, assess orders, confirm COD settlement, select available
vehicles and drivers, inspect dispatch confirmation, and view operational tracking/POD state.

## Driver

Drivers see only assignments resolved from their `driver_id`. An assigned driver can create a
tracking stream, add coordinates, update milestones, record POD after delivery, and confirm an
eligible COD payment.

Authentication uses the FastAPI auth endpoint and a signed Flask session. State changes use CSRF
tokens. Direct API authentication/RLS, managed identity, rate limiting, and password recovery are
explicit production-hardening items outside the assignment prototype.
