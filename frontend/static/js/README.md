# JS

**Client-Side JavaScript** — Optional progressive enhancement for Area A1 forms.

## Role & Purpose

The single script shows clarification help and prevents accidental duplicate form submission. It
does not call FastAPI, calculate capacity, or contain other business rules. The pages remain usable
when JavaScript is disabled.

## Key Components

| File | Responsibility |
|------|----------------|
| `order_form.js` | Optional clarification help and duplicate-submit prevention for Area A1 |

## Design Patterns

- **Progressive enhancement** — All FastAPI calls are server-side in Flask; JavaScript is optional
- **No business duplication** — Backend validation and assessment remain authoritative
