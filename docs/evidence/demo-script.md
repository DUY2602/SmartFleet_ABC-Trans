# Area A1 Demonstration Script (5-8 minutes)

## Current availability

Prompt 6 found no `.env`, no confirmed non-production Supabase target, no teammate business modules,
and no local browser/screenshot automation executable. Therefore the live flow and screenshots are
pending. The route map, FastAPI health/OpenAPI, and Flask pages were verified locally with injected
fake/stub clients. The current automated result is 131 passed tests. Use the live flow below only
after the manual verification gate in `docs/live-verification-status.md` passes.

## Preparation for a live demo

Use an approved non-production Supabase project with `schema.sql` and `seed.sql` applied. Start
FastAPI and Flask, open Swagger and the UI, and keep the test command ready. Do not show `.env`.
Seed branch 1 has 30 m3 available capacity, so `8.5` is an approval example and `31` is a rejection
example when seed state is unchanged.

## 1. Scope and architecture (about 45 seconds)

**Narration:** “I am Nguyen Hoang Long. I implemented the shared core and database foundation, then
Area A1 customer, branch, order, assessment, completion guard, Flask pages, tests and documentation.
Payment, Dispatch, and Tracking remain integration areas owned by other members.”

Show `docs/design/architecture-diagram.md`. Point out Browser → Flask → FastAPI → service → Supabase,
the lazy dependency, and the fake used by default tests.

## 2. API contract (about 45 seconds)

Open Swagger `/docs`. Show the eight A1 operations. Expand order creation and assessment briefly.
Explain the shared envelope and stable error codes. Evidence target: UI-12.

## 3. Create a customer (about 45 seconds)

Open **New customer** and enter:

- Name: `Long Demo Customer`
- Account class: `INDIVIDUAL`
- Credit limit: `5000000`

Submit. Expected: success flash and redirect to the order form with the new customer selected.
Explain that only minimal ID/name/class is retained in the signed session.

## 4. Approved order (about 60 seconds)

Enter pickup `District 1`, drop-off `Thu Duc`, weight `120`, volume `8.5`, service `STANDARD`, and
branch `Ho Chi Minh Central`. Submit, point out the confirmation page, then click **Assess order**.
Expected: **Order approved**, **Ready for payment**, and no active payment control. Evidence targets:
UI-03 and UI-04.

## 5. Rejected order (about 45 seconds)

Create another order at branch 1 with volume `31` and service `STANDARD`. Assess it. Expected:
**Order rejected** with `Insufficient vehicle capacity`. Explain that only available vehicles at the
origin branch count, and equal capacity would pass. Evidence target: UI-05.

## 6. Clarification order (about 45 seconds)

Create an order using **Needs clarification** for service type. Assess it. Expected: **More
information required** and `Service type requires clarification`. Explain that A1 has no edit
endpoint, so the honest action is to create a corrected new order. Evidence target: UI-06.

## 7. Recent orders and completion handoff (about 45 seconds)

Open **Recent orders**, filter by customer or status, and show readable badges. Explain that no
customer-facing completion action exists. Khang or Huy can call the internal completion endpoint;
it succeeds only after Payment is `PAID` and Shipment is `DELIVERED`, and otherwise returns 409.

## 8. Quality evidence (about 45 seconds)

Show the final Pytest and Ruff output. Mention that default tests use fake/stub dependencies and do
not prove live PostgreSQL. Evidence targets: UI-13 and UI-14.

## Backup plan

If Supabase or browser automation is unavailable, do not pretend the workflow was live. Show the
stub-backed Flask route verification, fake-Supabase API tests, Swagger/OpenAPI, and evidence tables.
Run focused tests such as `python -m pytest -q backend/tests/test_order_api.py frontend/tests/test_order_routes.py`.
State clearly that database screenshots and live RPC execution remain pending. This is the current
Prompt 6 situation.
