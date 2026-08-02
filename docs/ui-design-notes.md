# A1-A4 UI design notes

Verified: 31 July 2026

## Architecture and users

```text
Browser -> Flask/Jinja -> ApiClient -> FastAPI -> Supabase/PostgreSQL
```

The interface supports customer, administrator, and driver sessions. Customer data is constrained
by ownership, dispatch actions are administrator-only, and driver mutations require the assigned
driver. The browser never calls FastAPI or Supabase directly.

## Connected workflow

```mermaid
flowchart LR
  Order["Customer creates order"] --> Assess["Admin assesses"]
  Assess --> Payment["Customer selects payment"]
  Payment --> Dispatch["Admin assigns vehicle and driver"]
  Dispatch --> Tracking["Assigned driver updates tracking"]
  Tracking --> POD["Driver records POD"]
  POD --> Complete["Eligible order completes"]
```

Each area supplies an initial/empty view, local and backend validation, retained correction values,
successful output, safe service-error messaging, and role-appropriate next actions. Status badges
use readable text in addition to color.

## Correction and deletion rule

Created orders are immutable transaction records. Assessment corrections are represented by a new
assessment outcome, while `PENDING_CLARIFICATION` directs the customer to create a corrected new
request. Orders are not deleted after processing because payment, dispatch, tracking, and POD
records depend on their audit history.

## Responsive and accessibility checks

- Mobile-first grids collapse to one column and tables use horizontal scrolling.
- The redesigned landing and login screens were browser-rendered at a 500 px narrow viewport with
  no visible horizontal clipping.
- Navigation and actions are role-aware; mobile public-header actions remain on one line.
- Inputs have labels, semantic types, autocomplete where applicable, and visible validation.
- Errors and flashes use alert/live-region semantics.
- All templates compile in an automated test, and all static `url_for` endpoints exist.

## Evidence

No live Supabase or final report screenshot is claimed. The detailed capture list and live
verification procedure are in `ASSIGNMENT3_FRONTEND_AUDIT_HANDOFF.md`.
