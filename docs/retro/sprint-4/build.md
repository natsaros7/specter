# Build lens

Scope: implementing. What slowed it down, the health of the code it worked in, whether TDD really happened, whether the
factory's Builder had the tools it needed. Two builders are in play: the Sonnet "generator agent" the session spawned for
the v150 and v151 task PRs, and the factory's own Haiku Builder in R3 run 2 (three tasks). The evidence for the second is
thin and is marked as such.

## Went well
- Code tasks in v150 were test first, with the red run quoted in the PR body. #357 "Red before: section 37 failed with rc=2,
  can't open file .../org_check.py"; #360 "o21 red before (`no attribute 'rung'`), green after"; #367 "o9 red before the fix
  and green after"; #373 "Red before the install.py change (rc 1 each): sections 2 and 6, 7 and 8, 15 and 15c, new 15g".
  Each code commit carries its test in the same diff: `c70dbf2` adds `tests/sections/org.sh` (48 lines), `90a30fc` adds
  `escalate.sh`, `f5853e2` adds 11 lines to `upgrade.sh`, `8e41df8` adds a line to `escalate.sh`.
- Fix waves were tested too, not only patched: `6112009` grew `tests/sections/org.sh` by 58 lines and, per #357, replaced a
  vacuous test (review round 1 blocker) with a real alias row plus a positive case.
- Throughput: 26 PRs, median 17.5 min from open to merge, v150 (16 task PRs) in 2 h 51 min wall
  (`retro4-inputs.md` section 2, from PR timestamps).
- The Haiku Builder held the hygiene counts on a wide refactor, the task where run 1's Sonnet failed: journal
  `20261204T125711-22914` has `ratchet verdict ok` at 13:12:15, 13:21:22 and 13:32:17; report "What v150 changed" row 1.
  Haiku builders cost 0.90 USD of 7.66 (report, "Cost per dispatch").
- The 38-file runner rename (`2cc1307`, "builder" and "inspector" with warned aliases for the old keys) landed with 246
  insertions against 176 deletions and G6 green, because the old names stayed accepted as aliases instead of a flag-day
  change (`git show 2cc1307` body).

## Went wrong
- **`Edit` refusals under `acceptEdits` cost the Builder its tests (#307, reproduced a second time).** Denied `Edit` calls on
  `tests/sections/*.sh` appear in task 1 round 1, task 2 rounds 0 and 1, task 4 round 0 (report finding 9); task 2's builder
  never wrote section 29b and task 4 "lost the G6 test the same way". Root cause: #313's probe could not reproduce the
  refusal (`orchestrator/README.md:192-194`), so the issue was left with the `Bash` workaround in the prompt, which a
  Haiku builder does not reliably take. A Builder that cannot edit a test file cannot do test first.
- **The Builder did not stop when the spec disagreed with shipped code (task v100 3).** It edited `gates.py` `evidence()`,
  wrote in its report that "the old assertion is out of date", left G6 o11 red and dropped the file's exec bit; the
  Planner repeated it (report finding 1, #395). Journal `20261204T134342-67082`: three gate runs, `rc=1` at 13:50:45,
  13:54:01, 14:00:08, 4 dispatches, 1.48 USD, no PR. Root cause: `orchestrator/prompts/builder.md` tells it to stop only
  "where the spec is silent" and where a steering file conflicts; a spec that contradicts code or a pinning test is
  covered by neither line.
- **A round that changed nothing still paid for a full gate run and an Opus review.** Task 1 round 1: the Haiku builder was
  "BLOCKED on file-write permission" and changed nothing (report finding 9); journal `20261204T125711-22914` shows the
  builder at 13:19:38 to 13:21:19 (0.07 USD), a gate run to 13:26:42 (5 min 20 s), then an Opus review 13:26:46 to
  13:28:39 (1.15 USD) that returned the same blocker. Root cause: the loop gates on whatever is in the worktree and does
  not check for an empty diff or a BLOCKED report first. The report names the no-op as a caveat on the ratchet counts, not
  as a cost.
- **The Builder's own gate evidence is red in the box (#396).** `fatal: not a git repository: .../.git/worktrees/task`
  makes G3 fail inside the container (report finding 2); the Inspector blocked on it in #9 advisory 2. Root cause: the
  worktree's git dir is not mounted. The Builder cannot show green for the gate the orchestrator then runs outside.
- **Prose written from the design, not from the code, made 9 of the v150 review blockers.** Docs stated planned behaviour as
  current: #366 4 blockers (the Build-manager ladder drawn as current), #374 3 (Sonnet builder, installer wiring,
  merge-at-bar "in the kit"), #386 1, #388 1 (`retro4-inputs.md` section 2). In 4 task PRs the session made the round-1
  fix by hand rather than send it back to the builder: #364, #365, #366, #375 (PR bodies, "the round-1 fix was made by
  hand"), and #374's two fix waves. Root cause: the builder is briefed with the end-state design, and a fix round needs
  a dispatch the session found cheaper to skip.
- **Parallel tasks broke each other on shared code, and cites went stale.** Task 8 (`90a30fc`, rung line) and task 6
  (`2cc1307`, builder runners) both changed the brief path; once both landed the fallback brief lost the rung line
  (`8e41df8`, #367, "o9 red before the fix"). Three commits only re-point citations that a neighbouring task shifted:
  `6d6648b`, `f29cdac`, `a3547c9`. Root cause: no test exercised the combined state until both were on the integration
  branch, and spec cites are line-number based.

## Improve
- Make the prompt line cover contradiction: the builder prompt stops with `decision` when the spec contradicts shipped
  code or a test that pins it (this is #395; the evidence is the 4-dispatch loop above).
- Gate the round before the gate run: if the builder's diff is empty or its report says BLOCKED, skip the gate and the
  review and escalate at once. Evidence: 5 min 20 s plus 1.15 USD spent on the no-op round.
- Run the integration branch's G3 and G6 after each task merge, not only at the story PR. Evidence: #367 was found by a
  review, not by a gate, after two tasks merged.
- Ask for `### Retro notes` in the builder prompt and check it: `grep -n 'Retro notes' orchestrator/prompts/builder.md`
  finds nothing, and 0 of 26 PR bodies have the block, although Working rule 9 requires it (`retro4-inputs.md` section 2).
- Builders of docs tasks get the code state to cite, not only the design: the 9 "planned stated as current" blockers.
- For red-first, record the red run in the report block the PR copies. The `### Behaviour` block asks for "Proof: tests by
  name" only (`orchestrator/prompts/builder.md`), so a factory PR cannot show red before green the way #357 does.

## Proposed actions
1. Settle `Edit` refusals under `acceptEdits` for the box, then make the Builder fail loud on the first one | #307 hit 4 builder dispatches in run 2 (report finding 9) and cost task 2 its test, task 4 its G6 test | run 3: zero `permission_denials` for `Edit` in the builder `stdout` files and every pass-list test item written | M
2. Add a pre-gate check for an empty diff or a BLOCKED report, and the contradiction stop in the builder prompt (#395) | task 1 round 1 spent 5 min 20 s plus 1.15 USD on a no-op; task 2 spent 4 dispatches and 1.48 USD on a spec-versus-code conflict | a fake-builder case in G6 that reports BLOCKED and ends in escalation with no gate run; a fake conflict case ending in `decision` | S
3. Mount the worktree git dir in the box so the Builder's gate output is trustworthy (#396) | the Builder's G3 is red for an environment reason, and the Inspector blocked on it in #9 | run 3 builder gate output matches the orchestrator's gate run for the same head | S

## Not on the record
- Round 1 of task 1 in run 2 was a pure no-op that still cost a full gate run and an Opus review (13:19:38 to 13:28:39, about
  9 minutes and 1.22 USD, journal `20261204T125711-22914`). The report counts it only as a caveat on the ratchet verdicts.
- No factory PR in this sprint shows a red-before-green run. The red evidence in #357, #360, #367 and #373 came from the
  Sonnet agents the session spawned. R3 run 2's one delivered PR (#8) was a refactor with "Proof: G3 and a byte-equality
  check"; the other two tasks never got far enough to show whether the Haiku Builder writes a failing test first. So "the
  factory's Builder does TDD" is untested, not shown.
- All the sprint's code tasks (org_check, runner rename, rung line, installer) were built by the session's agents, not the
  factory Builder. The only direct evidence of the factory Builder's tool gaps is three tasks in one run.
