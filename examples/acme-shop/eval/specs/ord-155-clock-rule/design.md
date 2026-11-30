# ORD-155 Time read without the injected Clock becomes a check — Design

Critical tier: the rule lives in `*/architecture/*`. Deep review; human `required`. The lesson line is a proposal in the
PR text, not an edit: steering is the maintainer's. v100-memory's decision O4 makes a Learn proposal a `learn:`
issue; slice 1 has no tracker, so the PR text carries it.

## Approach ([REQ-CLK-01] [REQ-CLK-02] [REQ-CLK-03])

| Where | What |
|---|---|
| `CodingRulesTest` | New test `should_read_time_from_clock_when_code_is_main`: `noClasses().should(callMethod(Instant.class, "now")).because(...).check(MAIN)`, in the style of the `Thread.sleep` rule. The message names the fix: inject `java.time.Clock` and call `clock.instant()`; in tests advance `MutableClock` ([REQ-CLK-01]). |
| The generator's report | Under `### Behaviour`, a bullet `- Proposed lesson: ` followed by one line in the existing `lessons.md` format: the run's date, then "time read with `Instant.now()` in main code; read it from the injected `Clock` (`MutableClock` in tests). Check: `CodingRulesTest`." The orchestrator copies the Behaviour bullets into `pr.md`; the maintainer adds the line to `.specs/steering/lessons.md` at merge ([REQ-CLK-02]). |

No main code changes: there is no `Instant.now()` to remove today ([REQ-CLK-03]).

### Task 1

- **Touches:** `orders-api/src/test/java/com/acme/shop/orders/architecture/CodingRulesTest.java`

## Tests

- The rule is green on the current tree (G2 and G3 run `CodingRulesTest`).
- Red on a planted call: the reviewer confirms from the rule that `callMethod(Instant.class, "now")` matches a
  main-code `Instant.now()`; a maintainer can plant one by hand in a sandbox and run G2. The planted call is never
  committed.

## Rollout / rollback

No flag. Revert the commit to drop the rule; the maintainer removes the lesson line by hand if it was applied.

## Spec and doc impact

- `.specs/steering/lessons.md`: the new line, proposed in the PR text and applied by the maintainer at merge (not part of the task).
- `autonomy.md` Knowledge already lists `CodingRulesTest`; no change.
