# Builder lens

Scope: the implementing. Two kinds of implementer are judged: the agents that built specter in this sprint (esc, journal, r1-fixes, r1-preflight), and the factory's Builder (the generator dispatch in the box). Paths without a prefix are in `docs/retro/sprint-2/inputs/` or the repo. Run ids are in `~/.specter-run/journal/`.

## Went well

- The factory's Builder used the shell in the box, which closes sprint 1's open question. Every non-doc task ran Maven or `gates.py` itself (R1 run 1 `docs/evals/2026-11-30-acme-r1-run1.md`, "Tool use inside the box"). In E4 it ran the new test red on base, then green, in all three runs: run 1 `generator-0.report.md:4`, run 2 Bash #3 then #7 (run `20261130T105542-82251`), run 3 Bash #4 then #6 (run `20261130T113418-18349`). Three journals agree.
- The Builder delivered with 0 fix rounds in 9 of 10 non-E5 tasks in runs 2 and 3 (r1-run2 report table; r1-run3 table). The one fix round (E1 run 3, 0.377 USD) was a valid Inspector blocker: test named `..._sizeIsFarAboveIt` where REQ-LST-02 names `..._sizeIsAboveIt` (`review-r1-run3.md`, "E1 blocker was valid"). The loop did what it is for.
- The Builder respected the trust layer and escalated honestly on a spec defect. `trust_check guarded: []` on every dispatch of all three runs. In run 1 E4 it left `requirements.md` and `spec-kit.json` alone, named both possible edits, and stopped (r1-run1 report, "E4: the escalation"). The factory's own Architect proposed the one-line fix.
- Test-first held where the author owned the tests. `r1-fixes-report.md:61`: each new o11/o5 case seen red first, plus a mutant with the old clause that fails the new case. `journal-report.md:36`: o10 extended first, seen red (the NAME=value secret in the journal). `review-135.md:120-121`: the reviewer confirmed o10 fails on the parent in a scratch copy. `review-144.md:5`: the new selftest lines fail on HEAD~1.
- Tests as a design tool. The AST raise-site check (o9) found 9 unmapped escalation reasons on its first run, before any review (`esc-report.md:9`). Probing the real CLI before coding settled the stream-json format (`journal-report.md:29`).

## Went wrong

- Tests written after the code were weak, and reviewers caught it, not the authors. In #125 the author wrote `task.py` before the tests and stashed to see red (`esc-report.md:10`). The review then found o8's board assertion passes with the feature removed (`review-125.md:23-28`, mutation B) and o9 samples only the `IfExp` body, so `ready.py exited 2` stays unmapped (`review-125.md:32-40`). In r1-fixes the label-only negative case went green on its first run, red shown only by a later mutation (`r1-fixes-report.md:62`). Cause: red-first is a habit, not a check, and nothing before review tests the test.
- The Builder is never asked to run its new test on the base, and nothing else does. `orchestrator/prompts/generator.md` has no instruction about a red run (grep for red/base/fail hits only lines 19 and 29). Result: red-on-base shown in 1 of 5 tasks per run (E4 only); E2 t1 never ran its new test before the fix (`generator-0.report.md`: "I did not run the test against the base code"; r1-run3 report). E2 t1's error-then-pass was a cleanup-SQL bug in the Builder's own test, 13 Bash calls partly spent chasing a leaked order (r1-run2 report, retro notes). #135's red step is still open after two PASS runs (`gh issue view 135`). Root cause: the Foreman step was deferred to "after R1" and R1 closed without it.
- A report-scanner false positive withheld honest Builder reports: 2 of 5 in run 2, 4 of 6 in run 3, including the E1 fix round (r1-run3 report, "Inspector inputs"; `review-r1-run3.md` finding 1). Every paraphrase of jqwik's console notice trips `AI agent` in `kit/scripts/scan_text.py`. Effect: the Inspector judged without the Builder's account and E3's double-dashed lesson bullet went unchecked in run 3 (`pr.md:2`). Root cause: `scan-agent-text.sh` has a jqwik exemption (#154) and `scan_text.py` does not; two scanners, one rule.
- Line-number citations into code broke G4 three times in one sprint. Run 1 E4's spec cited `CurrencyPolicy.java:9-19`, which the task moves (r1-run1 report, E4); `r1-preflight-report.md:101` (`design.md:163` now blank); `r1-fixes-report.md:49` (`task.py:333` blank after adding lines). `retro2-notes.md` records the same pattern for r1-fixes. Fix #151 covers E4 only. `.specs` still holds 102 `file:line` cites, 2 of them `task.py:<n>`, so the next edit to `task.py` can break G4 again. Root cause: specs cite by line and `spec_lint` accepts nothing else.
- The core files kept growing and the quality pass did not happen. `orchestrator/task.py` 684 to 843 lines (+159), `orchestrator/selftest.sh` 906 to 1161 (+255) between c610e2f and 0faeedc. 11 of the 18 code commits since 07:30 are `fix` (git log, `--no-merges`). #110 is still open, though sprint 1 scheduled it "after R1" (`docs/retro/ledger.md:146`). Root cause: R1 work went first and each fix round added code where the bug was.
- Slowness was mostly self-inflicted tooling. The orchestrator selftest takes 3-8 min per run (`esc-report.md:11`), a host run hit the 600 s cap with rc 124 (`journal-report.md:30`), and `review-144.md:3` left "full G6 green" unchecked after a timeout. The trial agent sat idle about 40 min on a background task whose notice never arrived (`trial-report.md:98`, `retro2-notes.md`). A Bash call without a timeout and a `run_in_background` wait were the causes; the memory rules already said to use Docker and foreground.

## Improve

- Make the Builder's red run a prompt line plus a Foreman check: the Builder reports `red: <command>, rc` and the Foreman reruns the new test on base in the gate container. The reviewer already pointed here (`review-135.md:42`, "the trusted red-then-green signal is the Foreman re-running the test on base").
- Reuse the jqwik exemption inside `scan_text.py`, or mask only the flagged line, and add the line as a `selftest.sh` fixture (`review-r1-run3.md`, finding 1).
- Give `spec_lint` a `path#Symbol` or sha-pinned cite form, and warn on any numeric cite into another feature's code (`r1-preflight-report.md:105`, `r1-fixes-report.md:51`). Also diff the cited files against the old sha before bumping a "Verified on" line (`r1-fixes-report.md:64`, which found a stale claim at `AGENTS.md:7-9`).
- Run a mutation of the new code (disable the feature, expect red) before a PR leaves the author. Both #125 selftest holes (I1, I2) would have failed it.
- Batch selftest edits and use `ORCH_SELFTEST_ONLY=<section>` per run (the knob exists, `review-135.md:144`); put the Bash timeout in the brief (`journal-report.md:30`).
- Start #110 with a size budget lint on `task.py` and `orchestrator/selftest.sh` (`docs/retro/ledger.md`, pain 6).

## Proposed actions

1. Foreman runs the Builder's new tests on the base commit and journals the rc; `generator.md` asks for a one-line `red:` in the report | red-on-base shown in 1 of 5 tasks in runs 2 and 3, E2 t1 never ran it, the prompt has no such line, #135's remaining part is still open | the next R1 run shows a recorded red rc for every task that adds a test, and "not shown" is gone from the tool-use table | M
2. Fix the scanner false positive and stop line cites into code | scan_text.py withheld 4 of 6 Builder reports in run 3 and E3's lesson bullet went unchecked; G4 went red from line cites 3 times (`r1-fixes-report.md:49`, `r1-preflight-report.md:101`, E4 spec) | 0 `withheld` events with a jqwik-only trigger across a full run, and a `task.py` edit leaves G4 green | S for the scanner, M for the cite form
3. Do the #110 quality pass before the next feature wave, starting with a size budget lint on `task.py` and `orchestrator/selftest.sh` | `task.py` +159 and `orchestrator/selftest.sh` +255 lines in one sprint, 11 of 18 code commits are `fix`, selftest runs of 3-8 min (`esc-report.md:11`) | `task.py` and `orchestrator/selftest.sh` stop growing past an agreed budget, a single-section selftest runs in under 2 min | L

## Missed by the draft

The ledger has no sprint 2 entry yet (`docs/retro/ledger.md:145-148` ends at "Carried into sprint 2"), so there is no draft to compare against. Items from my lens to check against the entry when it is written:

- The Foreman red-on-base step slipped past R1 (the carry-over said "after R1"), so the sprint's central proof is still the Builder's own choice.
- Tests written after code were weak twice in #125, and the author did not see it (`review-125.md` I1, I2).
- The scanner withheld honest Builder reports (6 across runs 2 and 3), and the E3 lesson-bullet defect passed because of it.
- Line cites into code broke G4 three times, and #151 fixed only E4.
- #110 is still open and `task.py` and the selftest grew again.
