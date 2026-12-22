# v260 Operations manager: a story starts on a working floor and ends with the floor clean — Requirements

Status: Done 2026-12-18 (#648; Q1 b, Q2 c and Q3 b by the maintainer, see design.md Decisions)
Tracker: #597 (fill the org chart's seats), seat 1 of 6; folds in #583 (box image preflight), #584 (guarded card found
late), #554 (stale work) and #555 (status digest); part of #343, milestone 0.15.0. Related: #327 (Colima lifecycle),
#438 (the factory Colima profile). Branch `spec/v260-operations-manager`; story branch
`story/operations-manager/integration`. Size M: one new orchestrator station, two kit modes, a story-end gate run, the
seat's docs, a live proof and the story PR. Tasks 1, 3 and 4 touch `orchestrator/*` (guarded): delivered by hand.
Builds on v250 (#556, #557): it must be on `main` before the story branch is cut, so `gates.py --head` gates every
task here.

## Why

The v210 live proof (docs/evals/2026-12-11-v210-organizer-live.md, 2026-12-11/12) needed 5 step-ins. Two were floor
faults the operations manager owns, found only mid-story:

- **A missing box image became a story hold** (#583, step-in 1). Run 1 stopped after 18 s: the spec station's egress
  proxy could not start because `specter-box:0.2` was not on the `factory` profile. The organizer labelled the card
  `specter:escalated` at the operations rung, so a setup gap needed a label removal, a hand image build and a rerun.
- **A card on a guarded path was found after the spec merge** (#584, step-in 2). The card's change (on a scratch copy of specter) was in
  `orchestrator/escalation.py`, guarded by `orchestrator/workspace.py` (GUARD_EXTRA). The spec dispatch (0.61 USD),
  one maintainer merge and a decision task were spent before anyone saw that no task could be built.

The rest of the seat's card is done by hand today:

- **Cleanup.** Kept work dirs, worktrees, local `orch/*` branches and named containers stay until the session removes
  them; 24 kept work dirs sit in `~/.specter-run/work` on 2026-12-13. The memory rule "clean up worktrees and branches
  after landing" and working rules 18 and 20 are prose.
- **Stale work** (#554). Three builders about 7 h each on 12-10, three more stalls on 12-11, about 16 h inside the
  v200 proof, #502's 24 h from CLEAN to merge. Working rule 16 failed as prose.
- **Status** (#555). 19 status questions in one sprint; hand-written status replies.
- **The story PR's gates.** `orchestrator/story_pr.py#close` fills sections 3, 4, 6 and 8 and leaves the gates to the
  session's final review: a hand command and about 9 min per story, and a story PR that reaches "waiting: final review"
  with no gate run at its head.

What already exists and stays: the seat answers routed halts at the operations rung (`orchestrator/route.py#consult`,
v180); the token is minted before anything runs (`orchestrator/platform_gh.py#token`, exit 2); the tracker is read
before any write (`orchestrator/platform_gh.py#missing_labels`); the story budget holds at the Board rung
(`orchestrator/task_loop.py#budget`); every task's gates run on a fresh export of its exact head in the gate container
(`orchestrator/gaterun.py#gate_container`).

## User story

As the maintainer, I want the organizer to call the operations manager when a story starts and when it ends, so that a
floor fault refuses in one line before anything is spent, a card the factory cannot build never reaches a spec PR, and
every story ends gated at its head, with the floor clean and a status digest I read instead of asking.

## Requirements

Terms: **the seat** is the operations manager's code, `orchestrator/operations.py` (new). **An ended run** is a run whose process (the pid
at the end of its run id) no longer runs on this machine. **The digest** is the output of `track.py --status`.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V260-01] | **Floor preflight at story start.** Every organize invocation that is not a dry run SHALL, after the token and the label read and before it chooses a story, check with the environment the runs get: `docker info` answers; `docker image inspect` finds `box_image`, and `gate_image` when it is set. A failure SHALL print one line `preflight: <what failed>; fix: <exact command>` and exit 2, with no platform write, no label and no dispatch. The token and tracker checks stay where they are. | `orchestrator/tests/operations_test.py` with a fake `docker` and the fake `gh`: no Docker answers → exit 2, the line names `colima start factory`, the gh log holds no write; a custom `gate_image` missing → exit 2 naming it; `--dry-run` → no docker call. |
| [REQ-V260-02] | **The seat builds the box image it owns** (design.md Q1). When `box_image` is missing and is the orchestrator's default name, the seat SHALL build it once from the orchestrator's own `orchestrator/container`, journal `preflight_built` with the wall time, and check again; a failed build exits 2 with the build command. Any other missing image exits 2 naming it. The seat never starts or stops Colima (v250 Q3 a). | `operations_test.py`: the default image missing → one `docker build -t specter-box:<v> <orchestrator>/container` call, then the stage goes on; a second invocation makes no build call; the build failing → exit 2 with the command; a custom `box_image` missing → exit 2 and no build call. |
| [REQ-V260-03] | **A card on guarded paths is refused at the pick** (design.md Q2). At stage `spec`, before the spec station, the seat SHALL read the paths the card names (title and body: backticked tokens and tokens with a `/` or a file extension) and check them against the default branch's guarded globs (its `tiers.py` plus `GUARD_EXTRA`, in an isolated child, as the trust check does). When the card names at least one path and every named path is guarded, there SHALL be no dispatch: one bot comment on the card (edited in place) names the paths and the next action, the journal gets `organize_skip` with `why=guarded`, and the organizer goes on to the next pick. A card naming no path, or one unguarded path, goes on to the spec station. | `operations_test.py` and one o30 case: a card naming only `orchestrator/escalation.py` → no planner dispatch, one comment, exit 0 with no other pick; the same card plus `docs/x.md` → the spec station runs; editing the card to name only `docs/x.md` → the next invocation runs the spec station. |
| [REQ-V260-04] | **A spec whose every task is guarded opens no spec PR** (design.md Q2). In the spec station, after the spec is accepted and lints and before any branch is pushed, each task's design Touches (`orchestrator/core.py#touches`) SHALL be checked with the existing `orchestrator/workspace.py#guarded`. When every buildable task (not the story-PR task, not a decision task) touches a guarded path, nothing is pushed: the story is marked stopped with one comment naming the tasks and paths, and the run's work dir is kept as evidence. When some do, the spec PR body SHALL carry one line per such task: `Task N touches <paths>: a by-hand task (the factory halts it as guarded-task)`. | o31 case with the fake planner: a spec whose two tasks touch `orchestrator/x.py` → no `orch/<f>/*` ref on the remote, the marker has `stopped`, one comment; one task guarded of two → the spec PR body has one by-hand line naming that task. |
| [REQ-V260-05] | **Stale work in one command** (#554). `track.py --stale DURATION [--repo R]` (`45m`, `2h`) SHALL list, read-only, every open issue labelled `status: in progress` whose own update and every open PR naming it (`#N` in its title or body) are older than DURATION, and every open PR that is neither a draft nor labelled `specter:escalated` and is older than DURATION, one line each: number, title, quiet time, next action (ping, re-brief, or merge at the bar). It reads issues and PRs only (REST), never the board, so an App token works. It reports; exit 0 when the reads succeed, 2 on a gh failure. | `tests/track_test.py` (run by G3 section 32) with the fake gh: an in-progress issue with a 2 h old PR is listed at `45m`; one whose PR moved 10 min ago is not; a CLEAN 3 h old PR is listed with "merge at the bar"; a draft or labelled PR is not; a failing gh exits 2. |
| [REQ-V260-06] | **A status digest from the tracker alone** (#555). `track.py --status [--since ISO] [--repo R]` SHALL print, read-only: PRs merged since `--since` (default 24 h ago); in flight, each with its last activity (the `--stale` data, stale lines marked); waiting on the maintainer (open items labelled `specter:escalated` or `status: waiting on maintainer`), each with the `- next:` line of its newest bot comment when there is one; each open milestone's open and closed count. | `tests/track_test.py`: a planted repo gives one line per section in that order; `--since` drops an older merge; a waiting item shows its comment's `- next:` line; no board call in the gh log. |
| [REQ-V260-07] | **The story's tip is gated at its exact head** (design.md Q3). At stage `close`, before the fill, the seat SHALL run `git merge-tree --write-tree <default tip> <integration tip>`: a conflict posts one line on the story PR (rebase first) and holds at the build manager rung, with no gate run. Otherwise it SHALL run the default branch's Gates on a fresh export of the integration tip in the gate container, with the same refusal, export, run and output checks a task run uses, and post the `### Gates` block as one bot comment on the story PR keyed by the tip sha. A red block holds at the build manager rung. A rerun at the same tip reuses the comment and runs nothing. | o32 case with the fake docker: a green tip → one comment whose block names the tip sha, then the fill; a second invocation at the same tip makes no docker `run` call; a red gate → a hold at `build manager`, no fill; a tip that conflicts with the default branch → no docker `run` call, a hold. |
| [REQ-V260-08] | **The floor is clean when a story ends.** After the fill (stages `close` and `review`, once per integration tip, recorded as `cleaned: <sha>` in the story marker), the seat SHALL remove: every container named `specter-<run>-*` of an ended run of this story; every container, network and volume named `specter-<run>-*` for a run with no journal left whose process is gone (resume row 12 has the maintainer delete a dead run's journal, #820); every kept work dir of an ended run of this feature (the journals stay); the sandbox's local `orch/<feature>/*` branches except `integration`; the sandbox's stale worktree registrations (`git worktree prune`). Nothing of a run that has not ended is touched. A failed removal is a digest line, never a hold. Remote branches are listed, not deleted. | o32 case: two ended runs and one live run of the feature → the ended runs' containers and work dirs are gone, the live run's are kept, both journals stay; `orchestrator/tests/operations_end_test.py#StoryEndTest`: a dead run's leftovers without a journal go, a live run's stay; `git branch --list 'orch/<f>/*'` in the sandbox lists only `integration`; a second invocation removes nothing and posts nothing new. |
| [REQ-V260-09] | **The digest goes out when a story ends.** In the same step, the seat SHALL run the orchestrator's own `track.py --status --since <the pick time>` and `--stale 45m` with the platform's token and post one bot comment: on `organize.status_issue` when the config sets it, else on the picked card. It carries the digest, the cleanup counts and what was kept, and the final-review ask with its exact command and the default (working rule 23). | o32 case: with `status_issue` set the comment lands on that issue, else on the card; it holds the four digest sections, the cleanup counts and a line starting `- next: final review`; a track.py failure posts the cleanup part and one line saying the digest failed. |
| [REQ-V260-10] | **The seat is filled on paper too.** The roster's Seat today, the card's seat line, `organize.md` and `escalate.md` "Until the code lands", the org chart and its generator SHALL say: story start and story end in code, routed halts as before. The routed-halt answer is unchanged: `orchestrator/route.py` is not in the diff. | `sh tests/gates.sh --only G4` exits 0; `grep -c "routed halts only" kit/roles/README.md` prints 2 (the build and inspection seats); `git diff --stat origin/main -- orchestrator/route.py` is empty. |
| [REQ-V260-11] | **Live proof against 12-12.** One run of the v210 card flow on a scratch copy of specter (`tests/live/factory/README.md`), started with `line.py` only, SHALL count step-ins against the 5 of 2026-12-12, each by name. Planted on purpose: the box image removed from the profile before run 1 (it must be built or refused in one line, never held), and a first pick naming only guarded paths (it must be refused at 0 USD). | `docs/evals/` gets a dated eval with the step-in table: 0 by the session for faults the seat owns; the pick and the spec merge done by the maintainer; the planted image and guarded card each shown with its transcript; the cleanup counts and the digest comment linked. |
| [REQ-V260-12] | **Everything else stays as it is.** No new dependency; kit scripts stay Python 3.8 clean; the bar, the trust check and the gate container are reused, not changed; every gate green. | `sh tests/gates.sh --docker` exits 0 at every task head, run through `gates.py --head` from task 2 on. |

## Out of scope

- **Starting or stopping Colima** (#327): the session starts the factory profile for a wave (v250 Q3 a); the digest
  says when it is still up with nothing running.
- **Deleting remote branches**: the repository's "delete head branch on merge" setting covers merged spec PRs; the
  digest lists any `orch/<f>/*` head left.
- **#555's critical-path and docs-lag lines**: they need repo knowledge the tracker does not hold; they stay in #555.
- **The session's own subagents**: the seat removes box containers; agents a session spawned stay the session's
  (`kit/playbooks/parallel.md`).
- **Cost caps**: already in code (`orchestrator/task_loop.py#budget`); unchanged.
