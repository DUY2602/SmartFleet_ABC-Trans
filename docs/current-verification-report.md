# Current Verification Report

Date: 31 July 2026

## Commands and results

| Check | Result |
|---|---|
| Python compileall | Passed |
| Pytest | 323 passed, 1 dependency warning |
| Complete measured suite coverage | 93% |
| Application-only coverage | 91% |
| Frontend-only coverage | 92% |
| Ruff lint | All checks passed |
| Ruff format check | 285 files already formatted |
| Tailwind CSS build | Passed |

## Tested business path

The fake-Supabase end-to-end test covers customer creation, order creation, assessment, payment
method selection, simulated payment, receipt, atomic dispatch, tracking creation, GPS points,
milestone transitions, POD, and order completion.

Additional Flask-to-FastAPI integration tests cover the complete COD workflow, Gateway success,
three Gateway failures and terminal rejection, dispatch resource selection, payment-after-POD
completion, and cross-customer access denial.

## Boundary and failure coverage

- Invalid and missing API inputs
- Assessment clarification and insufficient single-vehicle capacity
- Payment method mismatch, duplicate payment, retry, and maximum failures
- Unavailable/wrong-branch/insufficient-capacity fleet resources
- Duplicate dispatch and transactional RPC failure
- Invalid coordinates and milestone transitions
- POD before delivery and duplicate POD
- Customer ownership checks, admin-only assessment/dispatch, driver tracking access
- CSRF, safe error rendering, API timeouts, and malformed response envelopes
- Jinja compilation, registered endpoint references, and role-specific navigation
- Narrow-viewport landing/login layout at 500 px with no visible horizontal clipping
- Authenticated admin command center at desktop and 500 px, including friendly recovery when live
  orders are unavailable and no technical error leakage

## Live Supabase evidence

The controlled development-project flow passed on 31 July 2026:
`ORD-12 -> PAY-8 -> assignment 5 -> SHP-4 -> tracking 3 -> POD 2 -> COMPLETED`.
Invalid GPS returned 422; foreign-customer and unassigned-driver checks returned 403.

Automated tests still use dependency-injected fake/stub clients to remain deterministic. The team
must capture the verified live scenario as screenshots or a narrated video before submission.
