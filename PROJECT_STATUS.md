# ABC-Trans SmartFM — Project Status & Roadmap

> Full-stack logistics platform: FastAPI + Flask + Supabase + Tailwind CSS v4.

---

## 1. Architecture Overview

```
┌──────────────┐     ┌──────────────┐     ┌────────────┐
│   Browser    │────▶│  Flask App   │────▶│  FastAPI   │────▶│ Supabase │
│  (Tailwind)  │     │  :5000       │     │  :8000     │     │ (Postgres)│
└──────────────┘     └──────────────┘     └────────────┘     └──────────┘
                          │                      │
                     Jinja2 templates        REST API
                     Server-rendered         JSON envelope
                     Session auth            Supabase client
```

### Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | Flask 3.x + Jinja2 | Server-rendered UI, session management |
| Backend API | FastAPI | REST endpoints, validation, business logic |
| Database | Supabase (PostgreSQL) | Data persistence with RLS-ready schema |
| CSS | Tailwind CSS v4 (CLI build) | Utility-first styling |
| Auth | Flask session + in-memory passwords | Demo auth (no production password storage) |

---

## 2. Database (Supabase — PostgreSQL)

### Tables

| Table | Key Columns | Notes |
|-------|-------------|-------|
| `customers` | customer_id, name, account_class (INDIVIDUAL/B2B), credit_limit, created_at, updated_at | No `email` column — emails stored only in frontend config/session |
| `branches` | branch_id, branch_name, location_area | Seeded with initial branches |
| `orders` | order_id, customer_id, origin_branch_id, status, search_criteria_snapshot (JSONB), pickup_location_extracted, created_at, updated_at | Core order table |
| `order_assessments` | assessment_id, order_id (unique), outcome, reason, created_at | One assessment per order |
| `vehicles` | vehicle_id, plate_number, capacity_volume, status, branch_id | Linked to branches |
| `drivers` | driver_id, full_name, license_class, status, branch_id | Linked to branches |
| `payment_methods` | method_id, order_id, method_type, gateway_detail (JSONB), postpaid_detail (JSONB) | Supports GATEWAY/COD/POSTPAID |
| `payments` | payment_id, order_id, method_id, amount, status, attempt_count | Tracks payment lifecycle |
| `receipts` | receipt_id, payment_id, receipt_reference, issued_timestamp | Proof of payment |
| `dispatch_assignments` | assignment_id, order_id, vehicle_id, driver_id, assignment_timestamp | Links order → vehicle + driver |
| `shipments` | shipment_id, order_id, assignment_id, current_milestone, estimated_eta | Tracks physical delivery |
| `trackings` | tracking_id, shipment_id, stream_status (LIVE/UNAVAILABLE) | GPS-like tracking |
| `tracking_points` | point_id, tracking_id, latitude, longitude, timestamp | Historical GPS points |
| `proof_of_deliveries` | pod_id, shipment_id, recipient_signature, photo_evidence_url, timestamp | POD records |
| `report_generation_logs` | report_log_id, report_type, branch_id, manager_id, generated_at | Audit log for reports |

### Key Constraints
- Orders reference customers + branches (RESTRICT delete)
- `set_updated_at()` trigger on all `updated_at` columns
- RPC functions: `record_order_assessment_and_update_status`, `complete_order_if_ready`
- RLS is **not enabled** (server-side key only — no direct browser DB access)

---

## 3. Backend (FastAPI — :8000)

### Enums

```
AccountClass:       INDIVIDUAL, B2B
OrderStatus:        PENDING_APPROVAL, APPROVED_PENDING_PAYMENT, CONFIRMED_FOR_DISPATCH,
                    DISPATCHED, COMPLETED, REJECTED, PENDING_CLARIFICATION
AssessmentOutcome:  APPROVED, REJECTED, CLARIFICATION
VehicleStatus:      AVAILABLE, IN_USE, MAINTENANCE
DriverStatus:       AVAILABLE, ASSIGNED, OFF_DUTY
ShipmentMilestone:  PICKED_UP, IN_TRANSIT, DELIVERED, DELIVERY_FAILED
TrackingStreamStatus: LIVE, UNAVAILABLE
MethodType:         GATEWAY, COD, POSTPAID
PaymentStatus:      PENDING, PAID, FAILED
ReportType:         SHIPMENT_VOLUME, VEHICLE_UTILIZATION, DRIVER_COMPLIANCE, REVENUE_SUMMARY
```

### API Endpoints

#### Customers
| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/customers/{id}` | Get customer by ID |
| `POST` | `/customers` | Create customer |

#### Branches
| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/branches` | List all branches |

#### Orders
| Method | Path | Summary |
|--------|------|---------|
| `POST` | `/orders` | Create order |
| `GET` | `/orders` | List orders (filterable by customer_id, status) |
| `GET` | `/orders/{id}` | Get order by ID |
| `POST` | `/orders/{id}/assess` | Assess order (runs capacity check) |
| `GET` | `/orders/{id}/assessment` | Get assessment record |
| `PATCH` | `/orders/{id}/complete` | Complete order (if delivered + paid) |

#### Dispatches
| Method | Path | Summary |
|--------|------|---------|
| `POST` | `/dispatches` | Create dispatch assignment |
| `GET` | `/dispatches/vehicles/available?branch_id=` | List available vehicles |
| `GET` | `/dispatches/drivers/available?branch_id=` | List available drivers |

#### Payments
| Method | Path | Summary |
|--------|------|---------|
| `POST` | `/payments/methods` | Create payment method |
| `GET` | `/payments/methods/order/{order_id}` | Get payment method by order |
| `POST` | `/payments` | Create payment |
| `GET` | `/payments/{payment_id}` | Get payment by ID |
| `POST` | `/payments/{payment_id}/receipt` | Create receipt |
| `GET` | `/payments/{payment_id}/receipt` | Get receipt by payment ID |

#### Tracking
| Method | Path | Summary |
|--------|------|---------|
| *(no endpoints yet — router is empty)* | | |

### Response Envelope
All endpoints return:
```json
{
  "status": "success" | "error",
  "data": { ... } | null,
  "message": "...",
  "error_code": null | "ERROR_TYPE"
}
```

---

## 4. Frontend (Flask — :5000)

### Blueprints & Routes

| Blueprint | Prefix | Route | Methods | Auth Required |
|-----------|--------|-------|---------|---------------|
| `main_bp` | — | `/` | GET | No |
| | | `/services` | GET | No |
| | | `/about` | GET | No |
| | | `/contact` | GET | No |
| `auth_bp` | — | `/login` | GET, POST | No |
| | | `/register` | GET, POST | No |
| | | `/set-password` | GET, POST | No |
| | | `/logout` | POST | Yes |
| `dashboard_bp` | `/dashboard` | `/` | GET | Yes |
| `order_bp` | `/orders` | `/new` | GET, POST | Yes |
| | | `/<id>/created` | GET | Yes |
| | | `/<id>/assess` | POST | Yes |
| | | `/<id>/assessment` | GET | Yes |
| | | `/` (recent) | GET | Yes |
| `customer_bp` | `/account` | `/` | GET | Yes |
| `payment_bp` | `/payments` | `/<id>/setup` | GET, POST | Yes |
| | | `/<id>/process` | GET, POST | Yes |
| | | `/<id>/receipt` | GET, POST | Yes |
| `dispatch_bp` | `/dispatch` | `/<id>/assign` | GET, POST | Yes |
| | | `/<id>/confirmation` | GET | Yes |
| `tracking_bp` | `/tracking` | `/<id>` | GET | Yes |
| | | `/<id>/pod` | GET, POST | Yes |

### Templates (26 files)

| Path | Purpose |
|------|---------|
| `base.html` | Layout: nav (public/auth), footer, flash messages |
| `landing.html` | Public hero, stats, how-it-works, CTA |
| `dashboard.html` | Welcome + recent orders stats + quick links |
| `error.html` | Generic error page |
| `about.html`, `services.html`, `contact.html` | Public info pages |
| `auth/login.html` | Unified login (email+password, auto-detect role) |
| `auth/register.html` | Name + email only (confirmation email sent) |
| `auth/set_password.html` | Password set form (linked from email) |
| `order/search.html` | **Admin** order creation form |
| `order/customer_order.html` | **Customer** order creation (AhaMove-style) |
| `order/orders.html` | Order list with filters (customer, status) |
| `order/order_created.html` | Post-creation confirmation + assess CTA |
| `order/assessment_result.html` | Order details + assessment outcome |
| `customer/account.html` | Customer profile page |
| `payment/setup_payment.html` | Choose payment method |
| `payment/process_payment.html` | Enter amount, process |
| `payment/receipt.html` | View/issue receipt |
| `dispatch/assign.html` | Select vehicle + driver |
| `dispatch/confirmation.html` | Dispatch confirmed |
| `tracking/tracking.html` | View tracking (stub — "being integrated") |
| `tracking/pod.html` | Proof of delivery form |
| `components/status_badge.html` | Reusable status badge macro |
| `components/flash_messages.html` | Flash message renderer |
| `emails/signup_confirmation.html` | Supabase confirm signup email |
| `emails/user_invitation.html` | Invitation email |

### CSS / JS

| File | Purpose |
|------|---------|
| `tailwind.src.css` | Tailwind v4 input — custom theme colors, fonts, shadows, animations |
| `tailwind.css` | Built output (gitignored) |
| `app.css` | Small custom overrides (smooth scroll, reduced motion) |
| `order_form.js` | Live sidebar preview + CSRF protection + service type help toggle |

### Config (`frontend/config.py`)

| Key | Default | Description |
|-----|---------|-------------|
| APP_ENV | development | Environment name |
| FASTAPI_URL | http://127.0.0.1:8000 | Backend URL |
| FLASK_HOST/PORT | 127.0.0.1:5000 | Flask server |
| SECRET_KEY | dev-only | Session signing |
| ADMIN_PASSWORD | admin | Seeded admin login |
| SUPABASE_URL | "" | Supabase project URL |
| SUPABASE_KEY | "" | Supabase anon key |
| SUPABASE_SERVICE_ROLE_KEY | "" | Service role key |
| SEEDED_CUSTOMER_PASSWORD | password | Default customer password |
| CSRF_ENABLED | True | CSRF protection |
| SESSION_COOKIE_HTTPONLY | True | Security flag |

### Seeded Accounts

| Role | Name | Email | ID | Password |
|------|------|-------|----|----------|
| Admin | System Admin | admin@smartfleet.vn | 100 | ADMIN_PASSWORD env (default `admin`) |
| Customer | Nguyen Minh Anh | minhanh@example.vn | 1 | SEEDED_CUSTOMER_PASSWORD env |
| Customer | Tran Gia Bao | giabao@example.vn | 2 | same |
| Customer | Saigon Retail Company (B2B) | info@saigonretail.vn | 3 | same |
| Customer | Mekong Foods Distribution (B2B) | ops@mekongfoods.vn | 4 | same |

---

## 5. Auth System

### Login Flow
1. User enters email + password at `/login`
2. `_find_account(email)` checks: SEEDED_ADMINS → SEEDED_CUSTOMERS → session `created_customers`
3. If found, `verify_user_password(user_id, password)` checks HMAC comparison
4. On success: `login_user(user_id, name, role)` sets session vars → redirect to `/dashboard`
5. Passwords stored **in-memory** (`USER_PASSWORDS` dict) — **not persisted** (demo only)

### Registration Flow
1. User enters name + email at `/register`
2. Backend creates customer via `POST /api/v1/customers` (name, INDIVIDUAL, 0 credit_limit)
3. Temp password generated (`secrets.token_urlsafe(32)`)
4. Supabase `POST /auth/v1/signup` sends confirmation email with `redirect_to=/auth/set-password?email=...`
5. Stores minimal data in `session["created_customers"]` (max 10 entries)
6. User clicks confirmation link → `GET /auth/set-password?email=...` → sets permanent password → auto-login

### Session
- `session["user_id"]` = customer_id (for customers) or 100 (for admin)
- `session["user_name"]`, `session["user_role"]`, `session["_csrf_token"]`
- `session.permanent = True`
- Jinja globals: `get_current_user()`, `is_authenticated()`

---

## 6. Workflow Flows

### Order Lifecycle (full chain)

```
Customer Order (PENDING_APPROVAL)
    │
    ▼
Admin Assess ──► APPROVED_PENDING_PAYMENT
    │               │
    ├─► REJECTED    │
    │               ▼
    └─► PENDING_CLARIFICATION
                Customer Pay
                    │
                    ▼
            CONFIRMED_FOR_DISPATCH
                    │
                    ▼
            Admin Dispatch (assign vehicle + driver)
                    │
                    ▼
            DISPATCHED ──► In Transit ──► DELIVERED
                    │
                    ▼
            Payment Confirmed + POD
                    │
                    ▼
            COMPLETED
```

### Customer Order Form (simplified)
- Pickup address, Drop-off address, Package type (Document/Electronics/Furniture/Food/Other), Weight (kg), Size (m³)
- Auto-fields: `customer_id` from session, `origin_branch_id` = first branch, `service_type` = STANDARD
- Live sidebar preview updates as user types

### Admin Order Form (full)
- Customer dropdown, branch dropdown, pickup, dropoff, weight, volume, service type (Standard/Express/Needs clarification)

### Assessment
- Backend checks service_type → if blank → CLARIFICATION
- Checks available vehicle capacity → if insufficient → REJECTED
- Otherwise → APPROVED

### Payment
- Choose method: GATEWAY / COD / POSTPAID
- Enter amount → process → receipt reference → receipt issued

### Dispatch
- Select available vehicle + driver for order's branch
- Assignment creates shipment + tracking record

### Tracking (⚠️ STUB)
- `tracking_routes.py` returns placeholder message: *"Tracking API endpoints are being integrated"*
- No backend tracking endpoints exist
- POD form exists but saves offline (no API integration)

---

## 7. What's Implemented ✅

### Backend (FastAPI)
- [x] Customer CRUD (create, get by ID)
- [x] Branch listing
- [x] Order CRUD (create, list, get, assess, complete)
- [x] Payment method setup, payment processing, receipt generation
- [x] Dispatch assignment, available vehicles/drivers listing
- [x] Database schema with all tables + triggers + RPCs
- [x] Full validation (Pydantic) + error handling + response envelope
- [x] Supabase integration via service-role key

### Frontend (Flask)
- [x] Unified login (email+password, auto-detect admin vs customer)
- [x] Registration with Supabase confirmation email
- [x] Set password flow (from email link)
- [x] Customer account page (profile, stats, recent orders, quick links)
- [x] Customer order form (AhaMove-style simplified)
- [x] Admin order form (full with customer/branch/service selection)
- [x] Order listing with filters (customer, status)
- [x] Order assessment (trigger + view result)
- [x] Payment method setup + processing + receipt
- [x] Dispatch assignment + confirmation
- [x] Proof of delivery form
- [x] Dashboard (recent orders, quick links)
- [x] Landing page (hero, stats, how-it-works, CTA)
- [x] Public pages (services, about, contact)
- [x] Tailwind CSS v4 static build (npm → CLI)
- [x] Live form preview (order_form.js)
- [x] CSRF protection on all forms
- [x] Flash messages
- [x] Responsive layout

---

## 8. What's Missing / Needs Work 🔴

### Critical
- [ ] **Tracking endpoints (backend)**: `tracking_routes.py` is empty — no tracking stream, no GPS points, no shipment milestone API
- [ ] **Tracking frontend**: Page shows "being integrated" placeholder — no real-time tracking, no map, no status updates
- [ ] **Password storage**: In-memory `USER_PASSWORDS` dict — **all passwords lost on server restart**. Need database-backed auth

### Important
- [ ] **Order editing/update endpoint**: Once created, orders cannot be edited. If service_type is blank → needs clarification, the only option is to create a new order
- [ ] **Customer email in DB**: Email is only in frontend config/session — not persisted in `customers` table. Profile, notifications, and lookup rely on it
- [ ] **POD API integration**: `POST /tracking/<id>/pod` saves offline (flash message only) — no backend call
- [ ] **Shipment milestone tracking**: `shipments` table and `dispatch_assignments` are created but no frontend for viewing shipment progress
- [ ] **Complete order flow**: Backend `PATCH /orders/{id}/complete` exists, but no frontend button/trigger to call it

### Nice-to-have
- [ ] **Order cancellation**: No endpoint or UI for cancelling an order mid-flow
- [ ] **Driver/vehicle management UI**: No frontend for managing vehicles/drivers (create, update, list)
- [ ] **Branch management UI**: No frontend for managing branches
- [ ] **Reports UI**: `report_generation_logs` table exists but no frontend for reports
- [ ] **Admin dashboard**: Current dashboard shows same data for admin and customer — admins need a proper ops view (charts, KPIs, pending actions)
- [ ] **Notifications**: No toast/notification system for order status changes
- [ ] **Pagination**: Order list (`GET /orders`) has no pagination — all orders returned at once
- [ ] **Search/filter on order list**: Only customer_id + status filters — no text search, date range
- [ ] **Error pages**: Only generic error.html — no 403, 404, 500 distinction
- [ ] **Loading states**: No skeleton screens or loading spinners when API calls are in-flight
- [ ] **Dark mode**: Not implemented

---

## 9. Known Issues 🐛

| Issue | Status |
|-------|--------|
| `redirect_to` in Supabase signup may not be included in confirmation email link (need to check Auth logs) | Unconfirmed |
| Registration with existing email returns a generic error instead of "email already registered" | Unhandled |
| No email column in `customers` table — lookup across session/config is fragile | Known |
| `guest_client` test fixture in `conftest.py` logs no user in — customer-order-form route redirects to login | Affects tests |
| Tracking routes in order list link to `/tracking/<id>` which shows placeholder | Known |
| In-memory passwords lost on restart — no persistence mechanism | Known |

---

## 10. Test Coverage

### Backend: 106 tests
| File | Tests | What's tested |
|------|-------|---------------|
| `test_order_api.py` | 23 | Order creation, validation, assessment, completion, error codes |
| `test_order_service.py` | 14 | Service layer — create customer, list branches, assess, complete |
| `test_order_schemas.py` | 12 | Pydantic validation — locations, weight, volume, service type |
| `test_dispatch_api.py` | 10 | Create dispatch, list available vehicles/drivers |
| `test_dispatch_service.py` | 8 | Service layer for dispatch |
| `test_payment_*.py` | 15 | Payment methods, process, receipts |
| `test_core_response.py` | 6 | Response envelope format |
| `test_exception_handlers.py` | 4 | Error handler responses |
| `test_enums.py` | 2 | Enum values |
| `test_config.py` | 3 | Settings loading |
| `test_health.py` | 1 | Health endpoint |
| `test_final_audit.py` | 5 | Integration smoke tests |
| `test_schemas_*.py` | 3 | Additional schema tests |

### Frontend: 57 tests
| File | Tests | What's tested |
|------|-------|---------------|
| `test_order_routes.py` | 28 | Order form rendering, submission, validation, customer order flow |
| `test_app.py` | 12 | App creation, config, CSRF, error handler, blueprints |
| `test_final_audit.py` | 7 | Session boundary, filters, login redirect, order form labels, API error safety |
| `test_api_client.py` | 10 | HTTP success, validation errors, envelope parsing, timeouts, unavailability |

**Total: 163 tests** — all passing.

---

## 11. Navigation Map (for UI reference)

```
Unauthenticated:
  Header: SF logo | Home | Services | About | Contact | Sign in | Get started
  Footer: Home | Services | About | Contact

Authenticated (Customer):
  Header: SF logo | Dashboard | Account | New order | [Avatar Name] | Logout
  Footer: Dashboard | New order | Account | Orders

Authenticated (Admin):
  Header: SF logo | Dashboard | Orders | New order | [Avatar Name] | Logout
  Footer: Dashboard | New order | Account | Orders
```

---

## 12. Quick Start

```bash
# Start everything
start.bat

# Or manually:
python -m pip install -r requirements.txt
npm install
npm run css:build
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
python -m frontend

# Tests
python -m pytest backend/tests/ frontend/tests/ -q
```

---

## 13. Key Files Reference

```
D:\SmartFleet_ABC-Trans\
├── .env                          # Supabase credentials + env vars
├── start.bat                     # One-click dev server launcher
├── package.json                  # Tailwind CSS build scripts
├── pyproject.toml                # Python project config
│
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app factory
│   │   ├── api/order_routes.py   # Customer, Branch, Order endpoints
│   │   ├── api/dispatch_routes.py
│   │   ├── api/payment_routes.py
│   │   └── api/tracking_routes.py    # EMPTY — needs implementation
│   │   ├── services/             # Business logic layer
│   │   ├── schemas/              # Pydantic request/response models
│   │   └── models/               # SQLAlchemy-like Pydantic models
│   └── supabase/
│       ├── schema.sql            # Full DDL (16 tables + triggers + RPCs)
│       └── seed.sql              # Seed data
│
├── frontend/
│   ├── auth/routes.py            # Login, register, set-password, logout
│   ├── customer/routes.py        # Account page
│   ├── dashboard/routes.py       # Dashboard
│   ├── order/routes.py           # Order creation, listing, assessment
│   ├── payment/routes.py         # Payment methods, process, receipts
│   ├── dispatch/routes.py        # Assign vehicles/drivers
│   ├── tracking/routes.py        # Tracking (stub) + POD
│   ├── templates/                # 26 Jinja2 templates
│   └── static/js/order_form.js   # Live preview + form helpers
│
└── docs/                         # Documentation artifacts
```
