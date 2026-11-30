# Foreman lens

Checked at 2026-11-30 07:12Z (09:12 EET). Local time is Z+2. Sources: the three journals in `~/.specter-run/journal/`,
`docs/evals/2026-11-29-acme-orchestrator*.md`, `gh project item-list 6`, `gh issue view <n> --comments`, `git worktree list`,
`git branch -a`, `docker ps -a`.

## Went well
- **The one green run was cheap and fast, and the journal says so.** Journal `20261130T063739-90697`: 3 dispatches, 0 fix rounds,
  203 s from `task_start` to `pushed`. Dispatch time is 153 s (reviewer 24.6 s, generator 91.0 s, reviewer 37.5 s); gates took 37 s
  (`gate` event at 06:40:19 after the commit at 06:39:42). Cost from the `usage` events: 0.137 + 0.156 + 0.304 = **USD 0.598**.
- **Per-dispatch cost is in the journal now.** `usage` events (tokens, `total_cost_usd`) exist from #111 on. Run 2's eval report
  had to rebuild tokens and cost from four `<report>.stdout` files by hand (`docs/evals/2026-11-29-acme-orchestrator-run2.md`,
  "What to fix next" 4); the trial journal has them with no extra work.
- **Fail-fast on infra faults is in and the trial passed it.** Journal run 3 has a `preflight` event (`docker info`, rc 0) before the
  first `dispatch`. Run 2 took two paid rounds (generator-1, planner) to learn what gate-0 already said in 1 to 2 s.
- **Tracking labels and board columns agree today.** `gh project item-list 6` vs the issue labels: all 11 open items that carry a
  `status:` label sit in the matching column (#103, #100, #122, #125, #128, #130 In progress; #124 Waiting on Nikos; #110 Blocked).
  Closed work (#105, #107, #108, #115, #117, #120) is Done.
- **Clean-up is mostly done.** `docker ps -a` shows no leftover specter box or gate containers. `~/.specter-run/work/` holds only
  the escalated run 2 (1.9 MB), as designed; the green run's work dir is gone. After `git fetch --prune`, 7 remote branches remain.
  The container-runtime worktree is gone.

## Went wrong
- **70% of the real-agent spend went on runs that could not succeed.** Runs 1 and 2 cost 0.42 + 0.99 = USD 1.41 of 2.01 total
  (journal usage, run 2 report table), and neither reached a gate result. In run 2, gate-0 failed in 1 to 2 s on a Docker context
  error, yet the orchestrator paid for a no-op generator and an Opus planner (USD 0.421, the dearest dispatch) plus an empty
  commit; the report's own estimate of the waste is about USD 0.55. Root cause: infra faults were handled as code failures, and no
  fake-runtime run came before real tokens (ledger rule 1 covers the second half).
- **The journal cannot say what ran or what it cost beyond the orchestrator.** `grep -c -i 'container\|runtime\|model'` on the trial
  journal gives 0: no event records host or container mode, the runner model, or the box name. The board fills the gap with the
  *current* `config.json` (`orchestrator/board_model.py:64`, its own docstring: "not the one a past run used"), and the trial ran
  from `config.container.json`. The models happen to match today; they will not after the first config edit. Nothing records the
  spend outside `specter_run`: #103's three build rounds and four Opus review passes have no cost anywhere, so "cost per feature"
  cannot be computed. Root cause: the journal was designed around dispatches, not around the run's setup or the whole feature.
- **The sprint's critical path waited about 9 hours on a human merge, with no PR open.** Re-review "TRIAL-READY" is at 21:13Z on
  11-29 (#103 comment). The last commit is `441eb68` at 23:32 local; the next is evidence at 05:29 local; PR #123 was created at
  06:31:18Z and merged 14 s later (`gh pr view 123`). The trial started at 06:37, six minutes after the go. The branch was ready
  overnight and nobody could act on it, because the PR did not exist until Nikos said go. Root cause: PR creation was tied to the
  merge decision, so the waiting time was invisible on the board.
- **The pinned plan #76 was stale when it was last edited (07:06Z).** Its "In flight" table says the #103 trial is "running now"
  on branch `docs/container-trial`; the journal shows the run finished at 06:41Z and that branch exists nowhere (`git branch -a`).
  It lists neither #124/PR #126 (created 06:39Z), #125 (06:53Z) nor #128's explainer half, all open at that time. Root cause: the
  rewrite happens at landings, not at status changes (ledger pain 5 says "done: rewritten at each landing", which leaves this gap).
- **Two board states do not match their reasons.** #110 is `Blocked` on "#108, #103 (plus its trial run), #105 and #107" (comment
  18:57Z); #108, #105 and #107 are Done and #103 merged, and #110's body says "No new feature work starts before this pass". New
  feature work then started: #124 (06:39Z), #125 (06:53Z, in `../specter-wt-esc`, adds `orchestrator/escalation.py` and edits
  `task.py`, the file #110 plans to split). #100 is `In progress` with no comment since 19:23Z, and its last line says tasks 3
  onward wait "after R1 and the quality pass". #127 has no status at all on the board. Root cause: status is set by hand
  (ledger pain 4, #127), and a stale blocker is nobody's trigger.
- **Uncommitted work sits in a worktree.** `../specter-wt-esc` (branch `feat/escalation-brief`, HEAD at old main `c610e2f`) has 5
  modified files and an untracked `orchestrator/escalation.py`, with no commit and no push (`git status`). It also edits
  `board_view.py` and `selftest.sh`, which PR #126 already changes (`git diff --stat main...fix/board-refresh`), so a conflict is
  waiting. Root cause: parallel items touched the same board files with no ordering.

## Improve
- Put `runtime`, runner `model` and the box name in the `task_start` event (and `model` in `usage`), and make the board read them
  from the journal. Evidence: board_model.py:64 and the 0-match grep above.
- Add a `cost` line to every issue at close (journal total plus agent sessions), so the sprint has a cost per feature. Today only
  the USD 2.01 of shadow runs is known.
- Open the PR as soon as a branch is review-ready and label it `Waiting on Nikos`, so the wait shows on the board and in
  `gh pr list` (PR #123 vs #126: #126 was opened immediately, #123 was not).
- Delete merged local branches (`docs/v100-decision`, `feat/review-scaling`) and the three merged remote ones
  (`origin/docs/factory-design` #93, `origin/feat/review-scaling` #94, `origin/fix/orchestrator-pre-run2` #102) as part of the landing step.
- Track CPU-bound gate time: the full host selftest took 719 s (rereview3-103.md:88) against 36 s for the gates in the box. Say in
  the retro which one a fix round waits on.

## Proposed actions (at most 3, ranked)
1. **Journal records the run's setup, and the board reads it from there** | `grep` finds no runtime/model/box event in the trial
   journal; board_model.py:64 reads current config; run 2's cost and tokens were rebuilt by hand | after the next run, a reader can
   state mode, models and cost from the journal alone, and the board shows the right model after a config edit | S
2. **One `track` command that sets the label and the board column, and a #76 refresh and stale-blocker check at every status
   change** (extends #127) | #110 Blocked for a reason that no longer holds, #100 In progress while deferred, #127 with no status,
   #76 "running now" 25 min after the run ended | a status audit (`gh project item-list` vs labels vs #76's table) shows 0
   mismatches at the next retro | S
3. **Open the PR the moment a branch is review-ready, and start the next independent item while it waits** | 9 h gap between
   TRIAL-READY (21:13Z) and the merge, PR created 14 s before merge, no commits between 23:32 and 05:29 local | the wait time
   shows on the board as `Waiting on Nikos`, and the next sprint's critical path has no gap with no PR open | S

## Missed by the solo retro
After reading `docs/retro/ledger.md`:
- **Cost and wall time.** The ledger has the trial's 3m23s but no cost, no per-dispatch time and no spend of the failed runs (USD 0.42,
  0.99 and 0.598; 1.41 of 2.01 spent on escalations that infra caused). Pain 1 names the cause but not the money.
- **The journal's blind spots** (no runtime/model/box event, board reads current config, no cost outside dispatches): not in the ledger.
- **The overnight idle wait on the human merge (about 9 h, no PR open)**: the ledger's pain 10 covers an agent going silent while
  waiting on a run, not the sprint's critical path stopping with the branch ready.
- **Board/reason mismatches** (#110 blocker, #100, #127) and the **#76 "running now" line**: ledger pain 4 and 5 cover the cause in
  general but call pain 5 done, while #76 was stale 25 min after its last edit.
- **Worktree `specter-wt-esc`**: uncommitted work and overlapping edits with PR #126; the ledger says nothing on worktrees or branches.
- **#110 vs new feature work**: #125 edits `task.py` while #110 says no feature work before the split.
