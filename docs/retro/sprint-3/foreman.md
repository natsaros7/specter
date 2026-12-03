# Foreman lens
Operations: infra failures, wall time and cost, idle time, tracking hygiene, cleanup, diagnosability. Sources: `docs/retro/sprint-3/inputs/retro3-inputs.md` (cited "inputs §n"), `git worktree list`, `find ~/.specter-run -name __pycache__`. Ledger read last.

## Went well
- Factory runs got cheaper per ready PR and stayed inside budget: 1.83 USD (R2 run 1), 0.71 (run 2), 0.80 (run 3); R3 run 1 4.18 of a 15 cap. Journals re-summed to the reports (inputs §4).
- Infra faults failed closed and were diagnosable from the journal: `.pyc` trust-path escalations in R2 run 3 named the file and "no (infra)", fixed by #280/#282 (inputs §4); 0 missed escalations over 4 runs.
- Parallel guards held: reviewer cwd checkout mid-gate was caught by `gates.py` "tree changed during gates" and `ready.py` rejected the block (#259, 12-02 10:56Z, inputs §5).
- Provenance discipline: 75 of 78 PRs carry `reviewed at`, the 3 exceptions all predate #168 (inputs §1 rule 6); the one bypass (#288) produced `merge-at-bar.sh` within the day.
- Handoff survived a host restart (12-03 ~15:22Z) and a maintainer pause (~17:30Z): work resumed 21:04 to 21:25Z with #319, #323, #324 merged, from #76 and PR comments (inputs §5).

## Went wrong
- GraphQL budget exhausted twice (11-30 14:38Z after ~20 issues plus board moves; again 12-03, which is why this retro's own gh calls are limited). Root cause: `track.py`/issue creation burn ~5 GraphQL calls per issue and subagents share one token (#179 comment 1; ledger pain 5).
- Idle and lost wall time on infra, not code: the host restart killed builder tests and the reviews/gates of #319 and #321 ("killed by restart before output was read (no rc)"), #318 WIP committed untested, #319 open 7.4 h (inputs §3, §5). Root cause: long jobs run as children of an interactive session with no resume of a half-run gate.
- Overnight and waiver waits dominate open-to-merge tails: #257 10.9 h, #292 7.0 h, #309/#310 4.5 h each waiting on a waiver (inputs §3). Root cause: merge authority for trust-layer and mirror PRs sits with one human and no "waiting on maintainer" signal reaches the board.
- Retro 2 ops carry-overs not done and silent: #160 (operator steps leave no record), #135 prompt part, #150 flaky IT (inputs §1). Evidence of cost: R3 "review minutes: none recorded", human minutes in R2 are the maintainer's "about 10 mins" (inputs §4). Root cause: they are not on any plan row, so nothing pulls them.
- Wall time is unmeasured where it hurts: G6 per-section time not in any log (inputs §6: only "o4 about 12 min on the host"); R3 run 1 took 57m49s for 2 PRs plus 2 intended escalations with no per-task breakdown in the report. Root cause: journal records usage and events, not stage durations or gate durations.
- Stray state left behind: `~/.specter-run/__pycache__` exists (inputs, Gaps); worktree `/Users/nikolaos.atsaros/Developer/projects/specter/.claude/worktrees/agent-acb4d83ba4db0ff70` (branch spec/board-v2, d9779cd) is still registered in `git worktree list` while the main tree shows `.claude/` untracked. Root cause: no landing step removes agent worktrees and a bytecode writer outside the repo is not covered by the `PYTHONDONTWRITEBYTECODE` fix.

## Improve
- Journal gets `stage_start`/`stage_end` and gate-duration events so wall time per station and per G6 section is a query (evidence of gap: inputs §6 "NOT in the logs I could read").
- `track.py` gets a batch mode with cached labels and project fields and REST for writes, and exits non-zero before the limit rather than mid-batch (#193; ledger pain 5).
- A gate or review killed without an rc is recorded as "interrupted", and `ready.py` refuses it with that word instead of an empty block (#319/#321 comments, "no rc").
- Landing checklist step: `git worktree list` against open PRs, remove the merged ones (memory rule clean-up-worktrees; the registered `agent-acb4...` worktree shows it is not automatic).
- Board column "waiting on maintainer" fed by the PR's label, so the 4 to 11 h tails are visible and separable from build time (inputs §3).

## Proposed actions
1. Journal stage and gate timing, then a `report_table.py` column for wall time per task and per G6 section | wall time is unmeasured (inputs §6), R3 run 1's 57m49s and the 12 min o4 are anecdotes, and #281 cannot be judged without it | next run report shows per-station and per-section minutes from the journal with no hand work | M
2. `track.py` batch mode: cached labels/fields, REST writes, preflight of remaining GraphQL budget | the limit hit on 11-30 and 12-03 and blocks every subagent that shares the token (#179, ledger pain 5; #193) | a 20-issue file-and-board run uses under 20 GraphQL calls and a rate-limited session degrades to REST without a human noticing | S
3. Landing cleanup in code: a `track.py --audit` (or `merge-at-bar.sh`) step that lists registered worktrees whose branch is merged and any `__pycache__` outside the repo, failing the audit until removed | stale worktree `agent-acb4...` and `~/.specter-run/__pycache__` are live today; the memory rule exists in prose and did not hold | `git worktree list` shows only open-PR branches after a wave, audit rc=0 | S

## Missed by the draft
- Wall time and cost trend are not in the draft's numbers beyond totals: per-ready-PR cost 1.83 to 0.71 to 0.80 and the Opus/Sonnet split (2.43 vs 1.75 in R3 run 1) are in inputs §4; no draft item turns them into a cost signal, and wall time has no source at all (my action 1).
- Stale registered worktree `.claude/worktrees/agent-acb4d83ba4db0ff70` and `~/.specter-run/__pycache__` (cleanup, not in draft; draft pain 7 and 8 are about Colima and playbooks).
- Open-to-merge tails of 4 to 11 h from overnight and maintainer waivers (#257, #292, #309, #310), separate from the draft's "approval load" which is from retro 2.
- Operator-step record (#160) and #135 prompt part stay not-done in the draft's check table but carry no pain row or action; I rate them an ops diagnosability gap.
- Killed-without-rc gates after a restart as a distinct failure class (draft lists the restart under "durable handoff held" only).
