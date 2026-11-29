# ORD-151 List orders: empty page and oversized page — Design

Low risk: tests only, tier `routine` (`*/src/test/*`).

## Approach ([REQ-LST-01] [REQ-LST-02] [REQ-LST-03])

| Where | What |
|---|---|
| `OrderControllerIT` | New test: `GET /api/v1/orders?page=10000&size=20` answers `200` and `$` is an empty array ([REQ-LST-01]). The context is shared with the other tests, so pick a page far past any order they place. |
| `OrderServiceTest` (new, `orders-api/src/test/java/com/acme/shop/orders/order/`) | Plain unit test, no Spring context: mock `OrderRepository` with Mockito (from `spring-boot-starter-test`), stub `findAll(Pageable)` to return `Page.empty()`, call `list(0, size)`, capture the `Pageable` and assert its page size ([REQ-LST-02]). Pass a fixed `Clock` and a mock `ApplicationEventPublisher` to the constructor. |

The cap is checked at the service, not over HTTP: proving it through the REST API needs more than 100 orders in the
shared H2 database, and an "at most 100 rows" assertion on fewer rows passes whatever the cap is.

### Task 1

- **Touches:** `orders-api/src/test/java/com/acme/shop/orders/order/rest/OrderControllerIT.java`,
  `orders-api/src/test/java/com/acme/shop/orders/order/OrderServiceTest.java`

## Tests

- Empty page: page far past the last order, `200`, `[]`.
- Cap: 101 and 500 give 100 (101 catches an off-by-one such as `MAX_PAGE_SIZE + 1`); 100 gives 100.
- Test names follow `should_doX_when_Y`. No `Thread.sleep` (`CodingRulesTest`).

## Rollout / rollback

Tests only. Revert the commit to remove them.

## Spec and doc impact

- none: `.specs/domains/orders-api/requirements.md` REQ-ORD-01 already names `OrderControllerIT`.
