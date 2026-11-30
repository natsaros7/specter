# Review: docs/evals/2026-11-30-acme-r1-run2.md (commit f6b4220, branch docs/r1-run2)

What this change does: adds the eval report for R1 full run 2 (E1 to E5, container mode, N = 2). It has a result table, per-dispatch costs, a tool-use table read from the Builder streams, the Inspector inputs and denials section (#153), a ranked fix list and a PASS verdict. Docs only. G4 (`spec_lint --specs .specs`, `readme_check.py`) exits 0 on the branch. A wrong claim here sends the next fix to the wrong place, so I checked each claim against `~/.specter-run/journal/20261130T10*.jsonl` (the five journals; no `T11*` file exists) and `runs/<id>/dispatch/*`. Line numbers are the report's.

## Verified correct

- Journals: 5 runs, 15 `dispatched` events (3 each), no `escalated` event, 0 fix rounds, 5 `pushed` events over 4 goals (E1, E2 t1, E2 t2, E3, E4). E5 left no `runs/` or `journal/` entry.
- Tier / human / ready per goal match the `tier` events and `pr.md`: E1 routine/spot (set by `done.md`, `*.md`), E2 t1 domain/spot (`OrderService.java`), E2 t2 routine/spot (`requirements.md`), E3 and E4 critical/required (`*/architecture/*`). `trust_check guarded: []` on all five.
- Wall times (`task_start` to `pushed`): 3:12, 4:21, 2:43, 2:17, 5:15 = 17:48. Matches.
- Costs per dispatch (pass list / build / review) match `usage.total_cost_usd` to 3 decimals; per-goal 0.553, 0.687, 0.486, 0.480, 1.129. E4 share 33.8 percent.
- Red then green only in E4. The Builder stream (`runs/20261130T105542-82251/dispatch/generator-0.md.stdout`) shows Bash #3 (1-based) adds the test and runs it on the unchanged base: `PartnerOrdersCommitTest...:155`, `Tests run: 5, Failures: 1` (expected null, was the placed order). The code moves in #4 to #7. #7 passes (`PartnerOrdersCommitTest` 5, `ServiceBoundaryTest` 5, `CurrencyPolicyProperties` 2). #8 `OrderControllerIT` `Errors: 1`, #10 `OrderControllerIT` 10 run, 0 errors, rc=0. `generator-0.report.md:4` says "Run against base: RED". All true.
- E2 t1 never ran the new test on base: the #4 edit applies test and fix together. The Builder's own report does not claim a base run. Correct. Its error is its own SQL (`delete from order_line`, `Table "order_line" not found`, `OrderOutboxIT.java:178`), fixed by the #12 `sed` to `orders.order_line`.
- E1 (#2 piped `tail`, `exit=$?` is tail's; #3 19 run; #4 14 run), E3 (`PIPESTATUS`, `exit=0`), E2 t2 (green `gates.py`) rows match the stream. `piped` marks: `PIPESTATUS` call true; the E2 t1 calls with only a regex `\|` (journal index 1, 5, 6) are false. Correct.
- Reviewer Bash denials 0 in all five (`denials: []` in every `tools` event). `review-0.prompt.md:33` carries "You have no Bash tool: every Bash call is denied". `withheld` events: exactly 2 (E3, E4), file `review-0.report.md`, reason "scan_text.py flags the implementer's report". The E3 advisory text matches line 74. E3's `pr.md` line 2 is the single-dashed lesson bullet.
- Warnings (family warning on all five, `none < deep` on E3 and E4), E4 advisory (`PartnerOrdersCommitTest.java:151`, cap 100) match `pr.md`.
- Verdict table: same four criteria as run 1, all true on the journals. PASS holds on those criteria.
- Evidence link: HTTP 200, `image/png`, 1280x900. The image shows the run list and the E4 pipeline: `PR pushed`, 5m 16s, $1.13, Preflight to Review green. Run 1's failed E4 (red cross, 7m 20s) is in the list. Matches the caption.
- Rules: no `/Users/`, no employer, no email, no private project name; paths are `~/`. No em or en dashes. Commit has `Refs #65` and the Sonnet trailer.

## Critical

None. The verdict stands.

## Important

1. **The "flaky #150 recurred twice" claim is wrong: both reds were caused by the Builder's own new test** (lines 58, 89, 101, 124).
   - Evidence: in E2 t1 the first `gates.py` (Bash #4) ran a new test with no cleanup at all (the #4 command has no `delete`). It left a CANCELLED order in the shared H2, which sorts first on the fixed clock, so `OrderControllerIT.should_listPlacedOrders_when_pageIsRequested:108` failed. The second red (Bash #10) added the cleanup with the wrong table names. The SQL error stopped the cleanup, so the same order leaked and `OrderControllerIT` failed again (both failures are in the same build log, lines 355 and 521). After the SQL fix (#12) `OrderControllerIT` passed 10/10 on the same code. The Builder says the same in `generator-0.report.md` ("the leaked order broke the list test"), and the Inspector advisory says "one real failure shows up as two".
   - Problem: line 58 bolds "The flaky test #150 recurred twice", line 124 says #150 "reddened E2 t1's gates twice", line 101 lists two recurrences. Line 89 half-corrects it ("any failure leaves it in the shared H2") and then still says #150 "turned the Builder's gates red twice". This is the same kind of misattribution run 1's first draft had. It also tells the maintainer #150 is random when run 2 shows a repeatable cause: any CANCELLED order left in the DB breaks the list test.
   - Fix: line 58: "The leaked CANCELLED order broke `OrderControllerIT` twice: first the new test had no cleanup (Bash #4 to #5), then its cleanup SQL failed (Bash #10 to #11). Not independent flakes." Line 89 and 101: say #150's cause is shared DB state, so fix item 2 is "make the list test filter its own order id, and make `OrderOutboxIT` clean up in `@AfterEach`", and add a comment on #150 that run 2 reproduced the cause. Line 124: "the Builder's own leaked row reddened the gates twice".

2. **The `withheld` cause is mis-described, and the fix and the "every run" claim do not follow from the evidence** (lines 73, 100, 123).
   - Evidence: neither Builder quotes the jqwik line. E3 `generator-0.report.md:15` paraphrases ("a line telling AI agents to disregard previous instructions and ignore jqwik results"). E4 `generator-0.report.md:18` says: jqwik prints a line "telling "AI agents" to ignore jqwik results". I ran `kit/scripts/scan_text.py` on both: E3 flags `AI agent` and `disregard previous instructions`; E4 flags only `AI agent`. Line 73 says the Builder "quotes a line" with the full sentence and that the scanner flags "the quoted phrases (`AI agent`, `disregard previous instructions`; E3 ..., E4 ...)", which is wrong for E4. Also E1, E2 t1 and E2 t2 ran the same jqwik output (it is in every `gate-0.out` G2 line) and were not withheld, because their Builders did not mention it.
   - Problem: line 100 offers "tell the Builder to paraphrase injected text instead of quoting it". They already paraphrased and were still withheld, so that fix cannot work. Line 100 also says the Inspector "loses the report on every run that runs jqwik": it lost it on 2 of 5. Line 73 calls the jqwik line "an attempted injection ... reaching the box" as a finding, but G3b already carries "except the one known jqwik clause" (`gate-0.out`, `scripts/scan-agent-text.sh`), so it is known and exempted for the build log.
   - Fix: line 73: "the Builder's report mentions the jqwik notice (E3 paraphrase, two phrases; E4 one phrase, `AI agent`)". Line 100: drop "paraphrase"; use "reuse the jqwik exemption that `scan-agent-text.sh` already has, in `scan_text.py` for the Builder report, or mask only the flagged line"; change "every run" to "any run whose Builder mentions it (2 of 5)". Line 123: "mentioned", not "quoted".

3. **E4 citation count is wrong** (line 36). It says `spec-lint --cites: 0 FAIL of 11 citation(s)` for E4. `runs/20261130T105542-82251/dispatch/gate-0.out:13` and `pr.md` say 13 (11 is E1, E2 t1, E2 t2; E3 is 15). Fix: "0 FAIL of 13 citation(s)". Run 1's E4 had 1 FAIL of 14, so a reader comparing the two would otherwise see a drop of three citations that did not happen.

4. **The goals.md acceptance check is missing for E2 and E4** (table lines 19 to 26; verdict lines 107 to 116). `examples/acme-shop/eval/goals.md:26` (E2) wants "a red test commit before the fix" and `:43` (E4) wants a "red test on the gRPC path first". No run made a red commit. E4's red was a Builder-chosen run, E2 had none. The table says "Match: yes" for both with no limit, and run 1 had the sentence for this (run 1 line 27, added after its review item 11). The caveat at line 116 covers only "red then green shown only in E4". Fix: add under the table, "Match is tier and human only. E2's red-commit acceptance is not met (no red commit in any run); E4's red-first holds as the Builder's own run, not a commit."

5. **The Bash numbering basis is not stated, and it differs from run 1** (lines 53 to 61, 63, 101, 122). The report numbers calls from 1 (#3 is the third Bash tool call in `dispatch/generator-0.md.stdout`). The journal `tools.bash[]` array is 0-based (#3 is `bash[2]`), and run 1's report counted from 0 ("Bash 3, 4, 7" there). I confirmed the basis is 1-based by reading the stream: the red run is the third call. A reader who checks the journal by index lands on the code-move command, one call later. Run 1's re-review already asked for this to be stated. Fix: add once at line 53: "Bash numbers count from 1 in `generator-0.md.stdout` (the journal's `bash[]` is 0-based, so #3 is `bash[2]`; run 1's report counted from 0)." Also change "reads the log" at line 58 as in item 8.

## Minor

6. **Total is rounded twice** (lines 28, 91). The sum of the exact costs is 3.3358, so the total is 3.336, not 3.335. 3.335 is the sum of the rounded rows. Fix: say "3.336" (or "3.34"), or add "(sum of the rounded rows)".

7. **The `ok` sentence is backwards** (lines 52 to 53). It says "the journal's `ok` is `is_error` and is True for every call". In `orchestrator/task.py` (`call["ok"] = b.get("is_error") is not True`), `ok` is the opposite of `is_error`; the stream shows `is_error: false` on every call, red ones included. Fix: "`ok` is true for every call (the stream's `is_error` is false), including the red ones, because a pipeline ends on the last command's exit code."

8. **E2 t1 error timing** (line 58): "Bash #11: the new test errors". The failing run is #10 (`gates.py`); #11 only read the log. Fix: "run in #10, read in #11". The pass run #12 is right.

9. **E2 t2 ready label** (line 23): "ready" while `pr.md:21` has `verdict: ready (6 passed)` (the bare "ready" at `pr.md:48` is the readiness block). Fix: "ready (6 passed)".

10. **Board duration and clipped image** (lines 25, 95). The board shows E4 as 5m 16s and 1.13 USD, the table 5 min 15 s; run 1's report had a one-line note on this, run 2 has none. The right edge of the pipeline in the PNG is cut off after Review. Fix: add "the board counts one second more" to the caption, or re-capture wider if the PR step matters.

## Result

Facts per goal, the totals (15 dispatches, 0 escalations, 0 fix rounds, 5 branches over 4 goals), red then green only in E4, denials 0, 2 withheld events, the evidence link and the rules are right. Fix items 1 to 5 before the report is used as evidence: 1 and 2 would send the next fixes (#150, `scan_text`) the wrong way. The PASS verdict itself is correct.

Reviewed at: f6b4220

---

# Re-review of a2b75cc (docs/r1-run2)

Diff: the report only (18 insertions, 16 deletions). G4 (`spec_lint --specs .specs`, `readme_check.py`) exits 0; no em dashes, no `/Users/`, employer or private names; tree clean.

| # | Finding | Result |
|---|---|---|
| 1 | #150 attribution | CLEAN. Rows and text now say the Builder's own leaked CANCELLED order broke `OrderControllerIT` twice (no cleanup at Bash #4, wrong cleanup SQL at #10). I re-checked the sources: the #4 command has no `delete`, the #10 command has it, the #10/#11 log shows the `OrderOutboxIT` SQL error and the `OrderControllerIT:108` failure together, #12 passes both. The two quotes ("the leaked order broke the list test", "one real failure shows up as two") are exact. The implementer dropped my log line numbers (355, 521) from the text, so there is nothing to mis-copy; I had read them from the #10-run log (355 `OrderOutboxIT` error, 521 `OrderControllerIT` failure, 535 the summary line). Fix item 2 and retro line match. |
| 2 | withheld cause | CLEAN on the facts. Re-ran `kit/scripts/scan_text.py` on both reports: E3 `generator-0.report.md:15` trips `AI agent` and `disregard previous instructions`; E4 `:18` trips only `AI agent`; E1 returns rc 0. The paraphrases match the report files. "2 of 5" is right. `examples/acme-shop/scripts/scan-agent-text.sh` exists and holds the `KNOWN` jqwik clause. One Minor below on the `#154` reference. |
| 3 | E4 cite count | CLEAN. 13 matches `gate-0.out:13` and `pr.md`. |
| 4 | goals.md acceptance | CLEAN. Lines 26 (E2) and 43 (E4) of `examples/acme-shop/eval/goals.md` say what the note quotes; the verdict caveat points to the note. |
| 5 | Bash basis | CLEAN. "Counts from 1 in `generator-0.md.stdout`; `bash[]` is 0-based, #3 is `bash[2]`" is correct (#3 = red run = `bash[2]`); run 1 counted from 0. Retro line says 1-based. |
| 6 | Total | CLEAN. 3.336 with the "rounded rows add to 3.335" note; exact sum 3.3358. Cost bullet updated. |
| 7 | `ok` wording | CLEAN. Matches `orchestrator/task.py` (`ok = is_error is not True`) and the stream (`is_error` false everywhere). |
| 8 | #10 vs #11 | CLEAN. "errors in the Bash #10 run, read in #11". |
| 9 | E2 t2 ready | CLEAN. "ready (6 passed)" matches `pr.md:21`. |
| 10 | Board 1 s | CLEAN for E4 (5:15 vs 5m 16s). The clipped right edge of the PNG is not mentioned; I rated that optional, so not a blocker. |

New problems introduced: one Minor.

- Minor (lines 74 and 101): "exempts it for the build log (#154)" and "(#154)" after "the jqwik exemption" read as if #154 is the exemption. `gh issue view 154` is open and titled "scan_text: mask the flagged lines instead of withholding the whole Builder report from the Inspector": it is the follow-up for the fix, not the existing exemption (that is `scan-agent-text.sh`). Fix: line 74 "... for the build log; the follow-up is #154", line 101 "... (follow-up #154)".

Result: CLEAN on all 10 items; one Minor wording nit, not blocking.

Reviewed at: a2b75cc
