# Architect lens

Scope: Briefs and specs, ambiguity rework, scope growth, late decisions, task sizing, and whether designs anticipated what reviews found. Evidence is from `docs/retro/sprint-3/inputs/retro3-inputs.md` (cited as "inputs §n"), git, and the v110/v140 specs.

## Went well
- v140 spec is tight and run-driven: 5 tasks, each with a test-first G6 section, REQ id and named decision (a/b), written from one run's findings. `.specs/features/v140-run1-fixes/tasks.md:14-29`; decision (a) vs (b) tradeoff table at `design.md:74-76`.
- Cutting scope early worked: v110 was cut at task 14 with D3 (tasks 15-23 deferred) instead of grinding 23 tasks. Commits `475c081`, `412fe7c`, PR #213; inputs §1 (10 of 23 ticked).
- Designs that anticipated failure modes held in real runs: every R2 and R3 escalation was raised, none missed (inputs §4: "0 missed escalations"); R3 run 1 v110 8 and v130 4 were caught by guards designed beforehand (ratchet, trust path).
- The task.py split into stations (#262) landed as a pure move with a module map written first (`e8689c9`): task.py is 119 lines now vs 843 at retro 2 (inputs §6).
- Hard-to-see defects were pushed into spec review, not runtime: #296 (slice 3 design) took 6 rounds with 4 blockers before any code (inputs §3); that is the cheap place to pay.

## Went wrong
- The v110 spec was dispatched into 18 task issues before it settled, then renumbered 18 to 21 to 23; the review needed 5 rounds, each of rounds 3-5 found one thing the previous fix introduced. Root cause: issues were created ahead of spec approval. Evidence: #179 comments 1-2 (inputs §2); spec commits `9a93a4b`..`81030e1` (9 commits for one spec).
- A 23-task quality pass was sized as one feature and then cut to 14 (D3). Root cause: no sizing limit on a feature's task count; task ids like `20a/b/c` did not even parse (`specter_run.TASK` is `(\d+)\b`). Evidence: #179 comment 2, `d727b7f`.
- The reviewer-verdict reader was specified as "parse the table", with no grammar, and was then hardened one bug at a time. 11 commits on main mention verdict or decorated rows (`git log --format=%s | grep -ci 'verdict\|decorated'`) after bugs #209, #211, #218 (inputs §5), each closed by a point fix. Root cause: the design never stated the input grammar or that the parser fails closed; review discovered each variant in turn. See `orchestrator/review.py:19-36`.
- R3 run 1 found three design gaps the v090/v110 designs did not anticipate: builder edits `spec-kit.json` against its prompt (v110 8, $1.03, no PR), box permission mode (#307, a lost fix round), and generic escalation text for guarded tasks. Root cause: specs treated the ratchet and the box's permission mode as invariants without a probe; the v140 task 3 starts with a live probe only now. Evidence: inputs §4 findings 1, 3, 5; `v140 tasks.md:26-28`.
- Specs carried unverified premises: #322 I-1 (prompts tell the builder to run `hygiene.py` without `--specs .specs`) was written into v140 task 1 and caught only by the round 2 review of #319; #178 stayed open because the "named for the stations" clause was missing (found in #301 review). Root cause: no premise check against code at spec time (rule 14 has no evidence of being applied). Evidence: inputs §5 last row.
- Findings keep being deferred to named shortcuts: ready.check_review (106 lines) and ready.main (114 lines) were "missed by the v110 audit", still pinned over the 80-line limit; 6 function pins, 6 file pins, 644 long lines (inputs §6; `kit/scripts/ready.py:145,295`). Root cause: v110 audit scoped by review pass, not by the hygiene metrics the same sprint introduced.

## Improve
- Rule: create task issues only after spec approval (the review verdict is clean); renumber cost was real. Evidence: #179 comment 1.
- Spec_lint check for task ids that do not match `(\d+)\b` and for a wrapped table row (a non-blank non-`|` line between rows), both costing review rounds. Evidence: #179 comments 2-3.
- Design template gets a mandatory "Input grammar and failure mode" line for every parser of agent or reviewer output. Evidence: the verdict-reader fix chain above.
- Design template gets a "Premises checked in code" list with a file:line each; reviewer checks it. Evidence: #322 I-1.
- A feature with more than ~12 tasks is split into waves at spec time, before issues are filed. Evidence: v110 23 to 14.

## Proposed actions
1. Add "Premises checked in code (file:line)" and "Input grammar, fail-closed" sections to the design template and spec_lint (warn when absent) | #322 I-1, 11 verdict commits, v110 5 review rounds | next two specs go to review with 0 premise findings and at most 2 rounds | M
2. Gate task-issue creation on a clean spec review, and cap a feature at 12 tasks (wave split beyond that) | v110 renumbering 18 to 21 to 23 and the cut to 14 (#179, `475c081`) | no renumber in the next spec; issue count equals final task count | S
3. Schedule the two over-length ready.py functions and the five pinned `shortcut:` splits (#203, #191) as one explicit wave before run 2 adds more cases to them | `ready.py:145,295`, inputs §6 pins | `hygiene.py` function pins from 6 to 0 for ready; ready.py fix-commit count drops (11 commits this sprint) | M

## Refactor verdict
Needed, but narrow: not another whole-codebase pass. Evidence the line is healthy: task.py 843 to 119 lines, hygiene rc=0, 0 FAIL. The remaining churn clusters in a few modules, not everywhere (commits since 11-30: platform_gh.py 11, ready.py 11, specter_run.py 13, spec_lint.py 7).

Top 3:
1. Split `ready.check_review` and `ready.main` (106 and 114 lines) and extract the verdict grammar into one parser shared with `orchestrator/review.py`; the same table is parsed in two places and 11 fix commits chased it. Evidence: `kit/scripts/ready.py:145,295`, `orchestrator/review.py:19-36`, #209/#211/#218. Effort M.
2. Split `spec_lint.py` (977 lines, `lint_all` pinned) and `tiers.py` (795, `evidence` pinned) along their rules; both are pinned over budget with the split deferred (tasks 19, #191). Every spec-lint candidate from the retro (wrapped table rows, task ids) lands in the same file. Evidence: inputs §6. Effort L.
3. Extract a single guarded-path and ratchet decision point from the trust halt (ratchet.py, escalation.py, task trust check): v140 tasks 2, 3 and 4 each patch a different escalation-kind branch for the same R3 run (#312, #313, #314). Evidence: `v140 tasks.md:22-28`, escalation.py 6 commits, ratchet.py 6 commits. Effort M.

## Missed by the draft
The draft's pain list has no spec-quality item at all; four of mine are absent:
- v110 spec churn: tasks issued before approval, 5 review rounds, renumbered 18 to 21 to 23, then cut to 14 (D3). The draft only notes the carried partial #110.
- Verdict-reader hardening chain (11 commits, #209/#211/#218): a design without an input grammar. Draft item 3 covers tests that never ran, not this.
- Unchecked premises in specs (#322 I-1, #178 clause missing): the draft cites #322 N-6 only as test cost.
- Fix-wave concentration: the same few modules (ready.py, platform_gh.py, specter_run.py, escalation/ratchet) absorb the fixes; v140 tasks 2/3/4 patch one trust-halt path three ways. The draft's refactor check lists size signals only, not churn.
