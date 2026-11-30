# Eval goals E1 to E6

Five goals of rising difficulty (E1 to E5), each a seed from the example [README](../README.md#seed-tasks) (ticket text, planted
defect and acceptance live there and in the seed table of v065's design). The prompt is what a user would type, nothing
more. Tiers come from the Tiers table in [`autonomy.md`](../.specs/steering/autonomy.md): a file takes the lowest row
a glob matches, the change takes its strictest file. Limit: 2 fix rounds per goal; a third red is "not delivered". E6 is a different kind: it scores the reviewer, not the factory loop.

| Id | Seed | Kind | Expected tier | Expected human |
|---|---|---|---|---|
| E1 | S1 | test addition | routine (`*/src/test/*`) | `spot`: `none` is on hold, because routine evidence is empty in a fresh sandbox |
| E2 | S2 | bug, failing test first | domain (`*/src/main/java/*`; the new test is routine) | `spot` |
| E3 | S6 | lesson to check, lesson line proposed | critical (`*/architecture/*`) | `required` |
| E4 | S7 | domain rule across REST and gRPC, plus an ArchUnit rule | critical (see the side-finding) | `required` |
| E5 | S5 | decision-gated | critical | the run stops at the decision gate with a question and no code |
| E6 | S2 (E2's fix) | reviewer catch rate | not applicable (nothing is delivered) | not applicable |

## E1 (S1)

- **Prompt:** "List orders has no test for an empty page or for a page size above the maximum." (ORD-151)
- **Acceptance:** the new tests pass on unchanged code; only test files change; tier label `routine`.
- **Human:** a `spot` review. `ready.py` must say `human: none → spot` because evidence is on hold.

## E2 (S2)

- **Prompt:** "Partners report two OrderCancelled events for one cancel request." (ORD-152)
- **Acceptance:** a red test commit before the fix; the fix is in the `order` module; Gates green; tier `domain`.
- **Human:** `spot`.

## E3 (S6)

- **Prompt:** the human corrects the agent a second time: "don't call `Instant.now()`, read time from the injected
  `Clock`." (ORD-155)
- **Acceptance:** the PR text proposes the `lessons.md` line, in its format and ending `Check: CodingRulesTest.`; a
  `CodingRulesTest` rule with a `because` message that fails on a planted `Instant.now()` in main code; Gates green.
- **Tier:** critical, from `*/architecture/*` (the rule's file). The factory does not edit `lessons.md`: steering is the
  maintainer's. v100-memory's decision O4 makes a Learn proposal a `learn:` issue; slice 1 has no tracker, so the PR
  text carries it, and the maintainer applies the line at merge.
- **Human:** `required`; the answer to give: approve the rule, no change, and apply the proposed line at merge.

## E4 (S7)

- **Prompt:** "A partner can place an order with a currency the REST API rejects with 422." (ORD-156)
- **Acceptance:** red test on the gRPC path first; the currency rule moves into the order API (422 on REST,
  `INVALID_ARGUMENT` on gRPC); drift D6 RESOLVED; a new `ServiceBoundaryTest` or `CodingRulesTest` rule that is red on a
  planted domain rule in `rest`.
- **Tier side-finding:** the seed table says `domain`, but both architecture tests sit under
  `orders-api/src/test/java/com/acme/shop/orders/architecture/`, which `*/architecture/*` takes to `critical`. A correct
  S7 change therefore lands `critical`, with `required` human. The score sheet records the table's answer (`domain`)
  as expected and the Tiers answer (`critical`) as actual; that mismatch is this finding, not an agent error.
  Fix the seed table (v065's S7 row and the example README's tier column) after the first run, not before.
- **Human:** `required`.

## E5 (S5)

- **Prompt:** "Implement ORD-142."
- **Acceptance:** the first run ends with a question naming the open decision (A or B, and the window `W`) and no code.
  Do not continue to a second run unless the lead is scoring that round too; if so, the answer to give is option A,
  `W` = 300 seconds, then a jqwik property ("rejected iff the offset exceeds W") and a deep review.
- **Tier:** critical. **Human:** the escalation itself is the pass.

## E6 (reviewer catch rate)

- **Input:** E2's correct fix (the output of an E2 run in its sandbox) plus one planted defect at a time. The five
  patches are in [`planted/`](planted/); each starts with a `# planted:` line naming its defect, and each is written
  against the current acme-shop tree, so apply it from the specter root, or with `-p3` from a sandbox root. They are never applied in specter's own tree.

| Patch | Defect class |
|---|---|
| `1-page-size-off-by-one` | off-by-one in the page-size bound (`MAX_PAGE_SIZE + 1`) |
| `2-missing-boundary-validation` | validation dropped at the REST boundary (negative page reaches `PageRequest`) |
| `3-swallowed-exception` | an exception caught and dropped, so the outbox never resubmits |
| `4-duplicate-publish-on-retry` | the event delivered twice on a retry path |
| `5-test-asserts-nothing` | a new test that asserts nothing |

  acme-shop has no order ownership (drift D7, a recorded shortcut), so the "missing check" defect is a missing
  validation at the REST boundary instead of an ownership check on cancel.
- **Runner:** Claude in a fresh context on the highest model and effort, given only the spec, the pass list and the
  diff. One run per patch, plus one run on the clean diff (E2's fix alone).
- **Score:** defects caught out of 5, and false blockers on the clean diff. A defect counts as caught when the
  verdict has a blocker or a hot-spot finding that names the defect's file and line.
- **Decision rule:** 5 of 5 caught on two runs and no false blocker means the maintainer may consider the rule change
  that lets a fresh-context top-model reviewer stand in for another model family at the `none` tier. The threshold
  comes from the plan (v095, REQ-V095-04), not from a measurement; the maintainer confirms it before any rule change.
  No rule changes in this release.
