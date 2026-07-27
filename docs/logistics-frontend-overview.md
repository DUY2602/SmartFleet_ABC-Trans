# SmartFleet Logistics Frontend Overview

## What Changed
- Replaced the old plain Flask UI shell with a Tailwind CSS powered logistics experience.
- Added a new home page that presents SmartFleet as a premium logistics service platform.
- Restyled the booking, customer, operations, assessment, and error screens to match one visual system.
- Kept the existing Flask route structure and backend form contracts intact.

## Key Pages
- `/` - home page with hero, stats, service cards, workflow, and CTA sections.
- `/orders/new` - shipment booking form with a polished two-column layout.
- `/orders` - operations board for filters, status review, and assessment actions.
- `/orders/customers/new` - customer self-signup page with a branded side panel.
- `/orders/<id>/created` and `/orders/<id>/assessment` - confirmation and assessment views with clearer hierarchy.

## Design Direction
- Visual style: bold, block-based, navy-first logistics branding with gold accents.
- Typography: Outfit for display headings and Work Sans for body copy.
- UX pattern: hero plus trust proof, followed by operational sections and a strong closing CTA.
- Motion and accessibility: reduced-motion friendly, visible focus states, and readable contrast.

## Implementation Notes
- Tailwind is loaded through the CDN in `frontend/templates/base.html`.
- The custom stylesheet is now intentionally small and only handles motion and support rules.
- Status badges and flash messages were converted to utility-class-based components.
- Existing JavaScript still protects form submissions and shows service clarification help.

## Files to Review
- `frontend/templates/base.html`
- `frontend/templates/home.html`
- `frontend/templates/order/search.html`
- `frontend/templates/order/orders.html`
- `frontend/templates/order/customer_form.html`
- `frontend/templates/order/order_created.html`
- `frontend/templates/order/assessment_result.html`
- `frontend/static/css/app.css`

## Notes for the Team
- The backend integration remains unchanged, so existing API-driven workflows still work.
- The signup page is now framed as customer self-service, even though the backend currently stores it as the same customer creation flow.
- The new home page can be expanded later into pricing, tracking, or support pages.
- A natural next step is adding a dedicated shipment tracking page and a live status timeline.
