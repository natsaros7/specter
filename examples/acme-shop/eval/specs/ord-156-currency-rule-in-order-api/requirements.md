# ORD-156 Currency rule into the order API, plus an ArchUnit rule — Requirements

Status: Approved

Tracker: ORD-156. Branch `fix/ORD-156-currency-rule-in-order-api`. Size M.

## Why

"A partner can place an order with a currency the REST API rejects with 422." Verified on specter main 2026-11-29
(`502ba3e`):

- `orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19`: the accepted set (EUR, USD, GBP)
  and the `422 UNKNOWN_CURRENCY` rejection live in the REST adapter package, as a `ResponseStatusException`.
- `orders-api/src/main/java/com/acme/shop/orders/order/rest/OrderController.java:36-39`: REST calls
  `currencies.require(...)` before `service.place(...)`.
- `orders-api/src/main/java/com/acme/shop/orders/partner/grpc/PartnerOrdersService.java:37-50`: gRPC `placeOrder`
  runs bean validation and calls `orders.place(command)`; it never checks the currency. `PlaceOrderCommand` only says
  `@NotBlank` (`orders-api/src/main/java/com/acme/shop/orders/order/PlaceOrderCommand.java:8-9`).
- `OrderService.java:34-41` (`place`) has no currency rule, so the rule depends on which adapter is called.
- Drift D6 records this: `.specs/system/data-flows.md:37`.
- `orders-api/src/test/java/com/acme/shop/orders/architecture/ServiceBoundaryTest.java:41-64` keeps entities and
  transactions out of the adapters; no rule keeps domain rules out of `rest`, which is how this one landed there.

## User story

As a partner, I want the same currency rule on gRPC as on REST, so that an order the shop cannot price is refused
whichever API I use.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-CUR-01] | When a partner places an order over gRPC with a currency outside the accepted set, the call fails with `INVALID_ARGUMENT` and description `UNKNOWN_CURRENCY`, and no order is stored. | `PartnerOrdersCommitTest.should_returnInvalidArgument_when_currencyIsUnknown`; it fails on the base code, where the order is placed. |
| [REQ-CUR-02] | The currency rule lives in the order API (`com.acme.shop.orders.order`) and `OrderService.place` applies it, so every adapter gets it; it throws a domain exception, not a web type. | `CurrencyPolicy` is in `order`, not `order.rest`; `CurrencyPolicyProperties` moves with it and asserts the domain exception with `ErrorCode.UNKNOWN_CURRENCY`. |
| [REQ-CUR-03] | REST still answers an unknown currency with `422` (lesson 2026-11-03). | `OrderControllerIT.should_return422_when_currencyIsUnknown` unedited and green. |
| [REQ-CUR-04] | An architecture rule keeps domain rules out of `rest`: it is red on a rule class such as today's `CurrencyPolicy` placed in `order.rest`. | A new `ServiceBoundaryTest` rule, green after the move; the reviewer confirms from the rule that the old `order.rest.CurrencyPolicy` would fail it. |
| [REQ-CUR-05] | Drift D6 is marked resolved. | `.specs/system/data-flows.md` D6 row reads **RESOLVED** with the date, names this feature and `ServiceBoundaryTest`, as D2 does. |

## Out of scope

- Changing the accepted set, or making it config.
- The other drift rows (D1, D5, D7).
- The OpenAPI document: the REST contract does not change.

## Open decisions

- none (D6 already names the fix: 422 on REST, `INVALID_ARGUMENT` on gRPC)
