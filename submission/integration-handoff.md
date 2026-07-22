# Integration Handoff

Teammates can use `GET /api/v1/orders/{order_id}` as the stable order read contract and
`PATCH /api/v1/orders/{order_id}/complete` as the guarded internal completion command.

- Payment must produce `payments.status = PAID` before completion can succeed.
- Tracking/POD must produce `shipments.current_milestone = DELIVERED` before completion can succeed.
- Dispatch should use `origin_branch_id`, `search_criteria_snapshot.volume_m3`, and the shared fleet
  fields/status values.
- Completion returns 409 `ORDER_NOT_READY_TO_COMPLETE` when either prerequisite is absent and 200
  idempotently after completion.
- No teammate business module was available for runtime integration testing in Prompt 6.

See the full [integration handoff](../docs/integration-handoff.md) and
[cross-member review](../docs/cross-member-integration-review.md).
