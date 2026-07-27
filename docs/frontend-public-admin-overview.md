# SmartFleet Frontend Handoff

## What We Built
- A polished public logistics landing page for SmartFleet with premium branding, service sections, proof cards, and clear calls to action.
- Public self-service entry points for customers to create an account and start a shipment booking.
- Admin-protected order review and operations screens so internal staff can inspect orders without exposing them to visitors.
- A dedicated admin login screen with CSRF protection and session-based authentication.

## Public vs Admin Flow
- Public visitors can browse the marketing site, create an account, and start booking a shipment.
- Order listing, review, and operational visibility are gated behind admin login.
- The booking page remains usable for public demos, while the operations board redirects unauthenticated visitors to the admin login page.

## Key Files
- `frontend/templates/home.html` — public landing page and service pitch.
- `frontend/templates/base.html` — shared layout, navigation, and footer.
- `frontend/routes.py` — public home page plus admin login/logout.
- `frontend/order/routes.py` — shipment booking, account signup, and protected order views.
- `frontend/templates/admin/login.html` — admin sign-in screen.
- `frontend/templates/order/search.html` — shipment booking form.
- `frontend/templates/order/orders.html` — protected operations board.

## Notes
- Tailwind is currently loaded via CDN in `frontend/templates/base.html`.
- Admin access uses the `ADMIN_PASSWORD` environment variable, with a development default in `.env.example`.
- The backend fallback and service-role support were kept so the frontend can render even when Supabase is unavailable during local development.

## Next Checks
- Verify the app in-browser on mobile and desktop widths.
- Replace the Tailwind CDN with a production build if you want a deploy-ready frontend.
- If you want true customer auth later, the next step is adding a customer login/session flow separate from admin access.
