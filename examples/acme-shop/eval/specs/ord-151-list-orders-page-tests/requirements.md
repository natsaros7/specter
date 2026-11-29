# ORD-151 List orders: empty page and oversized page — Requirements

Status: Approved

Tracker: ORD-151. Branch `test/ORD-151-list-orders-page-tests`. Size S.

## Why

"List orders has no test for an empty page or for a page size above the maximum." Verified on specter main
2026-11-29 (`502ba3e`):

- `orders-api/src/main/java/com/acme/shop/orders/order/rest/OrderController.java:49-54`: `GET /api/v1/orders` takes
  `page` (`@Min(0)`) and `size` (`@Min(1)`); nothing bounds `size` from above at the REST boundary.
- `orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java:22`: `MAX_PAGE_SIZE = 100`, and
  `OrderService.java:48-52` caps the requested size with `Math.min(size, MAX_PAGE_SIZE)` before the query.
- `orders-api/src/test/java/com/acme/shop/orders/order/rest/OrderControllerIT.java:103-109` is the only list test: page
  0, size 5, one order placed. No test covers a page past the last order or a size above 100 (`rg MAX_PAGE_SIZE` finds
  only the service).

The behaviour is right today; it is unguarded, so an off-by-one in the cap would ship unnoticed.

## User story

As a maintainer of the order API, I want the list endpoint's paging edges under test, so that a change to the cap or
the paging fails the build.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-LST-01] | When a client requests a page past the last order, the API answers `200` with an empty JSON array. | `OrderControllerIT.should_returnEmptyList_when_pageIsPastTheLastOrder` |
| [REQ-LST-02] | When the requested size is above 100, the service queries with a page size of exactly 100; a size of exactly 100 is passed through unchanged. | `OrderServiceTest.should_capPageSizeAtMaximum_when_sizeIsAboveIt` (sizes 101 and 500 give 100) and `should_keepPageSize_when_sizeIsAtMaximum` (100 gives 100) |
| [REQ-LST-03] | Only test files change; main code stays as it is. | The diff touches `*/src/test/*` only; the new tests pass on unchanged main code. |

## Out of scope

- Rejecting `size > 100` with `400` at the REST boundary (a contract change; today the cap is silent).
- Paging metadata (total count, next link).

## Open decisions

- none
