# Area A1 UI Evidence Checklist

No image evidence existed at the time of this audit, so every capture is marked **Pending**. A
suggested filename is a plan, not a claim that the file exists.

| ID | Screenshot | Purpose | Setup and input | Expected visible result | Suggested filename | Status |
|----|------------|---------|-----------------|-------------------------|--------------------|--------|
| UI-01 | New-order page | Show complete intake form and branch/customer choices | Start both servers; open `/orders/new` | Accessible customer, branch, route, load and service controls | `01-new-order.png` | Pending |
| UI-02 | Customer creation | Show A1 customer intake | Open `/orders/customers/new` | Name, account class, credit limit and navigation | `02-new-customer.png` | Pending |
| UI-03 | Order-created confirmation | Prove PRG and POST-only assessment | Submit a valid standard order | New order ID/details and **Assess order** button | `03-order-created.png` | Pending |
| UI-04 | Approved result | Demonstrate sufficient capacity | Branch 1, volume `8.5`, service `STANDARD` | **Order approved** and **Ready for payment**; payment disabled | `04-approved.png` | Pending |
| UI-05 | Rejected result | Demonstrate capacity rejection | Branch 1, volume above `30`, service `STANDARD` | **Order rejected** and insufficient-capacity reason | `05-rejected.png` | Pending |
| UI-06 | Clarification result | Demonstrate missing service rule | Choose **Needs clarification** | **More information required** and clarification reason | `06-clarification.png` | Pending |
| UI-07 | Recent orders | Show operational overview | Create several demo orders; open `/orders` | Rows/cards with status labels and safe actions | `07-recent-orders.png` | Pending |
| UI-08 | Filtered recent orders | Prove filter UX | Filter by a seeded customer and status | Only matching rows or clear empty state | `08-filtered-orders.png` | Pending |
| UI-09 | Validation error | Prove retained form values | Submit blank pickup or non-positive volume | Field error, diagnostic code, retained safe values | `09-validation-error.png` | Pending |
| UI-10 | Backend unavailable | Prove transport error UX | Stop FastAPI; open `/orders/new` | Safe unavailable message and disabled form; no URL/trace | `10-backend-unavailable.png` | Pending |
| UI-11 | Mobile layout | Show responsive behavior | Browser responsive mode at about 390 px | One-column form/cards, usable navigation, scrollable table | `11-mobile-layout.png` | Pending |
| UI-12 | FastAPI Swagger | Show all A1 operations | Open `/docs` with FastAPI running | Eight A1 operations under Customers/Branches/Orders | `12-swagger-a1.png` | Pending |
| UI-13 | Pytest output | Test evidence | Run `python -m pytest -q` | Final passing total with no failures | `13-pytest.png` | Pending |
| UI-14 | Ruff output | Static-quality evidence | Run `python -m ruff check backend frontend` | `All checks passed!` | `14-ruff.png` | Pending |

Before capture, use only non-production data, avoid showing `.env` or keys, keep the address bar free
of secret query values, and record the command date. Update **Status** to `Captured` only after the
corresponding real image is saved and reviewed.
