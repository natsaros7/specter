# Eval 2026-12-11: v210 live proof, one picked card carried to a story PR (#475)

REQ-V210-13 asks for one live run on a scratch copy of specter in which the controller starts only `line.py`. Verdict: partly
met. One card the maintainer picked was carried to a draft story PR that is filled and has its retro input comment.
The organizer started both tasks, the driver merged both task PRs at the bar (0 fix rounds, provenance PASS at each
head), and the controller ran only `line.py`, 6 times. The session also did 5 step-ins by hand. Two were
the pick label and the spec merge, which REQ-V210-13 assigns to the maintainer. The session did them on the
maintainer's login at their explicit instruction. That is a deviation from the requirement as written. The other three
were a hold release, a dropped story and a config edit. The driver merged the task 1 PR at the bar, then held it by mistake (step-in 5),
so the run did not go through unaided. "Filled" means the organizer's sections 1, 3, 4, 6 and 8; sections 2, 5 and 7 are
the session's at the final review, as designed.

## Setup

| Item | Value |
|---|---|
| Orchestrator under test | `d529c66`, the tip of `story/organizer/integration` (tasks 1 to 5 merged). Deviation from recipe section 1 (run from `main`): the v210 code is not on `main` yet, as in the v200 proof. |
| Scratch copy `main` | the sandbox from `d529c66` (`df6d167`), merged `-s ours` over the scratch copy's main (`be2a89b`), pushed as an admin fast-forward |
| Dropped before the run | `orch/v201-live-fixture/integration`; its story PR closed unmerged, recorded on the v200 run's plan issue |
| Holds at start | four escalation issues of earlier runs (other features); none held this story; no PR carried the label |
| Runtime | container, `factory` Colima profile; image `specter-box:0.2` built on that profile after run 1 (it was missing) |
| Config | the v200 run's: platform repo the scratch copy, bot `nikos-factory`, one maintainer login, `token_cmd` the factory App token script; `organize.story_usd` default 15 |

## Controller runs

| Run | rc | Wall | What it did |
|---|---|---|---|
| line-1 | 1 | 18 s | the first card's story reached `spec`, then held: the spec station's egress proxy would not start (`specter-box:0.2` not found) |
| line-2 | 0 | 133 s | wrote the spec for the first card, opened its spec PR, waited on spec approval |
| line-3 | 0 | 22 s | after the spec merge, reached `decision`, waited on decision task 1 |
| line-4 | 0 | 183 s | the second card's story (new card): wrote the spec, opened the spec PR, waited on spec approval |
| line-5 | 1 | 1655 s | ran task 1 and opened its PR; the driver's `merge_bar` merged it, then exited 3 on the track audit, so the driver held the merged PR |
| line-6 | 0 | 1651 s | ran task 2 and opened its PR; the driver merged it; stage `close` filled the story PR and posted the retro input; waited on final review |

## Step-ins

| # | What | Why | By whom, at whose instruction |
|---|---|---|---|
| 1 | removed `specter:escalated` from the first card; built the image | hold from run 1: image missing on the factory profile | session acting in the organizer seat, its own call (the recipe lets the maintainer or the session clear a hold) |
| 2 | dropped the first card's story: removed `specter:pick`, deleted `orch/kinds-rung-comment/{integration,spec}` | the card touches the guarded `orchestrator/` path | session; the maintainer chose a new card |
| 3 | labelled the second card `specter:pick` | the pick | session on the maintainer's login, at their instruction; REQ-V210-13 assigns this to the maintainer |
| 4 | merged the second card's spec PR | the spec merge | session on the maintainer's login, at their instruction; REQ-V210-13 assigns this to the maintainer |
| 5 | removed `queue` from the run config; removed `specter:escalated` from the task 1 PR | `line.py` audited against the default board because of the config's queue key, so `merge_bar` exit 3 | session |

## Controller commands, by name

| Command | Count |
|---|---|
| `line.py` | 6 |
| `task` | 0 |
| `organize` alone | 0 |
| `merge_bar.py` (by the controller; `line.py`'s driver ran it for both task PRs) | 0 |

Other commands the session ran, by kind: the sandbox build and scratch copy setup (`sandbox.sh`, a `-s ours` merge, one
admin fast-forward push), the `specter-box:0.2` image build, label edits (steps 1, 3 and 5), the spec merge (step 4),
branch deletes (step 2), and the config edit (step 5).

## The two stories

| | Story 1 (dropped) | Story 2 (carried) |
|---|---|---|
| Card | the first card, a KINDS comment in `orchestrator/escalation.py` | the second card, feature `v241-box-image-step` |
| Spec PR | merged by the maintainer | merged by the session at the maintainer's instruction |
| Outcome | decision task 1 surfaced that the path is guarded; the maintainer chose a new card; draft story PR closed when its branch was deleted | both task PRs merged into `orch/v241-box-image-step/integration`, 0 fix rounds each; the draft story PR filled |
| Cost | 0.61 USD (the spec dispatch) | 0.81 USD for the spec dispatch plus 0.55 and 0.47 USD for the two tasks: 1.84 USD (local journals only); 2.45 USD for the whole run |
| Lead time | n/a | 0.4 h to the draft story PR opening (before task 1); about 1.3 h to the filled PR (pick label 20:33:43 UTC, the task 2 PR merged 21:53:09 UTC) |
| Maintainer touches | n/a | 3 (the pick, 1 spec merge, 1 removal of `specter:escalated`) |

The retro input comment is on the second card (comment 7636101949).
The factory filed a follow-up issue from task 1's review advisories. Section 4 of the story PR says no release or hold, though the task 1 PR was
held and released: it reads only the picked issue (specter#582).

## Findings

1. A missing box image becomes a story hold, not a preflight failure ([specter#583](https://github.com/natsaros7/specter/issues/583)).
2. A card on a guarded path is found only after the spec merge ([specter#584](https://github.com/natsaros7/specter/issues/584)).
3. `line.py` audits against the wrong board when the config has a queue key, so a clean task PR was held; this and the
   section 4 gap above sit in [specter#582](https://github.com/natsaros7/specter/issues/582).
4. The retro's "lead time, pick to story PR" stops at the draft PR's opening, before any task runs; the end-to-end time to the
   filled PR is not reported (specter#582).

## Evidence

Journals, in `~/.specter-run/journal/` on the maintainer's machine, one per organize invocation or dispatch, in order, named by start time and pid:
`20261211T201702-66045` (organize_held, organize_stage), `20261211T201954-69575` and `20261211T203358-88469` (spec_written,
spec_pr_opened, dispatched, usage), `20261211T202811-79234` (story_pr_opened), `20261211T205744-9962` (organize_task,
story_pr_opened), `20261211T205804-10361` and `20261211T212623-39421` (task_start, gates_green, pr_opened, review, tick,
usage), `20261211T212612-39306` and `20261211T215320-62628` (organize_stage).

The driver's tail in run 6, as printed except for the feature's old name, replaced by its new one `v241-box-image-step` (#41 is the scratch copy's task 2 PR and story #36 its second card, not specter's):

```
merge_bar: merged #41 at bed27f5ff3eaed9cfa54491756c59d0a2e5fa601 into orch/v241-box-image-step/integration
merge_bar: deleted the remote branch orch/v241-box-image-step/task-2
merge_bar: track: skipped
merge_bar: audit clean
story #36: stage close; next: fill the story PR and post the retro input
waiting: final review
```
