---
name: SmartFleet Fleet Telematics Console
description: "A role-aware command system that keeps one shipment visibly connected from A1 order through A4 proof of delivery."
colors:
  graphite-deep: "#070d11"
  graphite-chassis: "#0b1217"
  graphite-raised: "#121c22"
  graphite-seam: "#263138"
  warm-data-plane: "#f4f2e9"
  warm-panel: "#f7f6f0"
  warm-inset: "#eceee9"
  warm-inset-deep: "#eaeae4"
  cool-divider: "#d9dcd6"
  cool-divider-strong: "#c2c8c5"
  cool-divider-heavy: "#a1aaa9"
  primary-text: "#11191e"
  primary-text-deep: "#0a1014"
  secondary-text: "#59666c"
  tertiary-text: "#788489"
  muted-text: "#3d4a51"
  graphite-seam-light: "#35444d"
  on-graphite-text: "#aeb7b8"
  surface-white: "#ffffff"
  chartreuse-signal: "#dce622"
  chartreuse-soft: "#f8fac7"
  chartreuse-border: "#ccd764"
  chartreuse-deep: "#697400"
  chartreuse-text: "#566000"
  chartreuse-text-deep: "#3d4500"
  safety-orange: "#ff5a12"
  safety-orange-deep: "#b93400"
  safety-orange-soft: "#fff0e7"
  safety-orange-text: "#9e2d00"
  warning-amber: "#d97706"
  warning-soft: "#fff3d6"
  warning-border: "#f0c36d"
  warning-text: "#6b4300"
  danger-red: "#c62e2e"
  danger-soft: "#fee8e5"
  danger-border: "#f0b3ac"
  danger-text: "#9c2424"
  danger-text-deep: "#7d1d1d"
  # Interaction states derived from the base palette.
  chartreuse-hover: "#edf25f"
  chartreuse-line: "#94a000"
  graphite-hover: "#18242b"
  graphite-hover-raised: "#233039"
  graphite-outline: "#53616a"
  divider-hover: "#d9ddda"
  warning-text-strong: "#663c00"
typography:
  display:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(3.2rem, 6vw, 5.4rem)"
    fontWeight: 800
    lineHeight: 0.9
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(2.7rem, 5vw, 4.6rem)"
    fontWeight: 800
    lineHeight: 0.92
    letterSpacing: "-0.03em"
  page-title:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(2.4rem, 4.5vw, 3.8rem)"
    fontWeight: 800
    lineHeight: 0.94
    letterSpacing: "-0.03em"
  title:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.45rem"
    fontWeight: 750
    lineHeight: 1.05
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
    letterSpacing: "normal"
  label:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.72rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.08em"
  micro-label:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.68rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "0.06em"
  figure:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.85rem"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.02em"
  data:
    fontFamily: "JetBrains Mono, monospace"
    fontSize: "0.85rem"
    fontWeight: 500
    lineHeight: 1.3
    letterSpacing: "normal"
  field-label:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.78rem"
    fontWeight: 800
    lineHeight: 1.3
    letterSpacing: "0.05em"
  body-compact:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.88rem"
    fontWeight: 400
    lineHeight: 1.45
    letterSpacing: "normal"
  body-small:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.82rem"
    fontWeight: 400
    lineHeight: 1.4
    letterSpacing: "normal"
  caption:
    fontFamily: "Source Sans 3, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.7rem"
    fontWeight: 700
    lineHeight: 1.35
    letterSpacing: "0.05em"
rounded:
  mark: "0.45rem"
  chip: "0.55rem"
  control: "0.6rem"
  panel: "0.8rem"
  status: "999px"
spacing:
  xs: "0.25rem"
  sm: "0.5rem"
  md: "0.75rem"
  lg: "1rem"
  xl: "1.5rem"
  2xl: "2rem"
components:
  button-signal:
    backgroundColor: "{colors.chartreuse-signal}"
    textColor: "{colors.graphite-deep}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "0.75rem 1.25rem"
    height: "3.25rem"
  button-dark:
    backgroundColor: "{colors.graphite-raised}"
    textColor: "{colors.warm-panel}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "0.75rem 1rem"
    height: "3.25rem"
  input:
    backgroundColor: "#ffffff"
    textColor: "{colors.graphite-raised}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "0.85rem 0.95rem"
  status-ready:
    backgroundColor: "{colors.chartreuse-soft}"
    textColor: "{colors.chartreuse-deep}"
    typography: "{typography.label}"
    rounded: "{rounded.status}"
    padding: "0.35rem 0.65rem"
  status-action:
    backgroundColor: "{colors.safety-orange-soft}"
    textColor: "{colors.safety-orange-deep}"
    typography: "{typography.label}"
    rounded: "{rounded.status}"
    padding: "0.35rem 0.65rem"
  status-danger:
    backgroundColor: "{colors.danger-soft}"
    textColor: "{colors.danger-red}"
    typography: "{typography.label}"
    rounded: "{rounded.status}"
    padding: "0.35rem 0.65rem"
---

# Design System: SmartFleet Fleet Telematics Console

## Overview

### Final polish direction — Calm Logistics Control

The 2 August 2026 final pass keeps the connected route and precise record identity from the Fleet
Telematics Console exploration, but deliberately reduces its visual volume. The final interface is
not an industrial-theme showcase: it is a calm logistics product in which status, reason, and next
action are understood before decorative system character.

When this section conflicts with the earlier visual exploration below, this final direction and
the tokens in `frontend/static/css/app.css` / `tailwind.src.css` are authoritative:

| Token role | Final value | Use |
|---|---|---|
| Canvas | `#f6f7f9` | Calm application background |
| Surface | `#ffffff` | Forms, task panels, tables |
| Navy | `#0f1b2d` | Global navigation and structural framing |
| Primary blue | `#2563eb` | One dominant action, links, current progress |
| Success green | `#15803d` | Paid, delivered, completed only |
| Attention amber | `#b45309` | Pending, clarification, recoverable blocking |
| Danger red | `#b91c1c` | Rejected, failed, destructive or terminal states |
| Border | `#dde2e9` | Dividers and resting containers |
| Focus | blue 2 px outline / 4 px ring | Keyboard and form focus |

Final composition rules:

- Dashboards show one dominant role-prioritised action, followed by compact counts and supporting
  queues. They do not repeat a full lifecycle timeline.
- Customer and driver pages use plain-language headings. Administrator pages retain greater data
  density without giving ineligible or empty work equal prominence.
- The four-stage rail is compact on operational pages. The seven-step audit history is disclosed
  on request so it remains available without blocking the user task.
- Driver actions stack vertically and the current primary action becomes a sticky 44+ px mobile
  control. The new-order submit action follows the same mobile reach principle.
- Barlow Condensed remains a distinctive landing/brand voice; Source Sans 3 is the dominant
  operational heading and body face.
- Earlier chartreuse and safety-orange guidance below records the design history. Those colours are
  no longer the final primary/success/current-state implementation.

### A4 live route refinement

Tracking is a map-first operational surface rather than a dark coordinate diagram. Recorded GPS
points use a calm OpenStreetMap/Leaflet canvas, blue route line, distinct start/latest markers,
compact route metrics, and a local schematic fallback. Drivers request device location explicitly;
permission, locating, success, timeout, unavailable and manual-entry states remain visible and
keyboard accessible. A location is not persisted until the driver confirms **Save GPS point**.

### A3 compact assignment refinement

Dispatch assignment prioritises completion speed over inventory enumeration. Readiness counts and
blocking conditions appear before selection; the three lowest-spare-capacity eligible vehicles form
a ranked, keyboard-accessible shortlist with the non-binding best fit selected by default. Remaining
vehicles live in a searchable, internally scrolling fleet disclosure instead of a long dropdown or
page-length table. Long rejection lists remain collapsed into bounded diagnostic disclosures.
When either resource type has zero eligible records, the empty select and inactive submit action are
replaced by a clear blocker with refresh/recovery navigation. Backend validation remains
authoritative for every assignment.

**Creative North Star: "Route Tape Command Center"**

SmartFleet is an operational console, not a generic logistics SaaS dashboard. Its defining visual
mechanism is one connected A1–A4 route tape that makes a shipment read as a controlled journey:
order and assessment, payment, dispatch, then tracking and proof of delivery. Graphite instrument
chassis frame a warm ivory data plane; chartreuse marks completion and readiness, while
safety-orange marks the stage that needs work now.

The public surface may persuade, but signed-in surfaces must optimize for operating speed. The
current record, its status, the next permitted action, and the responsible role take precedence over
secondary detail. Tables, ledgers, physical seams, condensed headings, and monospace identifiers
create the fleet-telematics character without pretending that illustrative maps, metrics, or live
vehicle telemetry exist.

**Key Characteristics:**

- One shipment remains visually and semantically connected across A1–A4.
- Role-aware controls expose only the work a customer, administrator, or driver may perform.
- Mechanical chevrons, ledgers, and data planes replace equal-sized generic card grids.
- Operational states always pair color with explicit text and a clear next or recovery action.
- Record identifiers remain visible and use the correct `ORD-`, `SHP-`, and `PAY-` vocabulary.

### Evidence boundary

Automated UI and integration evidence runs against dependency-injected `FakeSupabase` and frontend
stub clients so it remains deterministic. Separately, the configured development Supabase project
passed the controlled A1–A4 journey and the new lifecycle/resource read models on 31 July 2026.
Live evidence must continue to be labelled separately from automated evidence, and no Supabase key,
server secret, `.env` value, or production claim may appear in UI copy, screenshots, logs, or ZIPs.

## Colors

The palette behaves like safety equipment: a quiet graphite-and-ivory base carries sparse,
high-meaning chartreuse and orange signals.

### Primary

- **Graphite Chassis:** the command bar, role desk, authenticated action panels, and other
  structural surfaces that frame the work.
- **Chartreuse Signal:** completed route stages, primary public calls to action, active navigation
  indicators, and ready/success emphasis.

### Secondary

- **Safety Orange:** the current route stage and urgent next action.
- **Deep Safety Orange:** links and compact action text on light data planes, preserving readable
  contrast where the brighter orange would be weak.

### Neutral

- **Warm Data Plane:** the page canvas and broad operational workspace.
- **Warm Panel:** form, table, and detail surfaces.
- **Graphite Raised:** dark controls and nested chassis surfaces.
- **Graphite Seam / Cool Divider:** mechanical joins, table rules, and section boundaries.
- **Secondary Text:** explanations, helper copy, timestamps, and non-primary metadata.

### Semantic

- **Warning Amber:** recoverable delays, pending attention, and service interruption guidance.
- **Danger Red:** invalid input, denied operations, failed payment, and terminal failure.
- Success may use chartreuse or the established deeper success tone, but must always include a
  textual state label.

**The Sparse Signal Rule.** Chartreuse and safety-orange are operational signals, not decoration.
Do not spread either color across unrelated cards, body copy, or background ornament.

**The State Pairing Rule.** Never communicate pending, active, complete, or failed using color
alone; pair the field with a readable label, message, or action.

## Typography

**Display Font:** Barlow Condensed with Arial Narrow and sans-serif fallbacks  
**Body Font:** Source Sans 3 with system sans-serif fallbacks  
**Data Font:** JetBrains Mono with monospace fallback

The condensed display face supplies the physical instrument voice and lets operational headings
carry authority without wasting horizontal space. Source Sans 3 keeps forms and dense records
comfortable to scan. JetBrains Mono is reserved for identifiers, timestamps, and measured values.

### Hierarchy

- **Display:** extra-bold, tightly tracked, uppercase hero or authentication statement; use
  sparingly and keep line lengths short.
- **Headline:** extra-bold command-page or major workflow heading with balanced wrapping.
- **Title:** condensed panel, stage, or ledger heading, normally uppercase.
- **Body:** regular or semibold copy, with explanatory passages limited to roughly 55–70
  characters per line where practical.
- **Label:** compact, strongly weighted field and data labels. Uppercase is appropriate for true
  instrument labels and statuses, not as a decorative pre-heading.
- **Data:** monospace `ORD-`, `SHP-`, `PAY-`, timestamps, coordinates, and numeric operational
  values only.

**The No Eyebrow Rule.** Do not place a tiny all-caps category label above every page heading.
Hierarchy must come from the heading, context rail, and adjacent operational data.

**The Identifier Voice Rule.** A database or transaction identifier uses the data face; people,
routes, instructions, and button labels remain in the body face.

## Layout

The core signed-in shell is a full-width graphite command bar followed by a centered workspace with
a maximum width of `90rem`. The route tape appears before page-specific work. Dashboard content
uses an asymmetric command grid: the queue owns the larger field and the role-aware next-action
panel forms a narrower instrument bay. Forms favor a main task column plus a smaller route,
summary, or rule context column; operational lists use real tables with horizontal overflow when
the data cannot safely reflow.

Spacing follows a compact 4/8/12/16/24/32-pixel rhythm. Dividers and aligned rows create density;
large blank gaps are reserved for the public hero or deliberate empty states. Cards do not all
receive equal visual weight: the current task and next valid action lead, while supporting facts
recede.

At widths below `960px`, two-column command and authentication layouts become a single column, and
the authentication form moves ahead of the narrative so the primary control is in the first
viewport. The A1–A4 tape remains a horizontal, scroll-snapping sequence instead of losing its
connected geometry. Below `640px`, page actions stack, metrics become a 2×2 grid, ledgers simplify
their columns, and route stages keep a usable minimum width. The authenticated mobile navigation
is horizontally scrollable, while the desktop navigation appears from the medium breakpoint.

**The First-Viewport Rule.** Show the current context and the control needed to proceed before
secondary explanation, especially on authentication and mobile task pages.

**The Continuous-Chain Rule.** Responsive changes may scroll or compact the route tape, but must
not turn A1–A4 into unrelated generic cards.

## Elevation & Depth

Depth is structural and restrained. Dark chassis, warm planes, one-pixel seams, and clipped
chevrons establish most hierarchy. Shadows support a floating console or actionable panel; they do
not accompany every border.

### Shadow Vocabulary

- **Soft:** `0 5px 16px -10px rgba(7,13,17,0.38)` for compact controls and restrained panels.
- **Card:** `0 12px 28px -18px rgba(7,13,17,0.5)` for primary operational containers.
- **Elevated:** `0 24px 48px -24px rgba(7,13,17,0.52)` for overlays or a dominant console.
- **Orange Glow:** `0 10px 26px -16px rgba(255,90,18,0.45)` only when an active action needs
  additional emphasis.

**The Seam-Before-Shadow Rule.** Prefer a mechanical divider or tonal surface change. Do not combine
a strong border and a strong shadow on the same resting panel.

## Shapes

Controls use gently mechanical corners around `0.6rem`; major containers stay close to `0.8rem`.
The wordmark plate is tighter. Fully rounded geometry is reserved for compact status badges, dots,
and genuinely circular indicators—not navigation, full-width actions, panels, or arbitrary text
containers.

The signature route tape uses connected chevrons with a leading flat edge and pointed continuation.
Completed stages are chartreuse, the current stage is orange with an animated underline sweep, and
future stages use the warm panel neutral. Each segment carries an A-number, text state, and icon so
its meaning survives color and motion loss.

**The Mechanical Silhouette Rule.** Use edges, seams, chevrons, and aligned ledger rows to express
the console. Avoid oversized soft capsules and excessive decorative rounding.

## Components

### Connected A1–A4 route tape

- **Context:** show `ORD-<order_id>` until a shipment exists, then promote the visible context to
  `SHP-<shipment_id>`. Use `PAY-<payment_id>` only on payment-specific records and receipts.
- **State derivation:** A1 is complete after approval; A2 after confirmation for dispatch; A3 after
  dispatch; A4 after guarded order completion. Rejected or clarification work remains in A1,
  approved pending payment in A2, confirmed-for-dispatch in A3, and dispatched/delivered work in
  A4.
- **Visual state:** complete is chartreuse, active is safety-orange, and pending is warm neutral.
  Every state includes the words `Complete`, `Current stage`, or `Pending`.
- **Responsive behavior:** preserve the connected chevrons and allow horizontal scroll with snap.
  A compact version reduces stage height but not information semantics.
- **Motion:** active-stage sweep lasts `720ms` with
  `cubic-bezier(0.16, 1, 0.3, 1)` and is disabled by the reduced-motion preference.

### Role-based Action Centre

- Every role receives named operational queues with counts, honest empty states, and a contextual
  next-action link on each record.
- Admin queues cover assessment, payment attention, ready dispatch, active shipments, and awaiting
  POD. Customer queues cover clarification, payment, active shipment, and completion. Driver
  queues cover assignment, tracking start, milestone update, and POD.
- The Action Centre consumes the aggregate lifecycle endpoint once per load; ownership/assignment
  filters are applied before any record is rendered.

### Unified lifecycle timeline

- The seven visible steps are Order, Assessment, Payment, Dispatch, Tracking, POD, and Completion.
- Each step uses `Completed`, `Current`, or `Blocked`, includes the correct `ORD-`, `PAY-`, or `SHP-`
  identifier, shows a stored timestamp when one exists, and explains the blocking reason without
  inventing history.
- The timeline scrolls within its own region on narrow screens and must never create page-level
  horizontal overflow.

### Dispatch resource intelligence

- Resource ledgers show every vehicle/driver with branch, availability, Eligible/Ineligible state,
  and plain-language reasons. Only eligible entries appear in selectors.
- Vehicle eligibility compares `capacity_volume` to cargo `volume_m3`, matching the backend rule.
  Cargo `weight_kg` remains visible context because the current vehicle schema has no weight limit.
- The backend mutation repeats all order, branch, availability, and capacity guards.

### Tracking visualisation

- Valid GPS points render as a time-ordered schematic SVG route with a joined line, start/latest
  labels, last-updated time, and a coordinate ledger. It is explicitly not described as a road map.
- Invalid coordinates are excluded with a visible recovery message; an empty route teaches the
  driver how to create the first point.
- Event history includes `PICKED_UP`, `IN_TRANSIT`, `DELIVERED`, and `DELIVERY_FAILED`. Missing
  per-event timestamps are labelled unavailable instead of being fabricated.
- Terminal milestones remove mutation controls and direct the user to event/POD evidence.

### Navigation

- The public header offers direct sign-in and customer registration.
- Authenticated navigation begins with Command center. Customers see A1, A2, and A4; administrators
  also see A3; drivers see Assigned deliveries rather than unowned order and payment queues.
- The active desktop item uses a chartreuse bottom seam. Hover and focus use a raised graphite
  field. Mobile keeps the same stage wording in a horizontal operational strip.
- Hiding a link is not authorization. Corresponding server-side ownership and role checks remain
  mandatory.

### Buttons and links

- Signal actions use chartreuse on graphite text; dark actions use the raised graphite field on
  white text; outline actions belong on dark chassis.
- Primary controls are approximately `3.25rem` high with compact mechanical corners and direct
  verbs such as `Assess order`, `Set up payment`, or `Assign dispatch`.
- Hover may lift by one pixel over `160ms ease-out`; focus uses a visible two-pixel deep-orange
  outline with offset. Disabled submit controls reduce opacity and use the wait cursor.
- Inline table actions use deep safety-orange text and must name the destination or mutation.

### Forms and validation

- Every field has an explicit visible label. Required constraints and suitable input types belong
  in HTML, while backend validation remains authoritative.
- White fields use a one-pixel neutral stroke. Focus shifts to the dark chartreuse border and a
  four-pixel translucent chartreuse ring. Invalid fields shift to danger red and place the message
  adjacent to the field via `aria-describedby` where available.
- Failed validation retains correct values and lets the user correct the same submission. A form
  alert summarizes form-level failure without replacing individual field messages.
- Protected submissions disable their submit buttons to prevent duplicate mutations. If data
  needed to submit cannot load, disable the relevant controls and explain how to retry.

### Status, feedback, and recovery

- Status badges are compact pills because status is genuinely tag-like. They include a dot and
  readable normalized text; success/ready, pending/action, failure, and neutral states use distinct
  semantic fields.
- Flash feedback uses `aria-live="polite"`; errors use `role="alert"`, while non-error confirmation
  uses `role="status"`.
- Empty states name why no records exist and provide the first valid action when one is available.
  Loading/submitting state prevents duplicate action and must not erase entered data.
- Error states use plain operational language: what could not load or complete, whether the user's
  work was kept, and the safe retry or return path. Never expose stack traces, SQL, table names,
  internal hosts, credentials, or raw database exceptions.
- Success output preserves the relevant ID and state transition, then links to the next legitimate
  stage instead of a generic dashboard redirect.

### Business-rule alignment

- **A1:** an administrator may edit or delete only a `PENDING_APPROVAL` request, with a dedicated
  confirmation surface for deletion. Once assessment begins, the order becomes an immutable audit
  record. Clarification creates a corrected linked request and never rewrites the original.
- **A2:** gateway outcomes are simulated; failure retry is capped at three attempts. COD and
  Postpaid are deferred-settlement strategies that may confirm an eligible order for dispatch.
- **A3:** only an administrator selects a valid available vehicle and driver. Assignment and
  shipment creation retain separate operational identities.
- **A4:** only an assigned driver may mutate tracking/POD for that delivery. POD follows delivery,
  and final order completion remains guarded by the implemented payment and delivery rules.
- Customer ownership and driver assignment boundaries apply before protected data is rendered.
  Friendly 403/404 recovery pages must not leak whether another user's record exists.

## Do's and Don'ts

### Do:

- **Do** keep the route tape and the role's next valid action ahead of secondary operational detail.
- **Do** use the correct visible record vocabulary: `ORD-` for orders, `SHP-` for shipments, and
  `PAY-` for payments.
- **Do** preserve entered values, place validation near the field, and provide a specific recovery
  action for service errors.
- **Do** use tables and aligned ledgers for comparable operational records; use cards only for a
  distinct bounded task or state.
- **Do** verify responsive order, keyboard focus, text-plus-color statuses, reduced motion, and
  role isolation whenever a new surface is added.
- **Do** label fake/stub automated evidence and live Supabase evidence separately.

### Don't:

- **Don't** fall back to a generic equal-card dashboard, generic SaaS blue, or unrelated decorative
  gradients.
- **Don't** add page-category eyebrows above every heading or use uppercase microcopy as visual
  filler.
- **Don't** turn ordinary buttons, navigation, containers, or action bars into pills; reserve full
  rounding for compact status and circular indicators.
- **Don't** flatten A1–A4 into disconnected mobile boxes or hide the active and completed states.
- **Don't** use an order ID where a shipment or payment ID is the subject, and never conflate order,
  assignment, shipment, payment, tracking, or POD records.
- **Don't** show raw technical errors, fabricate live telemetry or commercial performance claims,
  or mix deterministic automated evidence with the separately verified development Supabase run.
- **Don't** expose an action merely because the template can link to it; role and ownership checks
  must agree in navigation, routes, and backend services.
