# Reflection - Nguyen Hoang Long

My responsibility in the ABC-Trans SmartFM group project was Area A1, Order and Assessment, together
with several shared foundations that the other areas depend on. My assigned work included the
FastAPI core, the Supabase schema and seed data, the customer, branch, order and assessment APIs,
the guarded completion integration, the Flask pages for the order workflow, tests, diagrams and
integration documentation. I needed to build my area without taking ownership of Khang's Payment,
Duy's Dispatch, or Huy's Tracking and Proof of Delivery business modules.

The repository initially contained a useful planned folder structure and team notes, but almost no
executable application code. This made inspection important. I could not assume that an application
entry point, database layer, or testing convention already existed. I first identified what could be
preserved and then established a small common foundation: a FastAPI application, Pydantic Settings,
shared string enums, a standard response envelope, central exception handlers, aggregate routers,
and a lazy Supabase dependency. The lazy design was especially useful because `/health` and the
test suite can run without database credentials.

For database access, I used direct `supabase-py` rather than SQLAlchemy. SQL files are the schema
source of truth. The schema uses integer identity IDs, foreign keys, timestamps, JSONB snapshots,
indexes, and `CHECK` constraints that match the Python enum values. It contains the tables needed by
all group areas, while the implemented application logic remains limited to A1. The deterministic
seed gives known customers, branches, vehicles, and drivers. This supports predictable assessment
examples and avoids inventing IDs in the frontend.

The A1 backend follows a layered structure. Pydantic schemas validate API input, lightweight domain
models validate database rows, route functions handle HTTP concerns, and the order service contains
the business rules. Customer names and shipment locations are trimmed. IDs must be positive, credit
limits cannot be negative, and weight and volume must be greater than zero. Service type is
normalised to `STANDARD` or `EXPRESS`. A missing service type is allowed at creation because it is
the assignment's deterministic clarification case.

Assessment taught me the importance of rule priority and state transitions. The service checks for
missing service type first. It then sums only `AVAILABLE` vehicle volume at the order's origin
branch. Equal capacity is sufficient, while a larger requested volume is rejected. Only pending or
clarification orders can be assessed. The assessment record and order status are persisted by one
PostgreSQL RPC, preventing a partial update where one succeeds and the other fails. An approved
assessment needs a nullable reason, which required a small documented compatibility correction to
the earlier schema.

Completion is another integration boundary. The endpoint does not perform Payment or Tracking work.
Instead, its RPC checks that the shipment milestone is `DELIVERED` and the payment status is `PAID`
before setting `COMPLETED`. If either prerequisite is absent, the API returns a stable 409 business
error. Repeating the operation for an already completed order is idempotent. This gives the other
areas a safe command without exposing raw database result details.

The Flask frontend deliberately communicates with FastAPI on the server side. The browser submits
HTML forms to Flask, and a focused API client applies a finite timeout and parses the shared envelope.
Order creation uses Post/Redirect/Get, while assessment requires an explicit CSRF-protected POST.
This avoids duplicate creation or assessment on refresh. The result page distinguishes approved,
rejected and clarification outcomes without copying capacity logic into Flask. Since there is no
customer-list endpoint, the demo uses only verified seed customers plus minimal session entries for
newly created customers. Since there is no order-update endpoint, clarification honestly directs the
user to create a corrected order rather than presenting a fake edit action.

Testing was a major part of my contribution. FastAPI dependency injection lets tests replace the
Supabase client with a focused in-memory fake that implements only the table and RPC operations A1
uses. Flask tests inject an API client stub, so they require no network. The suite covers schema
validation, response envelopes, creation, filters, every assessment outcome, state guards,
completion prerequisites, transport errors, CSRF, CORS, safe error rendering, session limits, and
malformed database responses. This made it possible to verify behavior repeatedly without a live
Supabase project.

The main integration challenge was defining enough shared structure for Khang, Duy, and Huy without
implementing their modules. The stable order read endpoint exposes customer, branch, status, the
search snapshot, and timestamps. Duy can use the branch and volume fields for dispatch. Khang and
Huy can persist their payment and delivery states, then call the guarded completion endpoint. The
handoff documents that these shared fields, enum strings, uniqueness assumptions, and RPC names
must not change silently.

I learned that a good group-project foundation is not only code. It includes stable contracts,
deterministic test data, honest limitations, and evidence that separates tested behavior from live
integration. I also learned to keep business logic out of routes and browser JavaScript, and to use
database transactions for multi-record state changes. With more time, I would add a paginated
customer search API, an authorised order-update workflow for clarification, migration tooling, and
real non-production Supabase integration tests. I would also conduct formal accessibility and user
testing and capture the remaining submission screenshots. At present, those activities are not
claimed: the SQL and full workflow have been structurally and locally tested, but not executed
against a live Supabase project in this work.
