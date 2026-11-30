# Inspector lens

Judges: review. What was caught and at which pass, what was missed, whether evidence and gate provenance were checkable,
whether the tier matched the risk, and how the factory's own Inspector did.
Data: 13 review files in `sprint-2/inputs/review-*.md`, the 16 merged PR bodies (`gh pr view`), `git diff` between
reviewed and merged SHAs, and the journals in `~/.specter-run/journal/`.

## Went well

1. **Reviews found real defects in every code PR before it merged, and proved them.** #125 mutation B (`todo()` returns "")
   left o8 green, so o8 tested nothing (`review-125.md:23-30`). #145's new selftest section 30 was run red against the old
   script and 6 mutants, 6 of 7 red (`review-134.md`, "Does section 30 fail on old code?"). #135's probe showed a forged
   usage line was accepted before the fix and `{}` after (`review-135.md`, re-review "Runs"). #153 Important 1: a red code
   gate could be briefed "edit the spec" from worker-controlled text (`review-rv.md:16`, `orchestrator/escalation.py:76`).
2. **Gate provenance became checkable.** Before rule 6, 12 of 16 PRs named no SHA (`ledger.md:134`). After #138, all 12 PR
   bodies name a "re-run by the controller at <sha>" and that sha equals the merged head (`gh pr view <n> --json headRefOid`
   against the body, PRs 139, 140, 143, 145, 146, 148, 149, 151, 152, 153, 155, 156).
3. **Re-reviews were scoped and caught regressions that fixes introduced.** #125 re-review: "two containment halts moved from
   tripwire to unexpected state" was new in the fix commit (`review-125.md:172`). #135's re-review re-probed the forgery,
   the 33 MB stream and 50k tool names against a git-archive copy of f04fea8 (`review-135.md:133-150`).
4. **Report reviews recomputed from the journals, so wrong claims died before they became evidence.** Run 1 review: "E4 red
   on base is wrong" and "E2 t1 G1 red then green is wrong" (`review-r1-run1.md:23,25`). Run 2 review: the "flaky #150
   recurred twice" claim was the Builder's own leaked row (`review-r1-run2.md:26`). Run 3 review: the jqwik banner reaches
   `pr.md` in all five runs, not in two (`review-r1-run3.md:43`), the real finding of the sprint about injected text.
5. **Tier matched risk on code.** #148, #149 and #153 (escalation, journal, evidence text) got the deep tier and each
   yielded Important findings (6, 2 and 4). Docs went to the standard tier and were still productive (4 to 6 Important per
   report). #123 recorded the cost of the opposite choice: rounds 0 and 1 on standard each missed a critical (`ledger.md:105`).

## Went wrong

1. **12 of 13 reviews were FIX on first pass; only `review-e4.md` was CLEAN.** Run reports needed 6, 5 and 4 Important
   findings (`review-r1-run1.md`, `-run2.md`, `-run3.md`), and the classes repeat: wrong cause, Bash numbering basis,
   rounded totals, the unmet-acceptance note. Run 3 regressed on what run 2's review had fixed: "Run 2's merged report had
   this right; run 3 regressed" (`review-r1-run3.md:31`), and the "Match is tier and human only" note was dropped (`:34`).
   Root cause: the author of each report starts from the journals, not from the previous report's review findings.
   The controller also relayed unreviewed run summaries to Nikos twice, both wrong in details (`retro2-notes.md`, last two bullets).
2. **Rule 6 ("merge only when head equals the reviewed and gate SHAs", `ledger.md:49`) held for 5 of 12 PRs.** Head equals the
   reviewed SHA only in 145, 146, 151, 153, 155. #149's head 1114772 has the tree of reviewed f04fea8 (`git diff --quiet`
   rc 0). Six had a head the reviewer never saw: 139, 143, 148, 152 (a merge of main), and 140 (`df5dac2`) and 156
   (`7d6a74a`), which carry text edits after a CLEAN review. #138's body says "Reviewed at 2cdbbb5" while its review file
   ends at 86a1c0c with 3 Minor open (`review-retro2.md:85,113`), and 2cdbbb5 changed `ledger.md` by 5 lines
   (`git diff --stat 86a1c0c 2cdbbb5`). Root cause: the rule has no carve-out for a merge of main and no check; the SHAs are self-reported prose.
   #139's re-review ended with an open Important (`review-explainer2.md:134`); it was resolved by merging main, never re-reviewed.
3. **E4's spec defect passed three checkpoints and cost a whole run.** The approved spec cited the file its task moves. The
   #134 pre-flight called E4 "ready" (`r1-preflight-report.md:30`). Its review "seeded all five specs ... `--cites` 0 FAIL of
   30" (`review-134.md`, "E3 spec and PR text") and found nothing. Only G5 in run 1 caught it: $3.33, 21 min, 3 gate cycles.
   Root cause: `spec_lint --cites` checks that a citation resolves today, not that the task invalidates it, and the reviewer's probe reused the same lint.
4. **The factory's Inspector reviewed blind on a growing share of dispatches, and R1 still passed.** `withheld` events: 2 in
   run 2 (journals `20261130T105312-80460`, `T105542-82251`) and 4 in run 3 (`T111930-3323` twice, `T113144-15581`,
   `T113418-18349`), i.e. 4 of 6 Builder reports in run 3 (`review-r1-run3.md:39`). E3's `- Proposed lesson:` bullet went
   unchecked in runs 2 and 3, and run 3's double dash got through. #153 had just made the Inspector's input the Builder
   report (PR 153), so this defect hollowed that fix. Root cause: `scan_text.py` fails closed on `AI agent`, which the jqwik banner triggers (#154), and R1's four criteria (`design.md:290`) do not count Inspector coverage.
5. **The Inspector's advisories do not change anything, and its red evidence is read, not run.** The `done.md` advisory
   appears in 4 of 5 runs and has been open since the trial (`review-r1-run3.md:59`). Red-first happened only in E4, and
   `goals.md:26` (E2) and `:43` (E4) were not met, yet "Match: yes" overstated it in all three reports (`review-r1-run1.md:45`, `review-r1-run2.md:38`,
   `review-r1-run3.md:34`). The pass-list red check is judged from the diff (`review-trial.md:33`).
   Root cause: no advisory has an owner or a retire rule, and nothing makes the Inspector execute the new test on base.
6. **#126 merged on the controller's own read.** Its Review section is "I read the diff myself", and it admits the CSP-hash
   and idle assertions "were never seen red" (PR 126 body). It changed `board_model.py` and `board_view.py` and
   `orchestrator/selftest.sh`. Root cause: no risk rule says which orchestrator changes need an independent reviewer; "board only renders" was judged ad hoc.

## Improve

- A script that reads the PR body's "Reviewed at" and "re-run at" SHAs and compares them with `headRefOid`, printing the
  commits between them. Evidence: 6 of 12 mismatches above were found by hand.
- A carve-out in rule 6: a merge of main with an empty `git range-diff` of the branch's own commits needs no re-review; any other commit after a review needs a scoped one (140 and 156 would have needed one).
- An Inspector-coverage line in every run report, computed from the journal (`withheld` count, reviews with a report), and a criterion "0 withheld or each one explained", added to `design.md:290`.
- A `.specs/kit` pre-flight check for "a task's design moves or deletes a file that a requirement cites" (E4); the review of the pre-flight should demand a case that goes red, since a green lint cannot show it.
- A retire rule for advisories: one that repeats in 3 runs becomes a task or a pass-list exemption (`done.md`).
- The run-report brief carries the previous run's review findings as a checklist, and an author-side script recomputes totals, counts and the 0/1 basis from the journals, which is what every report reviewer did by hand.

## Proposed actions

1. **Provenance check plus a rule 6 carve-out** | 6 of 12 PRs had a head the reviewer never saw, and #138's "Reviewed at" names a SHA its review file does not (`gh pr view` heads vs bodies, `review-retro2.md:85`) | the next sprint's merged PRs all show head == reviewed, or an empty range-diff stated in the body, and the script exits non-zero otherwise | S
2. **Make Inspector coverage a run criterion, and fix #154** | `withheld` went from 2 to 4 of 6 reports across runs 2 and 3, E3's lesson bullet was unchecked twice, and both runs passed (journals above, `design.md:290`) | the next full run has 0 `withheld` events, the E3 bullet is checked in `review-0.report.md`, and a run with any withheld event cannot be called "clean" | M
3. **Seed each run report from the last review, with a recompute script** | run reports needed 6, 5, 4 Important findings and run 3 repeated run 2's cause error and dropped its acceptance note (`review-r1-run3.md:31,34`) | the next run report's first review has at most 1 Important and no repeated class | S

## Missed by the draft

The draft (`ledger.md:150-190`) has nothing on these, all found above:
- Review yield: 12 of 13 first passes were FIX, and run reports repeat error classes across runs (failure 1).
- Rule 6 compliance: 6 of 12 PRs merged on a head the reviewer never saw, and #138's own body names the wrong reviewed SHA (failure 2). The draft only has "rule 6 applied by hand".
- That the review of the #134 pre-flight passed E4. Pain 6 blames the fake generator; the review's `--cites` probe had the same blind spot (failure 3).
- The Inspector blind on 2, then 4 of 6 dispatches, while R1 passed, and the recurring `done.md` advisory (failures 4 and 5). The draft's "Escalations" row and "went well" items do not mention Inspector coverage.
- #126 merged on a self-review with assertions never seen red (failure 6).
- The jqwik banner in every `pr.md` (found by the run 3 review), a prompt-injection string a human or the next agent reads.
