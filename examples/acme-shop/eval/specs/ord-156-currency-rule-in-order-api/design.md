# ORD-156 Currency rule into the order API, plus an ArchUnit rule — Design

Critical tier: the new rule sits in `orders-api/src/test/java/com/acme/shop/orders/architecture/`, which `*/architecture/*`
takes to `critical`. Deep review; human `required`. (The seed table says `domain`; goals.md E4 records that mismatch as a
finding.)

## Approach ([REQ-CUR-01] [REQ-CUR-02] [REQ-CUR-03] [REQ-CUR-04] [REQ-CUR-05])

| Where | What |
|---|---|
| `order/CurrencyPolicy` (moved from `order/rest/`) | Same accepted set; `require` throws `UnknownCurrencyException` instead of a `ResponseStatusException` ([REQ-CUR-02]). |
| `order/UnknownCurrencyException` (new) | Unchecked; message `ErrorCode.UNKNOWN_CURRENCY.name()`. In the `order` package, so `partner` may use it (ADR-013). |
| `OrderService.place` | Calls `currencies.require(command.currency())` before saving; `CurrencyPolicy` comes in through the constructor ([REQ-CUR-02]). |
| `OrderController` | Drops its `CurrencyPolicy` field; an `@ExceptionHandler(UnknownCurrencyException.class)` answers `422` with reason `UNKNOWN_CURRENCY` ([REQ-CUR-03]). |
| `PartnerOrdersService.placeOrder` | Catches `UnknownCurrencyException` around `orders.place` and answers `Status.INVALID_ARGUMENT.withDescription(ErrorCode.UNKNOWN_CURRENCY.name())` ([REQ-CUR-01]). |
| `ServiceBoundaryTest` | New rule, e.g. `should_hold_only_controllers_when_package_is_rest`: classes in `..rest..` other than `package-info` have a simple name ending in `Controller`, with a `because` that says to put domain rules in the order API ([REQ-CUR-04]). |
| `.specs/system/data-flows.md` | D6 row: 🟢, **RESOLVED <date>** by this feature; enforced by `ServiceBoundaryTest` ([REQ-CUR-05]). |

Test first: write `PartnerOrdersCommitTest.should_returnInvalidArgument_when_currencyIsUnknown` (the `place` helper
with `setCurrency("XXX")`) and see it fail before moving the rule. The run's agents have file tools only, so the
evidence is the test against the base code, not a separate commit.

### Task 1

- **Touches:** `orders-api/src/main/java/com/acme/shop/orders/order/`,
  `orders-api/src/main/java/com/acme/shop/orders/partner/grpc/PartnerOrdersService.java`,
  `orders-api/src/test/java/com/acme/shop/orders/partner/PartnerOrdersCommitTest.java`,
  `orders-api/src/test/java/com/acme/shop/orders/order/`,
  `orders-api/src/test/java/com/acme/shop/orders/architecture/ServiceBoundaryTest.java`,
  `.specs/system/data-flows.md`

## Tests

- gRPC: unknown currency gives `INVALID_ARGUMENT` `UNKNOWN_CURRENCY`; the existing `PartnerOrdersCommitTest` tests stay
  green (they place `EUR`).
- REST: `OrderControllerIT.should_return422_when_currencyIsUnknown` unedited.
- Property: `CurrencyPolicyProperties` (moved to `orders-api/src/test/java/com/acme/shop/orders/order/`) accepts the set
  and rejects any other 3-letter code with `UnknownCurrencyException`.
- Architecture: the new rule is green; it would be red on the old `order.rest.CurrencyPolicy`.

## Rollout / rollback

No flag. Partners sending an unaccepted currency now get `INVALID_ARGUMENT` where they got an order; announce it to
partner support before the merge. Revert the commit to undo.

## Spec and doc impact

- `.specs/system/data-flows.md` D6 (part of the task).
- External docs (owner, not this change): partner ICD, accepted currencies on `PlaceOrder`.
