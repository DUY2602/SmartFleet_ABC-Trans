# Area A1 UI Design Notes

## Goals and Target Users

The interface supports customer-service staff demonstrating order intake and assessment. Its goals
are to make the next action obvious, retain user input after recoverable errors, present operational
statuses in plain language, and keep unfinished modules visibly unavailable. This is a technical
design review; no formal user study or usability interview has been performed.

## Architecture

The UI is a separate server-rendered Flask application:

```text
Browser → Flask routes → ApiClient → FastAPI → Supabase
```

`order_form.js` provides optional clarification help and duplicate-submit prevention only. The
application remains usable without JavaScript, and browser code never receives a backend URL or
calls FastAPI directly.

## Navigation and UI Flow

The header exposes only **New order**, **Recent orders**, and **New customer**. Payment, Dispatch,
Tracking/POD, and Reporting are not linked as working features.

```mermaid
flowchart LR
  Home[Root] --> New[New order]
  New --> Customer[Create customer]
  Customer --> New
  New --> Created[Order-created confirmation]
  Created -->|POST Assess| Result[Assessment result]
  Result -->|Rejected or clarification| New
  Result -->|Approved| Payment[Payment UI: coming later]
  Home --> Recent[Recent orders]
  Recent -->|POST Assess pending order| Result
  Recent -->|View existing result| Result
```

## Route and Screen Map

| Method | Flask path | Screen or action |
|--------|------------|------------------|
| `GET` | `/` | Redirect to new order |
| `GET`, `POST` | `/orders/new` | Order form and server-side submission |
| `GET` | `/orders/{id}/created` | PRG confirmation with assessment button |
| `POST` | `/orders/{id}/assess` | Trigger FastAPI assessment once |
| `GET` | `/orders/{id}/assessment` | Outcome and order details |
| `GET` | `/orders` | Filtered recent orders |
| `GET`, `POST` | `/orders/customers/new` | Customer creation |

## Order Form

The form groups customer/branch, route, and load/service fields. Numeric controls use decimal steps
and positive HTML minima for convenience; FastAPI remains authoritative. Selecting “Needs
clarification” sends a null service type and explains that clarification may result.

Branches are always loaded from FastAPI. If loading fails, the page retains navigation and customer
choices but disables submission with a visible diagnostic code.

## Customer Limitation

FastAPI does not provide a customer-list endpoint. Development choices therefore match the four
explicit IDs in `backend/supabase/seed.sql`. Customer creation adds only `customer_id`, `name`, and
`account_class` to the signed session, capped at ten entries. Production should add paginated
customer search rather than relying on configuration or cookies.

## Customer-Creation Workflow

The customer form validates name, account class, and credit limit through FastAPI. Success redirects
back to the order form with the new ID selected. The signed Flask session keeps only ID, name, and
account class for at most ten newly created demo customers; it does not store credit limits or
credentials.

## Assessment and Clarification

Order creation redirects to a GET confirmation page so browser refresh cannot recreate an order.
Assessment requires an explicit POST form. Flask displays the backend outcome and never reproduces
capacity logic.

Clarification cannot edit the existing order because no order-update endpoint exists. The result
page explains this and links to a new preselected-customer order. Approved results show payment as
“Coming later” with no fake action.

The three outcomes use distinct headings: **Order approved**, **Order rejected**, and **More
information required**. The database reason is shown when present. An absent assessment is a
recoverable state with a CSRF-protected POST action rather than an application error.

## Recent Orders and Status Badges

Recent orders can be filtered by positive customer ID and a known order status. Each row shows the
route snapshot, service, status, time, and an appropriate POST assess or read-only result action.
Empty results have a dedicated message. Badges map technical states to readable text:

| Status | Display label |
|--------|---------------|
| `PENDING_APPROVAL` | Pending assessment |
| `PENDING_CLARIFICATION` | Clarification required |
| `APPROVED_PENDING_PAYMENT` | Approved - awaiting payment |
| `CONFIRMED_FOR_DISPATCH` | Confirmed for dispatch |
| `DISPATCHED` | Dispatched |
| `REJECTED` | Rejected |
| `COMPLETED` | Completed |

## Error States

- Field details from `VALIDATION_ERROR` appear beside matching controls.
- Business errors retain safe backend messages and diagnostic codes.
- Database/internal errors use a generic user message.
- Connection, timeout, and malformed-response states use dedicated frontend codes.
- Templates never render raw exceptions, response bodies, service URLs, or credentials.
- Empty branch data disables order submission and explains why the action is unavailable.

## Visual and Responsive Design

The visual direction uses a dark operational header, blue actions, neutral content cards, and
green/amber/red status surfaces. Statuses always include readable text and a dot, so color is not
the only signal. Forms and details collapse to one column on smaller screens; tables remain
horizontally scrollable.

## Accessibility

- Semantic header, navigation, main, footer, forms, fieldsets, legends, tables, and definition lists.
- Explicit labels for every visible input.
- Visible keyboard focus styles and accessible contrast.
- Flash and error messages use live-region or alert semantics.
- Timestamps retain ISO values in `<time datetime>` attributes.
- Reduced-motion preferences are respected.

State-changing forms use a per-session CSRF token verified with a constant-time comparison. The
session cookie is HTTP-only and SameSite Lax; it is also Secure outside development/testing unless
an operator explicitly overrides that setting. HTML constraints improve convenience, while
FastAPI/Pydantic remain authoritative.

## Future Payment Handoff

The approved result intentionally disables “Continue to payment.” A future Payment UI can replace
that control only after its routes and authorization rules exist. The completion integration API is
not exposed as a customer-facing button.

## Screenshot and Evidence Checklist

No screenshots were captured during Prompt 4. Future evidence should include:

- Desktop and mobile new-order form.
- Branch-unavailable and field-validation states.
- Order-created confirmation.
- Approved, rejected, clarification, and missing-assessment views.
- Recent orders with filters and empty state.
- New-customer success flash and retained selection.

The detailed capture plan and accurate pending status are maintained in
[`evidence/ui-evidence.md`](evidence/ui-evidence.md).
