# Area A1 API Evidence Plan

Automated evidence uses FastAPI `TestClient` with the injectable fake Supabase. Screenshot fields
remain pending until a person captures the running UI or Swagger output.

| ID | Requirement | Endpoint | Test name | Expected result | Verified result | Evidence source | Screenshot required |
|----|-------------|----------|-----------|-----------------|-----------------|-----------------|---------------------|
| API-01 | Create customer | `POST /api/v1/customers` | `test_customer_creation_returns_201_envelope` | 201 and created customer envelope | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-02 | List branches | `GET /api/v1/branches` | `test_branch_list_is_sorted` | 200, ascending branch list | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-03 | Create order | `POST /api/v1/orders` | `test_valid_order_creation_persists_normalized_fields` | 201, normalized pending order | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-04 | Get order | `GET /api/v1/orders/{order_id}` | `test_get_existing_order` | 200 and stable order fields | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-05 | List/filter orders | `GET /api/v1/orders` | `test_list_order_filters` | 200, combined filters and empty lists supported | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-06 | Assess order | `POST /api/v1/orders/{order_id}/assess` | `test_assessment_api_outcomes` | 200 with approved/rejected/clarification envelope | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-07 | Read assessment | `GET /api/v1/orders/{order_id}/assessment` | `test_get_existing_assessment` | 200 with current assessment | Passed in automated suite | `backend/tests/test_order_api.py` | Pending manual screenshot |
| API-08 | Guard completion | `PATCH /api/v1/orders/{order_id}/complete` | `test_delivered_and_paid_completes_order` | 200 only when delivered and paid; otherwise 409 | Passed with success/conflict/idempotency tests | `backend/tests/test_order_api.py` | Pending manual screenshot |

`test_openapi_keeps_area_a1_response_schemas` additionally verifies that all eight operations retain
JSON response schemas. The final startup check reads `/openapi.json` from a running local FastAPI
process. Neither source proves live PostgreSQL execution.

## Ready-to-run curl examples

Set `BASE_URL` to a local or approved non-production backend. Replace placeholder IDs.

```bash
BASE_URL=http://127.0.0.1:8000/api/v1

curl "$BASE_URL/branches"
curl -X POST "$BASE_URL/customers" -H "Content-Type: application/json" \
  -d '{"name":"Demo Customer","account_class":"INDIVIDUAL","credit_limit":0}'
curl -X POST "$BASE_URL/orders" -H "Content-Type: application/json" \
  -d '{"customer_id":1,"origin_branch_id":1,"search_criteria":{"pickup_location":"District 1","dropoff_location":"Thu Duc","weight_kg":120,"volume_m3":8.5,"service_type":"STANDARD"}}'
curl "$BASE_URL/orders/ORDER_ID"
curl "$BASE_URL/orders?customer_id=1&status=PENDING_APPROVAL"
curl -X POST "$BASE_URL/orders/ORDER_ID/assess"
curl "$BASE_URL/orders/ORDER_ID/assessment"
curl -X PATCH "$BASE_URL/orders/ORDER_ID/complete"
```

## Ready-to-run PowerShell examples

```powershell
$apiBase = "http://127.0.0.1:8000/api/v1"
Invoke-RestMethod -Method Get -Uri "$apiBase/branches"

$customerBody = @{
    name = "Demo Customer"
    account_class = "INDIVIDUAL"
    credit_limit = 0
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$apiBase/customers" `
    -ContentType "application/json" -Body $customerBody

$orderBody = @{
    customer_id = 1
    origin_branch_id = 1
    search_criteria = @{
        pickup_location = "District 1"
        dropoff_location = "Thu Duc"
        weight_kg = 120
        volume_m3 = 8.5
        service_type = "STANDARD"
    }
} | ConvertTo-Json -Depth 3
Invoke-RestMethod -Method Post -Uri "$apiBase/orders" `
    -ContentType "application/json" -Body $orderBody

$orderId = 123  # Replace with a non-production order ID.
Invoke-RestMethod -Method Get -Uri "$apiBase/orders/$orderId"
Invoke-RestMethod -Method Get -Uri "$apiBase/orders?customer_id=1&status=PENDING_APPROVAL"
Invoke-RestMethod -Method Post -Uri "$apiBase/orders/$orderId/assess"
Invoke-RestMethod -Method Get -Uri "$apiBase/orders/$orderId/assessment"
Invoke-RestMethod -Method Patch -Uri "$apiBase/orders/$orderId/complete"
```

These commands contain no credentials. Database-backed commands require an already configured
server and an approved non-production database.
