# ABC-Trans SmartFM — Area A1 Submission Package

Student: Nguyen Hoang Long  
Scope: Shared backend core, Supabase foundation, Area A1 Order and Assessment, Flask order frontend,
tests, design documentation, and integration handoff.

## Implemented

- FastAPI shared core with standard envelopes and lazy Supabase dependency.
- Supabase schema/seed source files and transactional assessment/completion functions.
- Customer, branch, order, assessment, and guarded completion API operations.
- Flask server-rendered customer/order/assessment/recent-order workflow.
- 131 isolated tests, Ruff checks, startup/OpenAPI verification, diagrams, reflection, and evidence
  plans.

## Run locally

```text
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload
python -m frontend
python -m pytest -q
python -m ruff check backend frontend
```

Copy `.env.example` to `.env` only when configuring a safe server-side environment. The health
endpoint and default tests do not require Supabase credentials.

## Documentation locations

The complete source documentation remains in `docs/`: API contract, design diagrams, UI notes,
reflection, evidence plans, demo data/script, database readiness, integration handoff, and
submission readiness. This folder is a delivery index, not a replacement for the repository source.

## Limitations

No live Supabase project, screenshot set, or teammate business module was available during Prompt 6.
Payment, Dispatch, Tracking/POD, Reporting, authentication, and production RLS remain outside A1.
