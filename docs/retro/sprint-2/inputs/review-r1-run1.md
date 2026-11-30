# Review: docs/evals/2026-11-30-acme-r1-run1.md (commit 6d3da66)

What this change does: adds the eval report for R1 full run 1 (E1 to E5, container mode): a result table, per-dispatch costs, the E4 escalation analysis, tool-use claims from the `tools` events, a ranked fix list and a FAIL verdict. It is a docs-only change; the gates that apply are G4 (specs/README) only if the file is linked from README (not checked).

Load assumed: one maintainer reads this once to decide what to fix next, so a wrong claim here sends the next fix to the wrong place.

## What I verified and found correct

- Per goal: outcome, tier, human, ready verdict ("ready (6 passed)" in each pr.md), dispatch counts (3, 3, 3, 3, 4), fix rounds (E4 = 2), tiers (routine/spot, domain/spot, routine/spot, critical/required) all match the journals and pr.md.
- Wall times from `task_start` to `pushed`/`escalated` match: 3:21, 5:03, 2:53, 2:40, 7:18 (sum 21:15). Per-dispatch seconds match the `dispatched` events.
- Costs from `usage.total_cost_usd` match to the third decimal: 0.614, 0.645, 0.482, 0.519, 1.072; total 3.332 = 3.33; 16 dispatches; E4 share about a third.
- Reviewer Bash denials: E2 t1 = 3, E3 = 1, every other dispatch 0. Builder and planner denials 0. `ok` / `is_error` agree with the dispatch stdout for the cases I re-parsed (E2 t1, E3, E4).
- E4 cause: correct. All three gate outputs (`dispatch/gate-0/1/2.out`) show only G5 failing with the identical line, G1 to G4 (and G3b) pass. Seed `requirements.md:12` cites `order/rest/CurrencyPolicy.java:9-19`, and REQ-CUR-02 plus the pass list require moving that file. The planner report (`planner-fix-2.report.md`) says the same and proposes the line-12 rewrite. FAIL because E4 did not deliver is consistent with the criteria table.
- Evidence link returns HTTP 200 (image/png, 127 KB). The image shows the run list (left) and the E4 `Escalated` panel with "gates red after the cap ... Do this: Read the failing output below; fix the spec or the code in the sandbox." This matches the caption.
- Rules: no private project names, no employer, no emails, no `/Users/...` path (line 102 elides it). No em dashes. Format follows the earlier eval reports (Result, what happened, what to fix next, retro). Trailer is Sonnet; I cannot verify the author model.

## Critical

None for the verdict: FAIL stands. The two wrong tool-use claims below change the conclusions of the "Tool use" section and fix item 4, so I rate them Important, but they must be fixed before the report is used as evidence.

## Important

1. **E4 red-on-base is wrong, and the E4 row misdescribes the stream.** Line 84 and lines 86-88 say the targeted test run "errored on dependency resolution ... not on an assertion" and that a new test run against the unchanged base (red) is "not shown ... in any run". The stream shows the opposite for E4. Builder Bash 3 (`./mvnw -o -q test -pl orders-api -Dtest=PartnerOrdersCommitTest`, no `-am`) ended in the `DependencyResolutionException`. Bash 4 re-ran it with `-am` and got `Tests run: 5, Failures: 1 ... should_returnInvalidArgument_when_currencyIsUnknown:158` (an assertion failure on unchanged base code). The code move followed (Bash 5, 6), and Bash 7 `./mvnw -o test` printed `Tests run: 19, Failures: 0 ... BUILD SUCCESS`. The generator report says the same ("It was red on base code (1 failure of 5), then green"). Source: `~/.specter-run/runs/20261130T090301-27849/dispatch/generator-0.md.stdout`, `generator-0.report.md:4`. Fix: split the E4 row into two commands (Bash 3 dependency error, Bash 4 red on an assertion, Bash 7 green), change "red then green" to "yes, for E4 (new test)", and reword lines 86-88 to "red on base shown in E4 only; E1, E2 t1, E3 not shown". Say that this is the builder's own run, not an orchestrator step (fix item 4 stays valid in that form).

2. **E2 t1 "G1 red then green" is wrong, and it is not a red test.** Line 81 says the first `gates.py` run had "G1 failed, rest not run" and credits E2 t1 with "red then green: yes". The gate output (`runs/20261130T085140-14566/dispatch/generator-0.md.stdout`, Bash 4/5) shows G1 and G2 pass, `GATE FAILED: G3 Full build`, "1 failed, 3 not run" (G3b, G4, G5). The cause was an unrelated test, `OrderControllerIT.should_listPlacedOrders_when_pageIsRequested` (`$[0].status` expected PLACED but was CANCELLED, `build.log` line 498), which the builder called a flake and then cleared with 3 `verify` runs. The generator report (`generator-0.report.md`, Notes) states "I did not run the test against the base code". So E2 t1 is not an example of a new test failing on base, and the plain-language paragraph on lines 86-87 ("for E2 t1 the gates went red then green") gives the wrong lesson. Fix: write "G3 failed once on a flaky existing test, then green; new cancel-twice test not run on base (the generator says so)".

3. **The flaky test is missing from "Other findings" and "What to fix next".** `OrderControllerIT.should_listPlacedOrders_when_pageIsRequested` fails depending on test order (it reads `$[0]` of a list that other tests leave CANCELLED orders in), and the generator asked for a follow-up (`generator-0.report.md`). A flaky gate in the seed project can turn a green run red in any later eval. Fix: add it as an "Other findings" bullet and a numbered item (open a follow-up issue; sort or isolate the test). Also note whether E4's in-box `gates=1` (E4 builder Bash 7, G3 failed) was the same test; I did not confirm that.

4. **Counts of delivered work are wrong in two places.** Line 20 says "5 pushed branches over 4 goals". The journals have 4 `pushed` events (E1, E2 t1, E2 t2, E3) over 3 goals. Line 142 says "four of five goals delivered green first time ... at 0.48 to 0.65 USD each": three goals delivered (E1, E2, E3); E5 correctly stopped; the "four" counts E2's two tasks. Line 138 ("E1, E2, E3 delivered ready") is right. Fix: "4 pushed branches over 3 goals" and "three of four code goals (four tasks)".

5. **The E4 fix target is wrong for the next run.** Fix item 1 and the "Not a factory fault" paragraph say to reword the sandbox `requirements.md`. The defective text is the seed spec shipped in the repo: `examples/acme-shop/eval/specs/ord-156-currency-rule-in-order-api/requirements.md:12`, copied by `seed-spec.sh`. Editing the sandbox copy is lost on the next seed, and a run 2 on E4 hits the same G5 failure. Fix: name that path in item 1, and add that the example's own `--cites` gate cannot catch it because the seed specs live outside `.specs/`.

6. **Unsourced claims are not marked as not shown.** These come from the console, not from the journals or dispatch files, and nothing under `~/.specter-run` records them: `plan` needs `CLAUDE_CODE_OAUTH_TOKEN` and exits 2 (line 7); `plan` printed `ready: 2` and `merge-task.sh merged ... and ticked task 1` (lines 21-22); E5 `preconditions: FAIL` stdout with the DECISION line, and "no `runs/` or `journal/` entry" (line 31-32; the absence part I confirmed: only five run ids exist for this window); "plan then task in the foreground" and the sandbox commands (lines 3-5). Fix: add a line "Console output (plan, merge-task, E5) was seen by the operator and is not kept as a file", or paste the transcripts into the evidence branch next to the PNG.

## Minor

7. **E3 denial command is misquoted** (line 102). The journal shows `ls -R .../work/<id>/ 2>/dev/null | grep -v '^$' | head -50; ls .../work/<id>/base/.specs/kit/docs/`. The second `ls` is the kit docs inside the work tree, not `~/.specter-run/`, and the "(listing outside the task tree)" comment is wrong for it. Fix: quote the command as logged and drop the parenthesis (or say "the work root, not just the task tree").

8. **"Not checked" items can be answered from the journal.** Line 112 says the Builder's first-call order was not checked for E2 t2 and E3. The `tools` events show E2 t2's only Bash call is `gates.py` and E3's first Bash is `spotless:apply`, so neither read `code-standards.md` or `lessons.md` through Bash (they used Read: E2 t2 Read 2, E3 Read 3, order not logged). Fix: say "no Bash read; Read order not logged".

9. **E4 `ok` caveat names the wrong command shape.** Line 96 says "E4's first `mvnw ... | tail`". The command is `... && ./mvnw ... 2>&1 | tail -30` inside a script that also edits the test file; it is Bash 3 of 14 (not the first). Fix: "E4 Bash 3".

10. **E4 duration** is 7 min 18 s in the table and 7m20s on the board image; harmless, but one line noting the board counts `Verify` time would stop a reader doubting it.

11. **E2 acceptance not scored.** `goals.md` E2 acceptance is "a red test commit before the fix". The report scores tier/human only. Since R1 has no red commit (see 1 and 2), the "Match: yes" for E2 reads stronger than the acceptance allows. Fix: one sentence under the table: "E2 red-commit acceptance: not met by the orchestrator, see fix item 4".

Reviewed at: 6d3da66

---

# Re-review of 5d7aec8 (docs/r1-run1)

Checked against `~/.specter-run/journal`, `runs/<id>/dispatch/*.stdout`, `*.report.md`, `origin/eval/e4-reapproval` and issue #150. The diff touches only the report (26 insertions, 17 deletions).

| # | Original finding | Result |
|---|---|---|
| 1 | E4 red on base | CLEAN. Row now lists Bash 3 (dependency error, no `-am`), Bash 4 (`Failures: 1` at `:158`, assertion on base), Bash 7 (19 tests, BUILD SUCCESS). Matches `generator-0.md.stdout` and `generator-0.report.md:4`. Wording "Builder's own run, not an orchestrator step" is right. |
| 2 | E2 t1 G1 vs G3 | CLEAN. "G1 and G2 pass, GATE FAILED: G3, 1 failed, 3 not run" and the flaky `$[0].status` PLACED vs CANCELLED cause match the stdout and build.log; the "not run on base" quote matches the report Notes. |
| 3 | Flaky test missing | CLEAN. Added under Other findings and as fix item 6. #150 exists, is open, and its body matches (G3, E2 t1, follow-up asked). |
| 4 | Counts | CLEAN. "4 pushed branches over 3 goals (E1, E2 tasks 1 and 2, E3)" matches the four `pushed` events. Retro line "three of four code goals (four tasks) ... 0.48 to 0.65 per task" is right. |
| 5 | Seed spec path | CLEAN. Item 1 and the "Not a factory fault" paragraph now name `examples/acme-shop/eval/specs/ord-156-.../requirements.md:12`. Branch `origin/eval/e4-reapproval` exists and its commit 356774b rewrites exactly that line to plain text pinned to `502ba3e` and notes the re-approval in the specs README. The "already fixed" claim holds (on a branch, not yet merged; the wording says "on branch", which is accurate). |
| 6 | Unsourced console claims | CLEAN. New paragraph (lines 8-10) and the E5 note mark them as not kept in any file; the absence of an E5 run entry is stated as confirmed from `~/.specter-run`, which I confirmed (five run ids for the window). |
| 7 | E3 denied command | CLEAN. Quoted as logged; "work root, wider than the task tree" is accurate. |
| 8 | First-call order for E2 t2 / E3 | CLEAN. E2 t2's only Bash is `gates.py`, E3's first is `spotless:apply`; Read counts 2 and 3 match the `tools` events. |
| 9 | E4 `ok` caveat | CLEAN apart from the nit below. |
| 10 | 7:18 vs 7m20s | CLEAN. Sentence added. |
| 11 | E2 acceptance | CLEAN. Paragraph under the table says "Match: yes" is tier and human only. |

New claim, "E4's in-box G3 failure was `OrderControllerIT.should_return422_when_currencyIsUnknown`, not the flaky test": CONFIRMED. Builder Bash 9 (`grep ERROR|FAIL target/build.log`) shows `OrderControllerIT.should_return422_when_currencyIsUnknown:79 » Servlet Request processing failed: UnknownCurrencyException: UNKNOWN_CURRENCY`, `Tests run: 13, Errors: 1`, BUILD FAILURE. The builder then edited `OrderController` (Bash 11: `@ExceptionHandler` returning a `ProblemDetail`), and its report line 7 says the same. So it is a real red from the builder's own change, fixed in the box, not the flaky test.

Nothing new is wrong in facts, rules (no `/Users/`, employer, emails, private names) or format. One nit:

- Minor (report, E4 row and `ok` caveat): "Bash 3 of 14", "Bash 4", "Bash 7" are zero-based indexes into the generator's Bash calls; "Bash 3 of 14" reads as the third call but is the fourth. Fix: add "(0-based)" once in the E4 row, or say "the 4th Bash call".

Result: CLEAN on all 11 items; one Minor nit above, not blocking.

Reviewed at: 5d7aec8
