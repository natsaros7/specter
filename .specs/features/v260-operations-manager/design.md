# v260 Operations manager — Design

The seat becomes one organizer station, `orchestrator/operations.py`, mixed into `Organizer` like `StoryPR` and
`TaskLoop`. The organizer calls it at two points: **story start** (a floor preflight on every invocation, a card guard
in `choose()`, a spec guard in the spec station) and **story end** (the gate run at the integration tip, then cleanup
and the digest). Its routed-halt answer (`orchestrator/route.py`, v180) stays as it is. Two read-only modes go into the
kit's `track.py`, so a session gets the same stale report and digest in any repo.

Trust: task 4 produces a gate claim (the `### Gates` block of the story tip) and moves one gate-output check into a
shared function: built by hand on deep, reviewed deep and adversarially. Task 3 removes containers, work dirs and
branches on the maintainer's machine: built on deep, reviewed deep. Task 1 adds the preflight and two guards to
`organize.py` and `spec_station.py`: standard build, deep review. Task 2 is kit, read-only: standard. **Shell is the
controller's, by hand**: the builders write the exact lines into their PR and the controller pastes them (listed per
task in tasks.md). Task PRs merge into `story/operations-manager/integration` at the bar; the maintainer merges the
story PR.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `orchestrator/workspace.py#guarded` and `GUARD_EXTRA` (unchanged) | The base's `tiers.py` globs plus the orchestrator's own, in an isolated child | tasks 1 (spec guard; the card guard reuses `TIERS_CHILD`) |
| `orchestrator/core.py#touches` (unchanged) | A task's `- **Touches:**` bullet in design.md | task 1 |
| `orchestrator/gatebox.py` `rows`, `refusal`, `export`, `argv`, `run`, `disk_use` (unchanged) | The gate container on a fresh export of an exact sha, network none | task 4 |
| `orchestrator/gaterun.py#env_fault` and the checks in `Gates.gates` | A Docker fault is not a red gate; the output cap; exactly one block | task 4 |
| v250's merge-tree refusal (its head-run requirement) | `git merge-tree --write-tree BASE SHA` before any run; the same call, not a copy of `gates.py` | task 4 |
| v250's `gates.py --head` (the same requirement) | How every task PR of this story is gated, and the command the digest hands the session for a by-hand re-gate | every task, task 3 |
| `orchestrator/task_loop.py#journals` | The local journals of this story's runs | task 3 |
| `orchestrator/story_pr.py#screen` | Tracker text screened before it is posted | task 3 |

The seat does not call v250's handover script: that is for hand-run task PRs; factory task PRs tick themselves (#484)
and the story PR's body is the session's at the final review (`kit/playbooks/final-pr.md`).

## Approach ([REQ-V260-01] to [REQ-V260-12])

| Piece | Where | When | REQs |
|---|---|---|---|
| Floor preflight; the default box image built when missing | `orchestrator/operations.py` `preflight()`, one call in `Organizer.run` | every invocation, before `choose()` | [REQ-V260-01] [REQ-V260-02] |
| Card guard | `operations.py` `card_guarded()`, one test in `Organizer.choose` | a pick with no feature yet | [REQ-V260-03] |
| Spec guard | `orchestrator/spec_station.py` between the tripwire and `open_pr`; `organize.spec_step` stops the story | after the spec dispatch, before any push | [REQ-V260-04] |
| `--stale`, `--status` | `kit/scripts/track.py` (382 lines, budget 500) | by the seat at story end; by a session at any checkpoint | [REQ-V260-05] [REQ-V260-06] |
| Gate run at the integration tip | `operations.py` `tip_gates()`, first in `StoryPR.close` | stage `close`, before the fill | [REQ-V260-07] |
| Cleanup and digest | `operations.py` `story_end()`, after the fill, and at stage `review` until done | once per integration tip | [REQ-V260-08] [REQ-V260-09] |
| The seat on paper | roster, card, `organize.md`, `escalate.md`, org chart and its generator | with task 3 | [REQ-V260-10] |
| Live proof on a scratch copy; gates green, nothing else changed | `docs/evals/`, every task head | task 5; every task | [REQ-V260-11] [REQ-V260-12] |

### Story start

**Floor preflight** ([REQ-V260-01] [REQ-V260-02]). In `Organizer.run`, after `missing_labels` (the tracker read; the
token was minted when `Platform` was built) and before `choose()`, unless `--dry-run`:

1. `docker info` with the environment `line.py` passes (`DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`), timeout 15 s.
   No answer: `preflight: no Docker answers; fix: colima start factory, detached as docs/run-the-factory.md (Before the
   first run, step 1) shows, outside the agent's process tree (or set DOCKER_HOST to the profile's socket)` (#805).
2. `docker image inspect <box_image>`. Missing and equal to the default in `orchestrator/specter_run.py` (Q1 b): build
   it once with `docker build -t <box_image> <orchestrator>/container`, journal `preflight_built` with the wall time, and
   inspect again. A custom name, or a failed build: `preflight: image <name> missing; fix: docker build -t <name> ...`.
3. `gate_image` when set: inspect only, never built.

A refusal raises a `Refuse` the run turns into exit 2; nothing is written. Every invocation runs it, so a profile that
went down mid-story is caught at the next one, not by a hold.

**Card guard** ([REQ-V260-03]). In `choose()`, for a pick whose marker has no `feature` and whose body has no `Spec:`
line: the paths the card names are the backticked tokens and the bare tokens holding a `/` or a dotted extension, minus
URLs and `#n`. In a detached worktree of the default tip (as `at_main` makes one) the seat runs `workspace.TIERS_CHILD`
with `GUARD_EXTRA`. Every named path guarded: one bot comment, key `<n>-guarded`, edited in place:
`This card names only guarded paths (<paths>): the factory cannot build it. Deliver it by hand, or edit the card so the
change is outside them; the next run re-reads it.` The journal gets `organize_skip why=guarded`; `choose()` goes on. The
trust check itself (`orchestrator/build.py#trust_check`) is not touched: this only refuses earlier.
A backticked token with no `/` and no extension counts as named only when the guard reports it guarded (`CODEOWNERS`, `mvnw`);
an unguarded one such as `Makefile` or `run` is not named. So `Makefile` plus one guarded path is refused: counting every
backticked token literally would let symbols carry every card. The spec guard sends every backticked Touches token to the guard.

**Spec guard** ([REQ-V260-04]). In `SpecRun.run`, after `tripwire()` and before `open_pr()`: for each task in the new
`tasks.md` that is neither the story-PR task (`task_loop.story_task`) nor a decision task, the backticked paths of
`touches(design, n)` go through `self.guarded()`. All guarded: `SpecRun.run` raises `AllGuarded(lines)` with nothing
pushed; `Organizer.spec_step` sets the marker's `stopped`, posts one comment (key `<n>-guarded`), and returns stage
`stopped`. Some guarded: `open_pr` adds one line per such task to the body, above the maintainer's merge line.

### Story end

**Gate run at the tip** ([REQ-V260-07], Q3 b). First in `StoryPR.close`, before the retro input and the fill:

1. If a bot comment keyed `gates tip=<sha>` exists on the story PR, use it and run nothing.
2. `git merge-tree --write-tree <default tip> <integration tip>` in the owned clone; exit 1: `Held(..., BUILD, "rebase
   orch/<f>/integration onto the default branch")`, no gate run.
3. A detached worktree of the default tip is the base (the trusted `gates.py` and Gates table); `gatebox.rows` and
   `gatebox.refusal` as `orchestrator/prepare.py#check_gates` does; `gatebox.export` of the tip into the run's
   `gates/` folder; `gatebox.argv` and `gatebox.run` with the config's image, memory, CPUs and timeout; `disk_use`
   against `EXPORT_MAX`.
4. The output checks of `Gates.gates` (an env fault is a hold at the operations rung; output over the cap, an exit other
   than 0 or 1, or a green output not ending in exactly one block, is a hold at the maintainer rung). The one-block check
   moves out of `Gates.gates` into a module function in `gaterun.py` that both call: o6 keeps its result.
5. Green: the block goes on the story PR as one bot comment, fenced. Red: the block goes on, then
   `Held(..., BUILD, "read the gate output on the story PR; fix in a task")`.

`pr_body.py fill` at the final review takes the posted block as its gates file, so the session runs no gates by hand.

**Cleanup** ([REQ-V260-08]). After the fill, and at stage `review` while the marker's `cleaned` is not the tip sha:

| What | Found by | Removed with |
|---|---|---|
| Containers, networks and volumes | `docker ps -a`, `docker network ls` and `docker volume ls`, names `specter-<run id>-*`, run id one of `journals(s, f)`, pid not running | `docker rm -fv`, `docker network rm`, `docker volume rm` |
| A dead run's leftovers without a journal (#820) | the same lists and `docker volume ls`, a run id with no `journal/<run id>.jsonl` (resume row 12 has it deleted) and a pid not running | `docker rm -fv`, `docker network rm`, `docker volume rm` |
| Kept work dirs | `~/.specter-run/work/<run id>` for the same run ids | `git worktree remove --force` for each registered one, then `shutil.rmtree` |
| Local branches | `git branch --list 'orch/<f>/*'` in the sandbox, minus `integration` | `git branch -D` |
| Worktree registrations | the sandbox | `git worktree prune` |

The journals are never removed: the retro and the board read them. A pid that runs (`os.kill(pid, 0)` succeeds) keeps
everything of its run, so a parallel run later (#332) is safe; a reused pid only keeps more. Each removal writes one
journal line; a failure is a digest line, never a hold. Then the marker gets `cleaned: <sha>` (`FIELD` in
`organize.py` gains `cleaned`, a 40-hex sha, checked by `marker()` like the others).

**Digest** ([REQ-V260-09]). Same step, after cleanup: the orchestrator's own `kit/scripts/track.py`, as an isolated
child with the platform's environment (`GH_TOKEN` is the bot's token, which reads issues and PRs), runs `--status
--since <pick time> --repo <repo>` and `--stale 45m`. Posted as one bot comment, screened by `StoryPR.screen`, on
`organize.status_issue` when the config sets it, else on the picked card. The comment ends with the ask:
`- next: final review of #<story PR>; command: python3 .specs/kit/scripts/pr_body.py fill --pr <PR> --repo <repo>
--gates <the posted block, saved> --review <file>; default: it waits, nothing merges without you`.

### The kit modes ([REQ-V260-05] [REQ-V260-06])

`track.py --stale DURATION` and `--status [--since ISO]` use `gh api` REST lists only (`issues?state=open&labels=...`,
`pulls?state=open`, `pulls?state=closed&sort=updated`, `milestones`), never GraphQL and never the board: an App
installation token can read them, and they cost no GraphQL points. `--stale` matches an issue to its PRs by `#N` in a
PR's title or body. `--status` prints four sections (`Merged since`, `In flight`, `Waiting on you`, `Milestones`), one
line per item. Both exit 0 when the reads succeed, 2 on a gh failure.

## What each step costs and saves

Working rule 25: every check says what it removes. Times are estimates unless named as measured.

| Step | Adds | Saves |
|---|---|---|
| Floor preflight | about 0.5 s per invocation (two Docker calls), about 3 s per story over 6 invocations | a story hold, a label removal and a rerun (12-12 step-in 1; run 1 lost 18 s and a diagnosis) |
| Default image build (Q1 b) | 2 to 4 min once per Docker profile, then 0 | the same build by hand, plus the hold it ends today |
| Card guard | about 1 s per unstarted pick (a worktree and one child) | a spec dispatch (0.61 USD on 12-12), a maintainer spec merge and a decision task (step-in 2) |
| Spec guard | under 1 s inside the spec run | a maintainer spec merge on a story no task of which can be built |
| Gate run at the tip (Q3 b) | about 9 min in the container per story (v250's figure), inside `close` | the session's hand run of the same 9 min, its command, and a story PR whose head nobody gated reaching the maintainer |
| Cleanup | about 2 to 5 s per story | the hand cleanup after each story (24 kept work dirs today), working rules 18 and 20 done from memory |
| `--stale` in the digest | about 2 s (two REST lists) | stalls found late: 3 builders about 7 h each (12-10), #502's 24 h (#554) |
| `--status` in the digest | about 3 s (four REST lists) | 19 status questions a sprint and the hand-written replies (#555) |

## Decisions

### Q1 What does the preflight do when the box image is missing?
#583: a missing `specter-box:0.2` on the factory profile became a hold. The seat's card lets it decide a retry or a
restart alone (a two-way door).
- a: Refuse in one line with the build command — 0 s; no hold, but the session still builds the image by hand (a step-in, smaller than today's).
- b: Build the default image from `orchestrator/container` when missing, refuse anything else — 2 to 4 min once per profile, about 10 lines; the step-in disappears; a custom image is never built behind anyone's back.
- c: b, and start the factory Colima profile when no Docker answers — no step-in for a down profile either; a VM starts behind the maintainer's back, and reverses v250 Q3 a.
- recommended: b
- decided: b 2026-12-13 maintainer (#598)

### Q2 Where is a card on guarded paths caught?
#584: a card on the scratch copy cost a spec cycle and a maintainer merge before its guarded path showed.
- a: At the pick, from the paths the card names — 0 USD and about 1 s; a card that names no path, or names one loosely, slips through.
- b: In the spec station, from each task's Touches, before the spec PR — exact; still spends the spec dispatch (about 0.6 USD) on a card that names its paths plainly.
- c: Both — the pick refuses the plain cases at 0 USD, the spec station catches the rest before any push or merge; about 30 lines over two places.
- recommended: c
- decided: c 2026-12-13 maintainer (#598)

### Q3 Who gates the story PR's head?
The `### Gates` block at the integration tip is the session's today, at the final review. If a: task 4 drops and the
story is 5 tasks.
- a: The session, with v250's `gates.py --head <tip> --base origin/<default>`; the digest hands it the exact command — 0 code; one hand command and about 9 min per story; the story PR waits ungated.
- b: The seat at `close`, in the gate container on a fresh export of the tip, as task runs are gated, after v250's merge-tree check; the block posted on the story PR — about 40 lines reusing `gatebox`, a trust-layer task; the story PR arrives gated at its head; 9 min inside `close`.
- c: The seat calls `gates.py --head` on the host — the least code; runs the tip's own Gates table and scripts, which agents wrote, on the host, which the gate container exists to prevent.
- recommended: b
- decided: b 2026-12-13 maintainer (#598)

## Choices made here

| Choice | Why |
|---|---|
| One mixin, `operations.py`, not edits spread over `organize.py` | `organize.py` is at 329 lines; the seat's code reads as one card in one file, as `story_pr.py` does for the story PR |
| Preflight on every invocation, not only at the pick | about 0.5 s each; a profile that goes down mid-story is refused at the next invocation instead of held |
| "Ended" is a gone pid, not a journal's last event | an organizer journal has no closing event; a live pid keeps its run's things, so parallel runs later are safe |
| The digest's `--since` is the pick time | no new state; "what merged while this story ran" is the question the maintainer asks at a final review |
| `--stale` and `--status` in `track.py`, REST only | #554 and #555 name `track.py`; a session uses them in any repo; the bot token reads REST but not a user's board |
| Remote branches listed, not deleted | a delete is a new destructive platform write; GitHub's "delete head branch on merge" covers merged spec PRs |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One station at story start and end, kit modes for stale and status** | Floor faults refuse in one line; unbuildable cards stop before a merge; a gated, clean story end with a digest | One new module, two kit modes, a trust-layer gate run | Journal lines per check and removal; each piece reverts alone | — |
| A preflight script the session runs before `line.py` | No orchestrator change | A step the session forgets; nothing at story end | Hand-run, unlogged | The step-ins it should remove come back |
| A daemon that watches the floor | Faults found between runs | A process to run, stop and secure | A new long-lived thing to monitor | Organize has no daemon by design (v210) |

**Fit:** milestone 0.15.0, seat 1 of #597; every later story runs through both calls, and the gate run and cleanup are
what lets several builders (#332) share one floor. Verdict: prio.

**Reversibility and future look:** two-way doors. Each piece is one call site; reverting a task PR removes it. #327 can
add the Colima start and stop to the same preflight and story end. The digest's status issue can later carry a
scheduled post.

## Tests

- `orchestrator/tests/operations_test.py` (new, Python, run by one line at o30's head): preflight with a fake `docker`
  (no answer, image missing, build ok, build failing, custom image, dry run); the card's path reader; the cleanup
  selection (ended and live pids, the journal filter, branches); the digest comment's assembly.
- o30 to o32 (shell, the controller): the card guard and the preflight order in `Organizer.run` (o30), the spec guard
  (o31), the tip gate run, cleanup and digest at `close` (o32). Each new `# guard:` line names its case.
- `tests/track_test.py` (existing, run by G3 section 32): the `--stale` and `--status` cases with the fake gh.
- o6 unchanged by the one-block check's move.

## Rollout / rollback

Specter's factory gets the seat on the next release; installed projects get `track.py --stale` and `--status` through
the kit. New config: `organize.status_issue` (optional, an issue number). No installer change. Rollback: revert the
task PR; the controller's shell lines go with it.

## Spec and doc impact

`kit/roles/README.md` (Seat today), `kit/roles/operations-manager.md` (seat line, Inputs and outputs),
`kit/playbooks/organize.md` and `kit/playbooks/escalate.md` ("Until the code lands"), `kit/docs/org-chart.html`,
`docs/design/docs_diagrams.py` (ROSTER) and the org chart it renders, `docs/reference.md` (the two modes),
`orchestrator/README.md` (`organize.status_issue`), `orchestrator/config.example.json`, `CHANGELOG.md`.
