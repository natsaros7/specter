# v200 Integration-branch publishing — Requirements

Status: Done 2026-12-11 (story PR #545 to main; 8 task PRs merged at the bar; Q1 to Q3 option (a), accepted by the maintainer 2026-12-10)
Tracker: #368 (next story 2 of the operating model, design §8), part of #343; folds in #407 and #376, and amends the
slice 3 spec (#332). Story branch `story/integration-publishing/integration`: task PRs merge into it at the bar, and the
maintainer merges the final PR to `main`. Size M: 6 build tasks, the live proof and the story PR. The code tasks touch
`orchestrator/*` (guarded), so they are delivered by hand.

## Why

Verified on `main` at `166a23b`:

- **Every factory PR targets `main`.** `orchestrator/publish.py#open_pr` runs `gh pr create --base main`, and
  `orchestrator/prepare.py#precheck` requires the sandbox's HEAD to be the platform's `main` tip. The approved model
  (operating-model design §2 and §7 row 2) puts each task PR into the story's integration branch, merged at the bar by
  `kit/scripts/merge_bar.py`, and only the final story PR into `main`. The bar refuses a PR whose base is the default
  branch, so no factory PR can merge at the bar today.
- **A factory PR body cannot pass the bar.** The bar runs `pr_body.check`, which needs the summary-first parts ("In one
  line", "For you", a before and after table, "See it in action", "Not in this PR"), an Evidence block, `VERDICT: CLEAN`
  and a `- gates at <sha>: rc 0 (run by <who>)` line. `orchestrator/assemble.py#pr` writes What and why, Behaviour, Where
  to look, Gates, Risk tier and Review, and none of those parts.
- **Nothing ticks a merged task.** `tasks.md` is guarded (`GUARD_EXTRA` in `orchestrator/workspace.py`), so a worker
  cannot tick, and the slice 3 tick PR (v090 task 19) is not built. Today ticks reach `main` by hand or by the R3 port.
  On an integration branch a dependant (`after: 1`) would never become ready.
- **#407: a ported scratch-copy PR blocks later runs.** `orchestrator/resume.py#unmerged` refuses a dependant whose ticked
  prerequisite has an `orch/` PR that is closed unmerged, which is how D1 (c) leaves every ported scratch-copy PR. No step lifts it.
- **#376: the `none` auto-merge job would squash a final story PR.** `kit/templates/github/specter-auto-merge.yml` runs on
  every same-repo PR into `main`, and `final-pr.md` says the final PR merges with a merge commit, by the maintainer only.
- **The slice 3 spec still queues on `main`.** v090 design "Slice 3" keeps one ready bot PR on `main`'s tip, a
  repository lock (O19) and a tick PR per batch (O3, O13). Design §7 row 4 says this moves onto the integration branch
  before task 14.

## User story

As the maintainer, I want the factory to put each task PR into the story's integration branch, where a script merges it
at the bar, so that I review and merge one final PR per story instead of one PR per task.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V200-01] | With `--plan`, the story's integration branch SHALL be `orch/<feature>/integration`. The sandbox's HEAD SHALL equal that branch's platform tip when it exists, else the platform's `main` tip (else exit 2, naming the branch to fetch). When it is absent, the run SHALL create it at its base before the task branch's push: one more refspec from the owned clone, no force, journaled `integration_created`. | G6 o24: a remote without the branch ends with `orch/f/integration` at the run's base and one `integration_created` line; a sandbox at an existing integration tip ahead of `main` runs (red on the base: exit 2); a sandbox at `main` while the integration branch is ahead exits 2 naming it, with no dispatch and no write. |
| [REQ-V200-02] | Every PR the factory opens, ready or draft, SHALL have the integration branch as its base. | G6 o24: the fake gh records `base` `orch/f/integration` for a ready PR and for a draft. Red on the base. |
| [REQ-V200-03] | In platform mode the orchestrator SHALL tick task n's own line in the feature's `tasks.md` in the task branch: before each round's commit, when the worktree's `tasks.md` equals the base's byte for byte, it writes the base's text with exactly that checkbox flipped. The trust check SHALL accept a guarded `tasks.md` only when its content at the head is exactly that ticked text; any other edit trips as today. Offline runs do not tick. | G6 o25: a ready platform run's branch holds `tasks.md` with only task n ticked and journals `tick` ok (red on the base); a builder that ticks another line, or edits a word in `tasks.md`, still halts `tripwire`; an offline run's diff has no `tasks.md`. G6 o20 passes unedited. |
| [REQ-V200-04] | The PR body of a ready factory PR SHALL pass `pr_body.check` at its head: the summary-first parts, an Evidence block, and a Review region with one `VERDICT: CLEAN` line and one `- gates at <head>: rc 0 (run by specter-run)` line (Q2). Gates and Review SHALL sit between the `pr_body:fill` marker lines, with ready.py's Readiness block after them. Before the push, the orchestrator SHALL run the base's `pr_body.check` with the head on the exact text it posts; a finding makes the PR a draft whose reason quotes the first finding. A body the check cannot run on is a draft too. | G6 o19: the body of a ready run, in the order summary block, What and why, Behaviour, Where to look, Evidence, Risk tier, then Gates and Review between the `pr_body:fill` marker lines, then Readiness, passes the base's `pr_body.check(body, head)` on the exact text `open_pr` posts (red on the base); a spec whose cited REQ cell holds a placeholder (`<the limit here>`) opens a draft whose body starts `**Not ready:** pr_body:`. Existing o5 and o19 cases are checked on purpose and edited only where they read the old block order. |
| [REQ-V200-05] | A ticked prerequisite SHALL block a dependant only while one of its `orch/` PRs is open and none is merged (#407, option (a) adapted: a tick at the base with no open PR is the record, merged here or ported). A prerequisite with no `orch/` PR still counts. | G6 o17j: a CLOSED prerequisite PR now lets the run dispatch (red on the base: exit 2); an OPEN one still exits 2 naming the task; MERGED and no PR still run. |
| [REQ-V200-06] | The kit's auto-merge job SHALL never approve or auto-merge a PR whose head is an integration branch (`<prefix>/<story>/integration`), and `review-loop.md` SHALL say so (#376). | G3 14b: the job's `if:` names `head.ref` and `/integration` (red on the base). |
| [REQ-V200-07] | The slice 3 design and tasks 14 to 21 SHALL be amended to the integration branch: the tip, the queue and the lock per integration branch, members tick their own lines (no tick PR), the bar merges, and adjacent checkbox lines count as an overlap. | G4 green; the amendment block in v090 design.md "Slice 3" and one line on each of tasks 17, 18, 19 and 21 name this spec. |
| [REQ-V200-08] | The docs SHALL say what the code does: `orchestrator/README.md`, `README.md`, `docs/how-it-works.md`, `kit/docs/review-loop.md`, `kit/playbooks/final-pr.md`, the R3 recipe (`tests/live/factory/README.md` sections 4 and 5) and `CHANGELOG.md`. The recipe SHALL delete the scratch copy's `orch/*/integration` branches before each rebuild and name the port's base (a specter story integration branch, merged at the bar). | G4 green; `tests/live/factory/README.md` section 1 names `orch/*/integration` and section 5 names `story/<slug>/integration` as the port's base; `git grep -n -e 'still opens every' -e 'opens every PR against' -e 'opens every task PR against' -- ':!.specs' ':!CHANGELOG.md' ':!tests/pr_bodies'` finds nothing (`tests/pr_bodies/` holds recorded PR bodies, the merge bar's fixtures). |
| [REQ-V200-09] | A live run on a scratch copy of specter SHALL show: a task PR opened against `orch/<feature>/integration` and merged there by `merge_bar.py` (exit 0); its dependant made ready by the merged tick, run, and merged the same way; and a final story PR from the integration branch into `main`, opened as `final-pr.md` says, with `pr_body.py check` exit 0. | The eval note under `docs/evals/` and its comment on #368, with the PR links, the bar's output and the journals. |
| [REQ-V200-10] | Behaviour outside these changes is unchanged: offline runs, the no-merge guarantee (no merge, approve, close or delete call in `orchestrator/`), resume's rows, and the merge bar's code. | G1 to G4 and G6 green; G6 o13's grep unedited; existing G6 cases pass unedited except where a task names the case. |

## Out of scope

- The organizer (#331): a factory run that drives the bar and opens the final PR itself. Here the driver (today the
  session) runs the bar between tasks and writes the final PR by hand from `final-pr.md`.
- Parallel builders (slice 3 tasks 14 to 21, #332) beyond the spec amendment.
- A ruleset on integration branches (Q3 (b)); deleting an integration branch after the final merge (a maintainer step).
- A story that spans two final PRs on one feature: `shortcut: one integration branch per feature, created once; split a
  feature into two specs when a story needs two final PRs`.
- Projects without the orchestrator: they get the auto-merge template fix and the doc text only.
