# JS

**Client-Side JavaScript** — Frontend interactivity, API communication, and real-time features.

## Role & Purpose

This directory contains JavaScript files that power client-side behavior for the Smart Fleet Management System. These scripts handle dynamic UI updates, communicate with the FastAPI backend via HTTP requests, manage real-time tracking updates, and enhance the user experience across all 5 phases of the logistics workflow.

## Key Components (Expected Files)

| File | Responsibility |
|------|----------------|
| `main.js` | Core JavaScript — shared utilities, API client setup, event handling, and initialization |
| `orders.js` | Order management — form validation, order submission, approval actions (Phase 1) |
| `payments.js` | Payment processing — payment form handling, invoice display, transaction updates (Phase 2 & 5) |
| `dispatch.js` | Dispatch board — vehicle/driver selection, assignment confirmation (Phase 3) |
| `tracking.js` | Real-time tracking — map integration, GPS data polling/WebSocket, status badges (Phase 4) |
| `reports.js` | Report viewer — chart rendering, data filtering, export actions (Phase 5) |

## Design Patterns

- **Modular functions** — Each workflow phase has its own module for maintainability
- **Fetch API** — Modern HTTP requests to the FastAPI backend
- **Event delegation** — Efficient event handling for dynamic DOM content