# Final File Ownership

Ownership is based on the assignment responsibilities and the repository history inspected on
2026-07-22. The two existing commits are scaffold commits by Duy; the current uncommitted Prompt
2–5 implementation is not yet split into commits.

| File or directory | Primary owner | Shared or individual | Reason | Integration impact | Safe to modify |
|---|---|---|---|---|---|
| `backend/app/core/` | Long | Shared | Shared settings, enums, envelopes, exceptions, and lazy Supabase dependency | All backend areas import these contracts | Only with team agreement for enum/error changes |
| `backend/app/main.py` | Long/shared | Shared | FastAPI application, CORS, health, aggregate router registration | All backend routers start through this file | Only for router/infrastructure changes |
| `backend/app/api/order_routes.py` | Long | Individual A1 | Eight customer/branch/order/assessment operations | Khang, Duy, Huy consume stable order endpoints | Long-owned; coordinate contract changes |
| `backend/app/services/order_service.py` | Long | Individual A1 | A1 validation-adjacent data access, assessment, and completion rules | Uses shared SQL RPCs and teammate payment/shipment state | Long-owned; coordinate RPC/status changes |
| `backend/app/models/order.py` | Long | A1/shared contract | Typed Customer, Branch, Order, and Assessment records | Stable response and service field mapping | Coordinate field changes |
| `backend/app/schemas/order_schema.py` | Long | A1/shared contract | Pydantic request/response API contract | OpenAPI and Flask payloads depend on it | Coordinate contract changes |
| `backend/supabase/schema.sql` | Long/shared | Shared schema | All 15 tables, constraints, triggers, and RPCs | Payment, Dispatch, Tracking/POD depend on table names and FKs | Requires team agreement and DB review |
| `backend/supabase/seed.sql` | Long/shared | Shared demo data | Deterministic branches, customers, vehicles, and drivers | Demo and fake fixtures depend on IDs/statuses | Coordinate seed ID changes |
| `backend/app/api/payment_routes.py` | Team seam | Shared seam | Empty router reserved for Khang | Must remain collision-free with aggregate router | Khang owns business implementation |
| `backend/app/api/dispatch_routes.py` | Team seam | Shared seam | Empty router reserved for Duy | Must use shared order/fleet fields | Duy owns business implementation |
| `backend/app/api/tracking_routes.py` | Team seam | Shared seam | Empty router reserved for Huy | Must use shipment milestone and completion contract | Huy owns business implementation |
| `frontend/` | Long | Individual A1 UI | Flask application, API client, routes, templates, CSS, JS, tests | Browser-to-Flask workflow; no direct FastAPI calls | Long-owned; coordinate future shared navigation |
| `backend/tests/` and `frontend/tests/` | Long for A1 | Shared regression suite | Foundation, A1, and fake/stub coverage | Protects contracts consumed by teammates | Add tests; do not weaken/remove |
| `README.md`, module READMEs | Long/shared | Shared documentation | Setup, implemented scope, and ownership boundaries | Prevents false integration assumptions | Coordinate broad project claims |
| `docs/design/`, `docs/evidence/`, reports | Long | Individual deliverables | Long’s diagrams, reflection, evidence, and handoff | Submission and integration evidence | Long-owned; update with verified facts |

No Khang, Duy, or Huy business service/model/schema/frontend modules were present during this
review. Existing empty router seams are preserved and are not attributed to a teammate’s completed
implementation.
