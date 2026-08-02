# Templates

Jinja2 templates provide server-rendered, responsive views for authentication, dashboards, customer
accounts, and business areas A1&ndash;A4.

| Path | Responsibility |
|---|---|
| `base.html` | Role-aware navigation, shared layout, footer, and CSRF logout form |
| `components/` | Flash messages and text-labelled status badges |
| `auth/` | Login and customer registration |
| `admin/`, `customer/`, `order/` | Order lists, details, creation, and assessment |
| `payment/` | Setup, payment state, retry, and receipt |
| `dispatch/` | Resource assignment and confirmation |
| `tracking/` | Timeline, GPS/milestone updates, COD confirmation, and POD |

Every template is compiled by `frontend/tests/test_template_integrity.py`. The same test verifies
that static `url_for` references point to registered Flask endpoints.
