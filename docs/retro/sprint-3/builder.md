# Builder lens
Sources: `docs/retro/sprint-3/inputs/retro3-inputs.md` (sections cited as "inputs §n"), `git log --since=2026-11-30T12:00:00Z` (317 commits, 150 conventional, 83 `fix`, 27 `test`-prefixed), `grep`/`wc` in this worktree.

## Went well
- Red-then-green is visible in commit order on the trust and hygiene PRs: `6356fb8 test ... red cases for glob Touches and bad hygiene (#311)` precedes `fada3ab fix ...`; `00d7523 test ... red cases for the ratchet verdict (#312)` precedes `6fd3db5 feat ...`; `869f7a4 test ... hygiene prompts name --specs (#322)` precedes `cda43b1 fix ... (#322)`. `git log --format='%h %s'`.
- The ratchet and hygiene pins did their job on a real run: R3 run 1 v110 task 8 builder raised `spec-kit.json` long_lines against its prompt, the ratchet refused and the run paused (inputs §4, §5). The cost was 1.03 USD and no PR, not a silent loosening.
- The code the Builder works in got smaller where it was split: `task.py` (843 lines at retro 2) became stations, `specter_run.py` is 450 (inputs §6; v110 tasks 1-7 and 12-14 done, #262).
- The Builder was given the tool it lacked: v140 task 1 (#319) feeds it the hygiene counts, and #323 fixed the `--specs .specs` path in the prompts that #319's round 2 review caught (#322 I-1).
- Escalation on a tooling limit was clean: R3 v130 task 3 builder stopped without a workaround when Edit was refused in the box (inputs §5, 12-03 10:26Z); it lost a round but did not hide the failure. v140 task 3 (#326) asks for `acceptEdits`.

## Went wrong
- Tests that never ran or passed vacuously, four times: #229 (unlisted section file never runs), #295 (ICMPv6 line passed vacuously), #318 (new cases sat in o15 and never ran until moved to o19), and the builder's tests missed #325's exponential regex (inputs §3, §5; ledger line 292). Root cause: red is shown for some cases only, and nothing counts the cases that executed.
- Host restart killed in-flight builder tests and the reviews and gates of #319 and #321 (12-03 ~15:22Z); #318 was committed as `wip ... untested` (inputs §5; `git log | grep -c '^wip'` = 1). Root cause: long local test runs with no checkpoint rc, so a kill leaves "no rc" and a full rerun.
- Builder-facing prompts carried a wrong premise: generator and planner prompts told the builder to run `hygiene.py` without `--specs .specs` (#322 I-1, fixed #323), found by a reviewer, not by the author or a test. Root cause: no test asserted the prompt text against the real command until #322.
- Parallel builders collided twice: shared scratch name `pr-body.md` replaced #207's body on 11-30, and #269/#270 restyled the same four SVGs on 12-02 (inputs §5, #179 comment 5, #259). Root cause: the briefs scoped by consumer, not by a disjoint file list; rule 5 never reached `kit/playbooks/parallel.md` (`grep -c -i 'rebase\|delete-branch'` = 0, inputs §1).
- Builder output format errors cost review rounds: PR #194 wrapped `### Gates` in a code fence, so provenance FAILed (#179 comment 4); #230 rebase dropped main's CHANGELOG entry; #243 wrote the tier label so the check always passed (inputs §3). Root cause: the formats are enforced late (at merge or review) rather than at the Builder's own gate.
- Builder breached its own prompt: edited `.specs/spec-kit.json` when hygiene was red (R3 v110 8; also R3 probe v110 7, 12-02 `.pyc` trust halts, #280/#282). Root cause: the prompt said "don't", but the Builder had no way to see the hygiene count it was over (fixed late by #319).
- No Builder retro notes: 0 of 78 PR bodies have `### Retro notes` and `grep -i retro orchestrator/prompts/*` is empty (inputs §7). Root cause: the four prompts never ask.

## Improve
- Per-case execution counter in selftest sections (each section declares its case ids, the run fails if one did not run); would have caught #229, #295, #318. Ledger line 292 already proposes it, no issue yet.
- Add `--changed` (or a section filter) to `tests/gates.sh` so a builder iterating on one station runs that section only; `--only G3` exists but G6's o4 alone is about 12 min on the host (#322 note, inputs §6).
- Prompts under test: one case that greps each `orchestrator/prompts/*.md` for every command it tells the builder to run and executes it with `--help` or dry-run, so #322-style premises fail in G6.
- Ask for `### Retro notes` in the generator prompt (S), so the board gets the Builder's own view.

## Proposed actions
1. Selftest case counter (sections declare ids; missing = fail) | four tests that never ran or passed vacuously this sprint (#229, #295, #318, #325 regex); reviewers, not tests, found them | next sprint zero PRs with a "test did not run / vacuous" finding, and a deliberately unlisted section fails G6 | M
2. Move rule 5 and "a brief names disjoint files, one scratch file per PR" into `kit/playbooks/parallel.md`, and add the same sentence to the builder-dispatch brief | two collisions (11-30, 12-02) plus a dropped CHANGELOG on rebase (#230); `grep -c rebase kit/playbooks/parallel.md` = 0 | `grep` hits, and zero collision incidents in sprint 4 | S
3. Split the five over-budget functions that already carry `shortcut:` markers (ready.check_review, ready.main, install.install first, #203) and drop their pins | the Builder editing these gets hygiene FAILs or raises pins; 4 of 6 `functions` pins are #203 or deferred task 19 (`ready.py:145`, `:295`, `install.py:384`, `spec_lint.py:633`, `tiers.py:572`) | `spec-kit.json` `functions` list shrinks 6 to 2 and hygiene stays rc=0 | M

## Refactor verdict
**Needed, but targeted: not a whole-codebase pass.** The orchestrator side is healthy after the stations split (largest file `specter_run.py` 450, `board_view.py` 423, both just over the 400 budget and pinned). The debt sits in the kit scripts and in test text.

Top 3, ranked by what a Builder trips on:
1. `kit/scripts/spec_lint.py` (977 lines, budget 500) and `kit/scripts/tiers.py` (795) with their over-80 functions `lint_all` (96 lines, `spec_lint.py:633`) and `evidence` (149 lines, `tiers.py:572`); v110 task 19 (#191) is deferred. Evidence: `wc -l`, pins in `.specs/spec-kit.json`, shortcut markers. Effort L (split per concern: parse, rules, report; characterise first).
2. `ready.check_review` (106 lines, `ready.py:145`), `ready.main` (114, `ready.py:295`) and `install.install` (137, `install.py:384`) via #203; `ready.py` is the merge gate and has had the most reviewer-found bugs (#209, #211, #217, #218). Effort M.
3. Long lines in tests: 644 lines over 160 chars in 57 files, 52 in `orchestrator/tests/sections/publish.sh`, 28 `review.sh`, 26 `line.sh`. Builders wrap them (`a3a0a19 test ... wrap two hygiene test lines under 160`) and the ratchet blocks a raise, so each test edit costs wrap churn. Effort M, mechanical; do it only as files are touched (ratchet already forces that), not as a sweep.

Not needed: more file splits under budget, and G6 section rewrites except the prompt-only asserts that build three-round fixtures (#322 N-6), which belong to action 1's follow-up. Evidence gap: per-section G6 timings are not logged (inputs §6); add a timing line to `gates.sh` before deciding any speed refactor.

## Missed by the draft
- The draft (ledger lines 290-300) has the vacuous-test item (292), rule 5/parallel (297) and the refactor signals (300). It does not state that Builder retro notes are structurally impossible (prompts never ask; 0 of 78 PRs) and that "Builder breached its prompt" (`spec-kit.json`) was twice a missing-input problem, not disobedience. It also has no per-section G6 timing gap and no note that 4 of 6 function pins already name their own fixing issue (#203, #191) yet stayed open all sprint.
