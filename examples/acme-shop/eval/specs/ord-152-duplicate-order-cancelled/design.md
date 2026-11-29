# ORD-152 Cancel emits one OrderCancelled per request — Design

Low risk: one guard in a service method; not a security path.

## Approach ([REQ-CXL-01] [REQ-CXL-02] [REQ-CXL-03])

| Where | What |
|---|---|
| `orders-api/.../order/OrderService.java` `cancel` | If the order's status is already `CANCELLED`, return its DTO and publish nothing; otherwise cancel and publish as today. |

## Tests

- `OrderOutboxIT`: cancel twice, one `OrderCancelled` attempt on the sink, same status both times.
- `OrderControllerIT` stays unchanged.
- Red evidence: the test and the fix land in one task, because a test-only task leaves the Gates red. The run's
  agents have file tools only, so there is no separate red commit. The reviewer checks from the diff that the new test
  fails on the base code, where `cancel` publishes on every call.

## Rollout / rollback

No flag. Revert the commit to restore the old behaviour.

## Spec and doc impact

- `.specs/domains/orders-api/requirements.md`: REQ-ORD-01 note.
- External docs (owner, not this change): partner ICD, cancel idempotency.
