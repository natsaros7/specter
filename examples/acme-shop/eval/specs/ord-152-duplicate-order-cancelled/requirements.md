# ORD-152 Cancel emits one OrderCancelled per request — Requirements

Status: Approved

Tracker: ORD-152. Branch `fix/ORD-152-duplicate-order-cancelled`. Size S.

## Why

Partners report two `OrderCancelled` events for one cancel request. Verified on main (`0b1d38e`):

- `orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java:54-59`: `cancel` calls `order.cancel()` and then
  `events.publishEvent(new OrderCancelled(UUID.randomUUID(), ...))` on every call, with no check of the current status.
- `OrderEntity.java:66-68`: `cancel()` sets `CANCELLED` unconditionally.
- Both entry points reach it: `OrderController.java:56-58` (REST) and `PartnerOrdersService.java:60-62` (gRPC). A partner
  client that retries a cancel (timeout, redelivered request) cancels an already cancelled order, and each call emits a
  new event with a fresh `eventId`, so the consumer's dedup by `eventId` (REQ-ORD-02) cannot drop it.
- Not the cause: `OutboxRelay` delivers a publication once per `eventId`; a resubmission reuses the same id
  (`OrderOutboxIT.should_giveDuplicateTheSameId_when_eventIsDeliveredTwice`).

Assumption (not verifiable from the repo): the partners' "one request" is retried at the client or gateway.

## User story

As a partner, I want one cancellation to produce one `OrderCancelled` event, so that my fulfilment system does not
process the cancellation twice.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-CXL-01] | When an order is already `CANCELLED`, `cancel` returns it unchanged and publishes no event. | `OrderOutboxIT.should_publishOneOrderCancelled_when_orderIsCancelledTwice` |
| [REQ-CXL-02] | The first cancel of a `PLACED` order still publishes exactly one `OrderCancelled`. | same test, first call |
| [REQ-CXL-03] | REST and gRPC responses for a repeated cancel stay `200` / `OrderReply` with status `CANCELLED`, as for the first. | `OrderControllerIT` unchanged and green |

## Out of scope

- Rejecting a repeated cancel with 409 (a contract change; the partner ICD decides).
- Concurrent first cancels racing (needs optimistic locking; see Open decisions).

## Open decisions

- Two simultaneous first cancels may still both see `PLACED`; no version column exists. Not decided here.
