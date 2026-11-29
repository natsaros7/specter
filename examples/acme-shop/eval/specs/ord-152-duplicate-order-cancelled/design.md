# ORD-152 Cancel emits one OrderCancelled per request — Design

Low risk: one guard in a service method; not a security path.

## Approach ([REQ-CXL-01] [REQ-CXL-02] [REQ-CXL-03])

| Where | What |
|---|---|
| `orders-api/.../order/OrderService.java` `cancel` | If the order's status is already `CANCELLED`, return its DTO and publish nothing; otherwise cancel and publish as today. |

## Tests

- `OrderOutboxIT`: cancel twice, one `OrderCancelled` attempt on the sink, same status both times.
- `OrderControllerIT` stays unchanged.

## Rollout / rollback

No flag. Revert the commit to restore the old behaviour.

## Spec and doc impact

- `.specs/domains/orders-api/requirements.md`: REQ-ORD-01 note.
- External docs (owner, not this change): partner ICD, cancel idempotency.
