# Templates

**Jinja2 HTML Templates** — Server-rendered views and reusable UI components for the Smart Fleet Management System.

## Role & Purpose

This directory contains the server-rendered Area A1 templates, shared layout, status/flash partials,
and safe generic error page. Other workflow pages are not implemented.

## Key Components

| File | Responsibility |
|------|----------------|
| `base.html` | Base layout template — shared header, navigation, footer, and block definitions |
| `order/` | Implemented create, confirmation, assessment, recent-order, and customer views |
| `components/` | Shared flash-message and text-labelled status badge components |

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
- **Partials** — Reusable flash messages and text-labelled status badges
- **Server-side rendering** — Data is fetched from the FastAPI backend and rendered into HTML
