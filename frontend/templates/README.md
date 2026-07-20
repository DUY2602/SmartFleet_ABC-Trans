# Templates

**Jinja2 HTML Templates** — Server-rendered views and reusable UI components for the Smart Fleet Management System.

## Role & Purpose

This directory contains all Jinja2 template files that define the HTML structure of the web application. Templates are organized to support the full 5-phase logistics workflow, providing reusable layouts, partial components, and page-specific views. Flask renders these templates server-side, injecting dynamic data from the backend API.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `base.html` | Base layout template — shared header, navigation, footer, and block definitions |
| `index.html` | Landing page / dashboard — overview of KPIs, active orders, and system status |
| `orders/` | Order management templates — order list, create/edit form, approval view (Phase 1) |
| `payments/` | Payment templates — payment form, invoice viewer, transaction history (Phase 2 & 5) |
| `dispatch/` | Dispatch templates — dispatch board, assignment form, schedule view (Phase 3) |
| `tracking/` | Tracking templates — live map view, trip details, status timeline (Phase 4) |
| `reports/` | Report templates — report viewer, filter controls, export options (Phase 5) |

## Template Inheritance

All page templates extend `base.html` and override its blocks:

```jinja
{% extends "base.html" %}

{% block content %}
  <!-- Page-specific content here -->
{% endblock %}
```

## Design Patterns

- **Template inheritance** — Consistent layout via base template with overridable blocks
- **Macros** — Reusable UI components (forms, tables, modals) defined as Jinja2 macros
- **Server-side rendering** — Data is fetched from the FastAPI backend and rendered into HTML