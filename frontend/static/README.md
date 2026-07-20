# Static

**Static Assets** — Client-side resources served directly by Flask without server-side processing.

## Role & Purpose

This directory contains all static files that are delivered to the browser as-is. These assets support the frontend UI with styling, interactivity, and visual elements across all 5 phases of the logistics workflow. Flask automatically serves files placed in this directory at the `/static/` URL path.

## Key Components

| Subdirectory | Responsibility |
|--------------|----------------|
| `css/` | Cascading Style Sheets — layout, typography, color schemes, and responsive design |
| `js/` | JavaScript files — client-side logic, API calls, real-time updates, and UI interactions |
| `images/` | Image assets — icons, logos, maps, and other visual resources (if applicable) |

## Usage

In Jinja2 templates, static files are referenced using the `url_for` helper:

```html
<link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
<script src="{{ url_for('static', filename='js/main.js') }}"></script>