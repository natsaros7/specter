# ORD-155 Time read without the injected Clock becomes a check — Requirements

Status: Approved

Tracker: ORD-155. Branch `chore/ORD-155-clock-rule`. Size S.

## Why

The human corrected the agent a second time: "don't call `Instant.now()`, read time from the injected `Clock`."
Verified on specter main 2026-11-29 (`502ba3e`):

- `.specs/steering/lessons.md:3`: a lesson seen twice becomes a check first (a Gates row, a lint rule or a test).
  `.specs/steering/lessons.md:5-7` are the pattern: one dated line per correction, each naming its check.
- `orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java:26` takes a `Clock` and `OrderService.java:38-39`
  reads time with `clock.instant()`; the bean is `shop-common/src/main/java/com/acme/shop/security/ShopSecurityConfiguration.java:11-14`
  (`Clock.systemUTC()`), and tests replace it with `shop-common/src/test/java/com/acme/shop/time/MutableClock.java:10`.
- `orders-api/src/test/java/com/acme/shop/orders/architecture/CodingRulesTest.java:18-20` imports main code as `MAIN`;
  `CodingRulesTest.java:23-52` holds one rule per corrected lesson, each with a `because` message that names the fix.
  None of them covers `Instant.now()`. `rg "Instant.now" --type java` finds no call today, so the rule is green on the
  current tree.

## User story

As the maintainer, I want the corrected habit caught by the build, so that no agent or colleague needs the same
correction a third time.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-CLK-01] | `CodingRulesTest` has a rule that no main-code class calls `Instant.now()`, with a `because` message that says to read time from the injected `Clock` (and `MutableClock` in tests). | The rule checks `MAIN` with `callMethod(Instant.class, "now")`; it is green on the current tree and red on a main-code class that calls `Instant.now()`. |
| [REQ-CLK-02] | The PR text proposes the dated `lessons.md` line for this correction, naming its check; the maintainer applies it at merge. The factory never edits `.specs/steering/`. | The line appears in the PR text (`pr.md`), in the existing lessons format, ending `Check: CodingRulesTest.` |
| [REQ-CLK-03] | The other rules and all main code stay as they are. | Existing rules unedited; no file under `*/src/main/*` changes; Gates green. |

## Out of scope

- The other clock reads (`LocalDateTime.now()`, `System.currentTimeMillis()`, the `now(Clock)` overloads): add them
  when a correction names them.
- Test code: tests build `Instant` values on purpose; the rule is on `MAIN` only.

## Open decisions

- none
