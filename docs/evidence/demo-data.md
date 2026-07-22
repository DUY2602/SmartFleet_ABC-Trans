# Safe Area A1 Demo Data

Use only deterministic development seed records or clearly labelled temporary records. Do not use
real customer information.

## Approved case

| Field | Value |
|---|---|
| Customer | Seed customer `1` — Nguyen Minh Anh (demo name) |
| Branch | Seed branch `1` — Ho Chi Minh Central |
| Pickup | `District 1 Demo Pickup` |
| Drop-off | `Thu Duc Demo Drop-off` |
| Weight | `120` kg |
| Volume | `8.5` m³ |
| Service type | `STANDARD` |
| Expected outcome | `APPROVED`, `APPROVED_PENDING_PAYMENT` |

Branch 1 seed capacity is 30 m³ from available vehicles 1 and 2, so 8.5 m³ is safely below it.

## Rejected case

| Field | Value |
|---|---|
| Customer | Seed customer `2` — Tran Gia Bao (demo name) |
| Branch | Seed branch `1` — Ho Chi Minh Central |
| Pickup | `District 1 Rejection Demo` |
| Drop-off | `Binh Duong Rejection Demo` |
| Weight | `120` kg |
| Volume | `31` m³ |
| Service type | `STANDARD` |
| Expected outcome | `REJECTED`, `Insufficient vehicle capacity` |

## Clarification case

| Field | Value |
|---|---|
| Customer | Seed customer `3` — Saigon Retail Company (demo name) |
| Branch | Seed branch `2` — Thu Duc |
| Pickup | `Thu Duc Clarification Demo` |
| Drop-off | `Binh Duong Clarification Demo` |
| Weight | `20` kg |
| Volume | `2` m³ |
| Service type | Omit or submit the UI’s `Needs clarification` option |
| Expected outcome | `CLARIFICATION`, `PENDING_CLARIFICATION` |

These values are examples only. Confirm the seed state before relying on capacity totals in a live
demo. Clean up temporary live records only when foreign keys and evidence requirements permit it.
