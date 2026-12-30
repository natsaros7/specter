# The factory's lifecycle: every step and check

Every step and every check of a story and of one task run in the factory, the one source of `docs/img/story-journey.svg`, `docs/img/task-run.svg` and `docs/overview/task-flow.html`.
Traced from the code at `9926154` (v0.15.0, VERSION 0.16.0-dev); each Where cites `path#symbol`, which `spec_lint --cites` checks.
Regenerate the pictures with `python3 docs/design/docs_diagrams.py`; its `check` (G4) fails on a kind the rung map lacks, an undefined check, or a script step with no symbol.

![A story from pick to main: the spec written and approved, each task run and merged at the bar, the story closed](img/story-journey.svg)

![One task run: its seven stations and the checks at each, with the fix loops and the halts](img/task-run.svg)

Every step and check with its details on hover: [task-flow.html](overview/task-flow.html).

## Phases

| Phase | Name | Steps |
|---|---|---|
| O | Organizer intake (one organize.py invocation) | O01-O13 |
| S | Spec station (stage spec, once per story; stage spec-revise, at most twice) | S01-S20 |
| L | Task loop (stage tasks, inside organize.py) | L01-L06 |
| T | Task run (task.run_task) | T01-T35 |
| E | Escalation (any halt in T, any story hold) | E01-E12 |
| B | Merge at the bar (per task PR) | B01-B13 |
| C | Story close (stage close; review retries C07) | C01-C07 |
| H | Human end | H01-H04 |

## Steps

| Id | Phase | Station | Step | Actor | Role | Where | Checks | On failure |
|---|---|---|---|---|---|---|---|---|
| O01 | O |  | Maintainer labels the card specter:pick | human |  | GitHub | - | - |
| O02 | O |  | Load config | script |  | `orchestrator/organize.py#main` | K01 | exit 2 (bad config) |
| O03 | O |  | Organizer lock | script |  | `orchestrator/organize.py#main` | K09 | exit 2 (another organizer) |
| O04 | O |  | Platform object | script |  | `orchestrator/organize.py#main` | K02 | exit 2 (no platform or container) |
| O05 | O |  | Labels exist | script |  | `orchestrator/organize.py#run` | K50 | exit 2 (create the labels) |
| O06 | O |  | Floor preflight | script |  | `orchestrator/operations.py#preflight` | K51 | exit 2 (refused, nothing written) |
| O07 | O |  | Choose the oldest valid pick | script |  | `orchestrator/organize.py#choose` | K52, K53, K54, K55 | exit 0 (nothing to carry); held `tripwire` (the marker is not as the bot wrote it) |
| O08 | O |  | STOP/label | script |  | `orchestrator/organize.py#run` | K48 | exit 3 (stop) |
| O09 | O |  | Read stage | script |  | `orchestrator/organize.py#stage` | K54, K56, K57 | held `decision` (the Spec: line fails); held `tripwire` (spec PR gone or merged by a non-maintainer, tasks.md missing at the tip); exit 0 (waiting: spec approval or final review) |
| O10 | O |  | Save story marker | script |  | `orchestrator/organize.py#save` | K48 | exit 1 (platform error) |
| O11 | O |  | Open draft story PR when integration is ahead of main | script |  | `orchestrator/story_pr.py#story_pr` | K42, K48 | held `infra` (gh pr create failed, the scanner did not load) |
| O12 | O |  | Act on stage | script |  | `orchestrator/organize.py#run` | - | - |
| O13 | O |  | DECISION task: a human ticks it in the integration branch | human |  | GitHub, `orchestrator/organize.py#run` | - | - |
| S01 | S |  | Story budget | script |  | `orchestrator/organize.py#run` | K58 | exit 3 (waits, one comment on the card) |
| S02 | S |  | Egress, worktrees at default tip, invariants | script |  | `orchestrator/spec_station.py#run`, `orchestrator/spec_station.py#setup` | K10, K13 | held `infra` |
| S03 | S |  | Planner writes the spec (spec-1) | agent | planner | `orchestrator/spec_station.py#write`, `orchestrator/spec_station.py#draft` | K16, K17, K10, K18, K19, K21, K22, K23 | held at the dispatch halt's kind: `budget-build`, `infra`, `tripwire`, `decision` |
| S04 | S |  | Accept: containment | script |  | `orchestrator/spec_station.py#accept`, `orchestrator/spec_station.py#changes` | K27, K19, K60 | held `tripwire` |
| S05 | S |  | spec_lint on the draft | script |  | `orchestrator/spec_station.py#draft` | K61 | to S03 (first FAIL: one fix dispatch with the lint output); held `decision` (second FAIL) |
| S06 | S |  | Commit the spec | script |  | `orchestrator/workspace.py#commit` | K27, K19 | held `tripwire` |
| S07 | S |  | Leak tripwire | script |  | `orchestrator/publish.py#tripwire` | K45 | held `tripwire` |
| S08 | S |  | Spec guard | script |  | `orchestrator/spec_station.py#guard_check` | K62 | exit 0 (every buildable task is by-hand: story stopped, comment, nothing pushed) |
| S09 | S |  | Push branches, open spec PR into integration | script |  | `orchestrator/spec_station.py#open_pr` | K48, K42 | held `infra` |
| S10 | S |  | Maintainer answers the spec PR: merge approves, a Request changes review sends it back, closing stops | human |  | GitHub, `orchestrator/spec_review.py#approval`, `orchestrator/spec_review.py#sent_back` | K75, K57, K81 | to S11 (Request changes on the PR's head: stage spec-revise); held `spec-sent-back` (a third send-back, before any dispatch); exit 0 (closed unmerged: story stopped) |
| S11 | S |  | Revise: egress, fetch the spec branch, worktrees at its head, invariants | script |  | `orchestrator/spec_review.py#revise_step`, `orchestrator/spec_station.py#revise`, `orchestrator/spec_station.py#setup` | K10, K13 | held `infra` (no spec branch on the remote, worktree) |
| S12 | S |  | Planner revises the spec from the review's words (spec-revise-1) | agent | planner | `orchestrator/spec_station.py#revise`, `orchestrator/spec_station.py#draft` | K16, K17, K10, K18, K19, K21, K22, K23, K42 | held at the dispatch halt's kind: `budget-build`, `infra`, `tripwire`, `decision` |
| S13 | S |  | Accept: an edit of the spec's three files only | script |  | `orchestrator/spec_station.py#accept_revision`, `orchestrator/spec_station.py#changes` | K27, K19, K82 | held `tripwire` |
| S14 | S |  | spec_lint on the revision | script |  | `orchestrator/spec_station.py#draft` | K61 | to S12 (first FAIL: one fix dispatch with the lint output); held `decision` (second FAIL) |
| S15 | S |  | Commit the revision on the spec branch's head | script |  | `orchestrator/workspace.py#commit` | K27, K19 | held `tripwire` |
| S16 | S |  | Leak tripwire | script |  | `orchestrator/publish.py#tripwire` | K45 | held `tripwire` |
| S17 | S |  | Spec guard on the revision | script |  | `orchestrator/spec_station.py#guard_check` | K62 | held `spec-sent-back` (every buildable task is by-hand: nothing pushed) |
| S18 | S |  | Push the spec branch, no force | script |  | `orchestrator/spec_station.py#revise` | K48 | held `infra` (git branch or push failed, or the branch moved meanwhile) |
| S19 | S |  | Count the revision in the story marker | script |  | `orchestrator/spec_review.py#revise_step`, `orchestrator/organize.py#save` | K48 | exit 1 (platform error) |
| S20 | S |  | One comment on the spec PR, section 1 replaced; back to S10 | script |  | `orchestrator/spec_station.py#announce` | K42, K48 | held `infra` (a platform write or gh pr edit failed: the commit is already pushed) |
| L01 | L |  | STOP/label | script |  | `orchestrator/task_loop.py#run_tasks` | K48 | exit 3 (stop) |
| L02 | L |  | Story budget | script |  | `orchestrator/task_loop.py#budget` | K58 | exit 3 (waits, one comment on the card) |
| L03 | L |  | Pick the lowest ready task at the integration tip | script |  | `orchestrator/task_loop.py#run_tasks` | K05 | exit 0 (nothing ready); exit 1 (only holds: holds comment) |
| L04 | L |  | Move the sandbox to the tip | script |  | `orchestrator/task_loop.py#move` | K09 | held `infra` (lock held, git failed) |
| L05 | L |  | Run child specter_run.py task <f> <n> --plan <issue> | script |  | `orchestrator/task_loop.py#child` | - | - |
| L06 | L |  | Handle child exit | script |  | `orchestrator/task_loop.py#run_tasks` | K59 | to B01 (rc 0 and a task PR waits: exit 4); to L01 (rc 1 after a seat release: rerun once); to L01 (rc 1: task held, the line goes on); exit 3 (rc 3); held `decision` (other rc); held `unexpected` (rc 0, no waiting PR) |
| T01 | T | setup | Config and platform start | script |  | `orchestrator/specter_run.py#main`, `orchestrator/platform_gh.py#start` | K01, K02 | exit 2 (bad config or token); exit 3 (stop label) |
| T02 | T | setup | Precheck | script |  | `orchestrator/prepare.py#precheck` | K03, K04, K05, K06, K07, K08 | exit 2 (bad input, nothing created) |
| T03 | T | setup | Locks | script |  | `orchestrator/task.py#run_task` | K09 | exit 2 (another run) |
| T04 | T | setup | Egress relay (container) | script |  | `orchestrator/task.py#run_task` | K10 | `infra` |
| T05 | T | setup | Resume reconcile (platform) | script |  | `orchestrator/resume.py#resume` | K11, K48 | `decision` (rows 2, 9); `unexpected` (rows 5, 8a, 10, 12, 14a, last); exit 0 (rows 3, 4, 6, 7, 11); exit 1 (row 13: repost the escalation); to T06 (row 12a: an interrupted run, proved gone, is reset and named on the plan row) |
| T06 | T | setup | Claim: plan row + task_start | script |  | `orchestrator/resume.py#claim`, `orchestrator/record.py#plan_row` | K48 | `infra` (nothing posted) |
| T07 | T | setup | Setup worktrees and invariants | script |  | `orchestrator/prepare.py#setup` | K12, K13 | `decision` (remote unsafe); `infra` (worktree) |
| T07a | T | setup | Paths the box never writes | script |  | `orchestrator/prepare.py#box_paths` | K84 | `box-path` |
| T08 | T | setup | Preflight command | script |  | `orchestrator/prepare.py#preflight` | K14 | `preflight` |
| T09 | T | setup | Gates table runnable | script |  | `orchestrator/prepare.py#check_gates` | K15 | `decision` |
| T09a | T | setup | JDK from the base's .sdkmanrc (container runtime) | script |  | `orchestrator/prepare.py#jdk_prep`, `orchestrator/toolchain.py#prep` | K83 | `decision` (a bad .sdkmanrc); `infra` (the install failed or timed out) |
| T10 | T | pass list | Inspector writes the pass list | agent | inspector | `orchestrator/passlist.py#write_list` | K16, K17, K10, K18, K19, K21, K22, K23, K20, K24, K25 | `decision` (a decision asked, not a numbered list); `budget-review` (cap reached); `infra` (dispatch failed); `tripwire` (containment) |
| T11 | T | pass list | Pass list citation check | script |  | `orchestrator/passlist.py#bad_cites` | K26, K19 | to T10 (first FAIL: one retry, outside the cap); `review-shape` (second FAIL); `decision` (spec_lint.py missing at the base); `infra` (spec_lint --cites failed to run) |
| T12 | T | pass list | Commit round 0: pass list | script |  | `orchestrator/passlist.py#pass_list` | K27, K19 | `tripwire` |
| T13 | T | build | Build dispatch (round r) | agent | builder, planner | `orchestrator/build.py#build`, `orchestrator/dispatch.py#dispatch` | K16, K17, K10, K18, K19, K21, K22, K23 | to T13 (network error: one retry after a wait, outside the cap); `budget-build` (cap reached); `infra` (timeout, rc, no report); `tripwire` (containment, report file); `decision` (the guarded list for the prompt cannot be read); `infra` (the guarded check fails to run); `box-path` (the box refused a write it never makes and the writer asks a decision); exit 3 (STOP file) |
| T14 | T | build | Tick task n in tasks.md (platform) | script |  | `orchestrator/build.py#write_tick` | - | - |
| T15 | T | build | Commit round r | script |  | `orchestrator/workspace.py#commit` | K27, K19 | `tripwire` |
| T16 | T | build | Trust check | script |  | `orchestrator/build.py#trust_check` | K19, K28, K29, K30, K31 | passes, in the container runtime, a held path the task names (journaled as held, for T34); `guarded-task` (every other hit declared in Touches); `tripwire` (else); `decision` (tiers.py missing at base, or .specs/kit links outside the base); `infra` (the check fails to run) |
| T17 | T | build | Writer asks for a decision | script |  | `orchestrator/build.py#build` | K24 | `decision` |
| T17a | T | build | One reformat when the writer report has no Behaviour bullets | agent | builder, planner | `orchestrator/build.py#build`, `orchestrator/assemble.py#behaviour` | K16, K17, K10, K18, K19, K21, K22, K23, K20, K77 | `unexpected` (still no Behaviour bullets after one reformat); `infra` (dispatch failed); `tripwire` (it edited the worktree) |
| T18 | T | gates | Gates in the gate container | script |  | `orchestrator/gaterun.py#gates`, `orchestrator/gaterun.py#gate_container` | K32, K33, K19 | to T19 (rc 1, red); `gate-limit` (timeout, output cap, export size); `docker` (env fault); `unexpected` (rc not 0 or 1); `tripwire` (green without one Gates block); `infra` (the gate container or its Docker sidecar failed) |
| T19 | T | gates | Red gates: next fix round or halt | script |  | `orchestrator/task.py#to_green` | - | to T13 (round 0, or a red spec check); `gates-repeat` (red the same way as the round before); `gates` (red after the Builder's fix round, or the last round) |
| T20 | T | review | Tier label of the worker's change and reviewer depth | script |  | `orchestrator/review.py#tier`, `orchestrator/review.py#tier_view`, `orchestrator/review.py#pick_runner` | K34, K19 | `infra` (tiers.py rc, the tier view's git failed); `decision` (tiers.py missing at base, no runner reaches the label's tier) |
| T21 | T | review | Review prep | script |  | `orchestrator/review.py#review` | K19, K35 | `infra` (worktree); `decision` (scanner missing, bad allow-list) |
| T22 | T | review | Inspector reviews: the whole patch first, after blockers the fix since the last review | agent | inspector | `orchestrator/review.py#review`, `orchestrator/review.py#scope` | K16, K17, K10, K18, K19, K21, K22, K23, K20 | `budget-review` (cap reached); `infra` (dispatch failed); `tripwire` (containment) |
| T23 | T | review | Parse the verdict | script |  | `orchestrator/review.py#verdict`, `orchestrator/review.py#parse_review`, `orchestrator/review.py#review` | K37, K38, K39, K80 | to T23a (a shape fault); `tripwire` (the reviewer edited code) |
| T23a | T | review | One reformat of a review in the wrong shape | agent | inspector | `orchestrator/review.py#verdict` | K16, K17, K10, K18, K19, K21, K22, K23, K20, K38, K78 | `review-shape` (a second shape fault, or fewer complete blockers kept); `infra` (dispatch failed); `tripwire` (it edited the worktree) |
| T24 | T | review | Blockers: next fix round or leave the loop | script |  | `orchestrator/task.py#to_green` | K36 | to T13 (blockers, a fix round left); `review` (blockers after the last round) |
| T25 | T | assemble | Assemble pr.md | script |  | `orchestrator/assemble.py#pr` | K40, K41, K42, K19 | `infra` (sort_diff rc); `tripwire` (no Gates block); `decision` (scanner missing) |
| T26 | T | assemble | ready.py | script |  | `orchestrator/assemble.py#pr` | K43, K19 | to T28 (platform, not ready: a draft PR, then `decision`); `decision` (offline not ready, or rc over 1) |
| T27 | T | assemble | Behaviour present | script |  | `orchestrator/assemble.py#pr` | K44 | to T28 (platform: a draft PR, then `decision`); `decision` (offline) |
| T28o | T | publish | Offline push to the local bare remote | script |  | `orchestrator/publish.py#push` | K12, K19 | `infra` (git failed); `decision` (remote unsafe) |
| T28 | T | publish | Platform: verify before push | script |  | `orchestrator/publish.py#push_platform` | K19 | `tripwire` |
| T29 | T | publish | Leak tripwire | script |  | `orchestrator/publish.py#tripwire` | K45 | `tripwire` (nothing pushed) |
| T30 | T | publish | Bar pre-check (pr_body.check on the text to post) | script |  | `orchestrator/publish.py#bar_check` | K46, K42 | to T31 (a finding: the PR becomes a draft, then `decision`) |
| T31 | T | publish | Branch, integration branch if absent, push | script |  | `orchestrator/publish.py#push_platform`, `orchestrator/publish.py#create_integration` | K47, K48 | `infra` (push or branch failed) |
| T32 | T | publish | Open task PR into integration (draft if stop) | script |  | `orchestrator/publish.py#open_pr` | K48, K42 | `infra` (gh pr create failed) |
| T33 | T | publish | Plan row (advisories stay in the PR's Review table) | script |  | `orchestrator/publish.py#opened`, `orchestrator/publish.py#finish` | K48, K42 | `infra` (platform error) |
| T34 | T | publish | Draft? escalate | script |  | `orchestrator/task.py#run_task`, `orchestrator/publish.py#hold` | - | `decision` (not ready, no Behaviour, a pr_body finding); `maintainer-review` (held paths the task names: the draft keeps the ready text, offline the branch is pushed first) |
| T35 | T | publish | Finish: plan row in review, keep evidence, clean up, exit 0 | script |  | `orchestrator/task.py#run_task`, `orchestrator/publish.py#finish` | K48 | - |
| E01 | E |  | Map the exception | script |  | `orchestrator/task.py#halt_of` | - | exit 3 (stopped, work dir cleaned) |
| E02 | E |  | escalated journal line and escalation.md | script |  | `orchestrator/escalate.py#escalate` | - | - |
| E03 | E |  | Routable to a manager seat? | script |  | `orchestrator/route.py#routable` | K49 | to E07 (not routable, or a factory defect: held) |
| E04 | E |  | Released once already? | script |  | `orchestrator/route.py#released_once` | K49 | to E07 (yes: held at the board, no dispatch) |
| E05 | E |  | Manager seat answers | agent | planner | `orchestrator/route.py#consult` | K16, K10, K18, K19, K20, K21, K22, K23, K49 | to E07 (invalid or failed: held at its own rung; a tripwire: held at the maintainer; a board or maintainer call: held there); to E06 (a release call) |
| E06 | E |  | Release: comment on plan issue, reset | script |  | `orchestrator/route.py#release` | K48, K42 | to E07 (comment failed: held) |
| E07 | E |  | Held post: label + comment on PR, else bot issue; plan row | script |  | `orchestrator/escalate.py#post_escalation`, `orchestrator/escalate.py#publish` | K48, K42 | to E08 (post failed: journaled, a rerun reposts) |
| E08 | E |  | Keep evidence, board, exit 1 | script |  | `orchestrator/escalate.py#escalate` | - | - |
| E09 | E |  | Story hold: the label, one comment with cause and rung; a factory defect is filed as its own issue | script |  | `orchestrator/organize.py#hold` | K79, K48, K42 | to E10 (a manager rung, no factory defect, container runtime); held at its rung (else) |
| E10 | E |  | Story seat answers a manager-rung hold, once per stage | agent | planner | `orchestrator/organize.py#ask`, `orchestrator/spec_station.py#StorySeat` | K16, K10, K18, K19, K20, K21, K22, K23, K49, K79 | held at its rung (seat failed or did not release); held at the board (this stage was released once) |
| E11 | E |  | Story release: one comment; the next run reruns the stage, once | script |  | `orchestrator/organize.py#released` | K48, K42 | held (the release comment failed) |
| E12 | E |  | Settle a task the maintainer finished by hand: one `settled` line in the escalated run's journal, read by the board only | script |  | `orchestrator/specter_run.py#settle` | - | exit 2 (the run did not end escalated: nothing written); exit 0 (already settled) |
| B01 | B |  | organize exits 4 'bar-merge: #<pr> feature=<f>' | script |  | `orchestrator/task_loop.py#run_tasks`, `orchestrator/organize.py#run` | - | - |
| B02 | B |  | Driver checks clone and PR shape | script |  | `tests/live/factory/line.py#drive` | K70 | exit 2 |
| B03 | B |  | merge_bar (the clone's installed .specs/kit copy): PR state | script |  | `kit/scripts/merge_bar.py#merge` | K63 | to B13 (refused, exit 1) |
| B04 | B |  | Fetch PR head and base | script |  | `kit/scripts/merge_bar.py#merge` | - | to B13 (exit 2) |
| B05 | B |  | provenance.py | script |  | `kit/scripts/provenance.py#check` | K64 | to B13 (refused, exit 1) |
| B06 | B |  | Provenance head == REST head | script |  | `kit/scripts/merge_bar.py#merge` | K65 | to B13 (refused, exit 1) |
| B07 | B |  | pr_body.check | script |  | `kit/scripts/merge_bar.py#merge` | K46 | to B13 (refused, exit 1) |
| B08 | B |  | PR unchanged since the check | script |  | `kit/scripts/merge_bar.py#merge` | K66 | to B13 (refused, exit 1) |
| B09 | B |  | REST merge at the head sha | script |  | `kit/scripts/merge_bar.py#land` | - | to B13 (exit 3) |
| B10 | B |  | Confirm merge | script |  | `kit/scripts/merge_bar.py#land` | K67 | to B13 (exit 1 or 3) |
| B11 | B |  | Cleanup: retarget, delete branches | script |  | `kit/scripts/merge_bar.py#cleanup` | K68 | to B13 (exit 3) |
| B12 | B |  | Landing audit | script |  | `kit/scripts/merge_bar.py#audited` | K69 | to B13 (exit 3) |
| B13 | B |  | Driver handles merge_bar's exit | script |  | `tests/live/factory/line.py#drive`, `tests/live/factory/line.py#refuse` | K69 | to O01 (rc 0, or the audit clean within its retries: run organize again); exit 1 (refused: task held) |
| C01 | C |  | Every task but the story-PR task ticked | script |  | `orchestrator/organize.py#tip_stage` | - | - |
| C02 | C |  | Story PR exists | script |  | `orchestrator/story_pr.py#close` | K73 | held `unexpected` |
| C03 | C |  | Gates at the story tip | script |  | `orchestrator/operations.py#tip_gates`, `orchestrator/operations.py#tip_run` | K71, K72, K33, K83 | held `gates` (red or a conflict, no seat asked); held `infra` (container, Docker sidecar, JDK install or merge-tree error); held `docker` (env fault); held `gate-limit` (timeout, output cap); held `unexpected` (odd rc); held `tripwire` (not one Gates block, block not ready at the tip); held `decision` (bad Gates table or .sdkmanrc) |
| C04 | C |  | The story's follow-up issue; fill story PR sections 3, 4, 6 (naming it), 8 | script |  | `orchestrator/follow_up.py#Inspection`, `orchestrator/story_pr.py#close` | K42 | - (a failed follow-up is a line in section 6) |
| C05 | C |  | Retro input comment | script |  | `orchestrator/story_pr.py#retro_input` | K42, K48 | exit 1 (platform error) |
| C06 | C |  | FILLED marker, gh pr edit | script |  | `orchestrator/story_pr.py#close` | K48 | held `infra` (gh pr edit failed) |
| C07 | C |  | Story end: cleanup and digest | script |  | `orchestrator/operations.py#story_end`, `orchestrator/operations.py#cleanup` | K48, K42 | - |
| C08 | C |  | With `organize.final`: the named GitHub checks at the tip | script |  | `orchestrator/final.py#read_checks` | K85 | exit 0 (waits, up to the configured minutes); to C12 (a check that ran and failed); draft (it never ran or never finished) |
| C09 | C |  | The proof: one check by an agent that built nothing, run before and after | agent | inspector | `orchestrator/proof.py#prove`, `orchestrator/final_run.py#FinalRun` | K86 | to C12 (a second check fails at the tip); draft (neither of two proves anything); held `infra` (the command broke) |
| C10 | C |  | Review of the whole story; its parts of the PR text | agent | inspector | `orchestrator/final_run.py#FinalRun` | K87 | to C12 (a blocker); held `review-shape` |
| C11 | C |  | Story PR ready, or left a draft; one comment on the card | script |  | `orchestrator/final.py#Final` | K88 | - |
| C12 | C |  | A fix task for a finding, at most two | script |  | `orchestrator/final.py#Final` | K89 | to the task loop; draft (two made, or guarded files alone) |
| H01 | H |  | Without `organize.final`: final review; pr_body.py fill; mark ready | human |  | GitHub, `orchestrator/operations.py#story_end` | K74 | - |
| H02 | H |  | Maintainer merges the story PR into the default branch | human |  | GitHub | K74 | - |
| H03 | H |  | Next organize skips the story as done and names the cleanup the bot never does (close the card, delete its orch branches) | script |  | `orchestrator/organize.py#choose` | - | - |
| H04 | H |  | Evidence after merge (by hand) | human |  | `kit/scripts/tiers.py#evidence` | K76 | - |

## Checks

| Id | Check | Verifies | Actor | Where |
|---|---|---|---|---|
| K01 | config schema | runner model ids, inspector model != builder model, runtime, container_allowed, box token, host refuses Bash, max_dispatches 1..7, story_usd, gate_docker only with runtime container and a gate_image | script | `orchestrator/config.py#load_config` |
| K02 | platform start | container runtime, platform section, token_cmd one line exit 0, stop label not set | script | `orchestrator/platform_gh.py#start` |
| K03 | sandbox clean git repo | sandbox is a git repo with a clean tree | script | `orchestrator/prepare.py#precheck` |
| K04 | feature preconditions | kebab feature, requirements/tasks at HEAD, Status In progress, no sub-numbered ids, no unticked DECISION, the kit's contract at HEAD is one this orchestrator drives, full spec_lint | script | `orchestrator/core.py#preconditions`, `orchestrator/kitload.py#contract_fail` |
| K05 | task ready | after: tasks ticked, else every lower task ticked | script | `orchestrator/core.py#ready_tasks` |
| K06 | sandbox at integration tip | sandbox HEAD == orch/<f>/integration tip (main for the first task) | script | `orchestrator/prepare.py#precheck` |
| K07 | labels exist (task) | specter:escalated, follow-up, stop exist | script | `orchestrator/prepare.py#precheck` |
| K08 | prerequisites merged | no ticked prerequisite with an open, unmerged orch PR | script | `orchestrator/resume.py#unmerged` |
| K09 | single run lock | flock per sandbox, per task, per organizer | script | `orchestrator/workspace.py#lock` |
| K10 | egress relay up | proxy started and alive before each dispatch | script | `orchestrator/egress.py#start`, `orchestrator/egress.py#check` |
| K11 | resume table | rows 1-15: escalated item, PR state, branch vs journaled pushes, maintainer actor on close/delete/unlabel, live earlier run; an earlier run interrupted before any push whose process ps proves gone is reset and run fresh (12a), else it halts `unexpected` (12) | script | `orchestrator/resume.py#decide` |
| K12 | push remote safety | no push into the sandbox's own remote, no insteadOf rewrite, bare remote marked ours | script | `orchestrator/workspace.py#check_remote` |
| K13 | worktree at base | base and task worktree HEAD == base | script | `orchestrator/prepare.py#setup` |
| K14 | preflight command | configured preflight exits 0 within 120 s | script | `orchestrator/prepare.py#preflight` |
| K15 | gates table runnable | a Gate/Command table at base; container: no row naming docker unless gate_docker; host: only sh/bash/python3 <guarded script> and mkdir -p | script | `orchestrator/gatebox.py#refusal` |
| K16 | STOP file | ~/.specter-run/STOP absent before a dispatch | script | `orchestrator/dispatch.py#dispatch_once` |
| K17 | max_dispatches cap | dispatches that are neither a seat nor a retry stay under max_dispatches; reached, the step's role decides the kind (`budget-review` for the inspector, else `budget-build`) | script | `orchestrator/dispatch.py#dispatch_once` |
| K18 | outbox fresh | the dispatch's outbox dir is created new | script | `orchestrator/dispatch.py#dispatch_once` |
| K19 | containment verify | gitdir state, task and base HEAD, refs, sandbox status, base-tree hash, task .git file, work dir unchanged since setup | script | `orchestrator/workspace.py#verify` |
| K20 | reader did not write | inspector or seat left the task worktree status unchanged | script | `orchestrator/dispatch.py#dispatch_once` |
| K21 | dispatch timeout | the runner ends within timeout_s | script | `orchestrator/dispatch.py#dispatch_once` |
| K22 | runner exit and report | rc 0 and a report (or a result text written as one); a network error gets one retry, outside the cap | script | `orchestrator/dispatch.py#dispatch_once` |
| K23 | report file sane | report is a regular file, <= 1 MB | script | `orchestrator/workspace.py#read_report` |
| K24 | decision asked | a '## Decision needed' section with a real question | script | `orchestrator/escalation.py#asks_decision` |
| K25 | pass list numbered | pass list is a non-empty numbered list | script | `orchestrator/passlist.py#write_list` |
| K26 | pass list citations | spec_lint --cites FAILs in done-<n>.md that no build can cure | script | `orchestrator/passlist.py#bad_cites` |
| K27 | no nested repo | no .git entry below the worktree root before git add | script | `orchestrator/workspace.py#nested_repos` |
| K28 | no symlink or gitlink | diff base..head adds or changes no 120000/160000 mode | script | `orchestrator/build.py#trust_check` |
| K29 | guarded paths | no file matching tiers.GUARDED + GUARD_EXTRA (.sdkmanrc included), each base Gates row's entry script or a linked kit's target changed, but for a held path the task names in the container runtime (v450); pass list unchanged since round 0 | script | `orchestrator/build.py#trust_check`, `orchestrator/workspace.py#guarded` |
| K30 | ratchet | .specs/spec-kit.json changed only by tightening hygiene pins/long_lines/functions | script | `orchestrator/ratchet.py#check` |
| K31 | tick only | tasks.md is the base's with only task n ticked, mode unchanged | script | `orchestrator/build.py#tick_ok` |
| K32 | project gates | the base's Gates table, run by the base's gates.py in a gate container on a fresh export of head; a task round runs the rows its diff claims (`--scope`, v265) when the base's kit knows it; the base's .sdkmanrc JDK first, and with gate_docker a per-run rootless Docker sidecar | script | `orchestrator/gaterun.py#gates`, `kit/scripts/gates.py#main` |
| K33 | gate output sanity | no timeout, no docker env fault, output under the cap, export under the cap, rc 0 or 1, green ends in exactly one Gates block | script | `orchestrator/gaterun.py#gates`, `orchestrator/operations.py#tip_run` |
| K34 | reviewer depth | tiers.py --range on the worker's change (the pass list and the tasks.md tick put back as at base in a tier view commit, never pushed): the label's reviewer tier reached by `runners.inspector`'s model, else by the inspector's command on `runners.planner.model` (journal `review_depth`); neither: halt (tiers.py run twice) | script | `orchestrator/review.py#tier`, `orchestrator/review.py#tier_view`, `orchestrator/review.py#pick_runner` |
| K35 | reviewer input screen | scan_text masks flagged lines of the builder report and withholds it past a limit; a missing scanner halts (warns, does not block) | script | `orchestrator/review.py#screened` |
| K36 | LLM review verdict | inspector's verdict table: complete blockers send the task back a fix round | agent | `orchestrator/review.py#verdict`, `orchestrator/review.py#review` |
| K37 | reviewer edited nothing | review worktree status clean after the review | script | `orchestrator/review.py#review` |
| K38 | review table shape | one verdict table, header exact, 6 cells, severity blocker or advisory, no stray verdict rows; a shape fault gets one reformat | script | `orchestrator/review.py#parse_review`, `orchestrator/review.py#verdict` |
| K39 | blocker complete | a blocker row without Location, Evidence, Trigger or Consequence is read as an advisory, with a journal warning, as ready.py reads it (warns, does not block) | script | `orchestrator/review.py#complete`, `orchestrator/review.py#verdict` |
| K40 | sort_diff runs | kit sort_diff.py exits 0 | script | `orchestrator/assemble.py#pr` |
| K41 | gates block present | last gate output has a ### Gates block | script | `orchestrator/assemble.py#pr` |
| K42 | post text screen | scan_text (no allow-list), token shapes and hidden link definitions withheld; HOME read as ~; a missing scanner halts (warns, does not block) | script | `orchestrator/scan.py#pr_text`, `orchestrator/record.py#pr_text` |
| K43 | readiness | ready.py: Gates block vs base table, commit == head, Review block, rounds <= 2, Verification lines, tier | script | `orchestrator/assemble.py#pr`, `kit/scripts/ready.py#main` |
| K44 | Behaviour present | the last writer report has a ### Behaviour section with bullets (the backstop after the build's reformat) | script | `orchestrator/assemble.py#pr` |
| K45 | leak tripwire | no box/platform token, HOME, env_pass value or secret shape in any commit's patch | script | `orchestrator/publish.py#tripwire`, `orchestrator/scan.py#leak` |
| K46 | pr_body.check | summary-first parts, no placeholder, evidence, one VERDICT: CLEAN, gates line at head, reviewed at head | script | `orchestrator/publish.py#bar_check`, `kit/scripts/pr_body.py#check`, `kit/scripts/merge_bar.py#merge` |
| K47 | no force push | the task branch is not already on the remote at another head | script | `orchestrator/publish.py#push_platform` |
| K48 | platform stop | STOP file and specter:stop label before every platform write | script | `orchestrator/platform_gh.py#_go`, `orchestrator/platform_gh.py#check` |
| K49 | seat routing | routable (manager rung, not a factory defect, platform, container, claimed, set up, not pushed); release once; strict parse of the seat's call | script | `orchestrator/route.py#routable`, `orchestrator/route.py#released_once`, `orchestrator/route.py#consult`, `orchestrator/route.py#parse_call` |
| K50 | labels exist (organizer) | pick, escalated, follow-up, stop | script | `orchestrator/organize.py#run` |
| K51 | floor preflight | docker answers, box image (built once if default), gate image | script | `orchestrator/operations.py#preflight` |
| K52 | maintainer pick | newest labeled specter:pick event's actor is a listed maintainer, not a bot | script | `orchestrator/organize.py#picked` |
| K53 | story not held | no specter:escalated, or removed by a maintainer | script | `orchestrator/organize.py#held` |
| K54 | marker integrity | story marker fields well-formed; no bot PR without a marker | script | `orchestrator/organize.py#marker`, `orchestrator/organize.py#stage` |
| K55 | card guard | a card naming only hard guarded paths is skipped (held ones count as buildable in the container runtime) | script | `orchestrator/operations.py#card_guarded` |
| K56 | Spec: line | author is a maintainer; preconditions hold at the default tip | script | `orchestrator/organize.py#feature` |
| K57 | spec approval | spec PR merged by a maintainer, or a maintainer removed specter:escalated after another's merge; closed unmerged stops | script | `orchestrator/spec_review.py#approval` |
| K58 | story budget | before every agent run: the cost of this story's local journals stays under organize.story_usd, the host's under day_usd and month_usd; a run with no cost counts at its cap | script | `orchestrator/spend.py#refuse` |
| K59 | child outcome | rc 0 leaves a non-draft, unlabelled task PR; rc 1 released -> rerun once | script | `orchestrator/task_loop.py#run_tasks` |
| K60 | spec containment | exactly the 3 files of one new kebab feature folder, regular, absent at base, no orch/<f>/ branch | script | `orchestrator/spec_station.py#accept` |
| K61 | spec lint | the base's spec_lint on the draft, and every buildable task has a Touches bullet naming more than tasks.md; one fix dispatch | script | `orchestrator/spec_station.py#draft` |
| K62 | spec guard | not every buildable task is by-hand (a hard guarded path as a whole span of its Touches or its own tasks.md line) | script | `orchestrator/spec_station.py#guard_check`, `orchestrator/spec_station.py#by_hand` |
| K63 | bar PR state | open, not draft, base is not the default branch | script | `kit/scripts/merge_bar.py#merge` |
| K64 | provenance | Gates block holds at head against base's table; reviewed at == head or only clean base merges after it | script | `kit/scripts/provenance.py#check` |
| K65 | provenance head | provenance's printed head == REST head | script | `kit/scripts/merge_bar.py#merge` |
| K66 | PR unchanged | state, draft, base, sha, body unchanged between check and merge | script | `kit/scripts/merge_bar.py#merge` |
| K67 | merge confirmed | re-read: merged, at the checked head, into the checked base | script | `kit/scripts/merge_bar.py#land` |
| K68 | cleanup keep rules | the default, a fork, a worktree, another PR's head, a protected or moved tip keep the branch (warns, does not block) | script | `kit/scripts/merge_bar.py#cleanup` |
| K69 | landing audit | track.py --audit, worktree at merged head, __pycache__ in kit, gone branches | script | `kit/scripts/merge_bar.py#audited` |
| K70 | driver clone and PR shape | clone clean at origin/default, not the sandbox; PR open, task head, integration base | script | `tests/live/factory/line.py#check_clone`, `tests/live/factory/line.py#drive` |
| K71 | story tip conflict | git merge-tree of default tip and story tip has no conflict | script | `orchestrator/operations.py#tip_gates` |
| K72 | story tip gates | default branch's Gates on a fresh export of the tip, green, block ready at tip (ready.check_gates); result reused per tip | script | `orchestrator/operations.py#tip_gates`, `orchestrator/operations.py#tip_run` |
| K73 | story PR exists | a story PR is in the marker at close | script | `orchestrator/story_pr.py#close` |
| K74 | final review | the maintainer's review of the story PR | human | GitHub |
| K75 | spec approval (human act) | maintainer reads and merges the spec PR | human | GitHub, `orchestrator/spec_review.py#approval` |
| K76 | tier evidence | tiers.py --evidence: per tier eligible, hold or breach from Human-Findings, Fixes and revert trailers (warns, does not block) | script | `kit/scripts/tiers.py#evidence` |
| K77 | Behaviour bullets | the writer report has `- ` bullets under ### Behaviour; one reformat dispatch (a retry) when not, before any gate runs | script | `orchestrator/assemble.py#behaviour`, `orchestrator/build.py#build` |
| K78 | reformat keeps blockers | the reformatted review holds as many complete blockers as the report it replaces | script | `orchestrator/review.py#complete_blockers`, `orchestrator/review.py#verdict` |
| K79 | story seat | a manager-rung story hold that is no factory defect, on the container runtime, asks its seat once per stage; only a posted release unlabels the story | script | `orchestrator/organize.py#hold`, `orchestrator/spec_station.py#StorySeat` |
| K80 | re-review accounting | after a review left blockers, the next one reads the fix since it; each quoted blocker is listed again or closed with a `- closed:` line, else it becomes an unconfirmed advisory and is asked again (warns, does not block) | script | `orchestrator/review.py#scope`, `orchestrator/review.py#verdict` |
| K81 | spec send-back | the newest APPROVED or CHANGES_REQUESTED review by a listed maintainer asks for changes on the spec PR's head; at most two revisions per story | script | `orchestrator/spec_review.py#sent_back` |
| K82 | revision containment | the change from the spec branch's head is a non-empty edit (` M` or `M `) of the feature's three spec files only | script | `orchestrator/spec_station.py#accept_revision` |
| K83 | JDK toolchain | the root .sdkmanrc names a valid java id; it installs into the specter-jdk volume within its bound | script | `orchestrator/toolchain.py#jdk`, `orchestrator/toolchain.py#prep` |
| K84 | box paths | the task's design Touches name no path the box never writes (`orchestrator/workspace.py#BOX_REFUSES`: `.github/workflows` and what is under it) | script | `orchestrator/prepare.py#box_paths` |
| K85 | GitHub checks | every name in `organize.final.checks` has a check run at the story's tip, all of them completed with success | script | `orchestrator/final.py#read_checks` |
| K86 | proof | the check fails at the default branch's tip and passes at the story's | script | `orchestrator/proof.py#prove` |
| K87 | whole-story review | a complete verdict table with no blocker, on another model than the builder's, at the depth the tier asks for | agent | `orchestrator/final_run.py#FinalRun`, `orchestrator/review.py#parse_review` |
| K88 | ready at the tip | checks, proof, review and gates all name the current tip, pr_body.py check and provenance.py pass; a later commit makes a draft again | script | `orchestrator/final.py#Final` |
| K89 | fix limit | at most two fix tasks in a story, none on guarded files alone | script | `orchestrator/final.py#Final` |
