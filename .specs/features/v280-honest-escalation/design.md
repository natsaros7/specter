# v280 Honest escalation — Design

One map decides where a stop goes, and it carries why. `escalation.KINDS` gains a default **cause** per kind; story holds
take a kind instead of a hand-picked rung, so a fault lands on the same rung in a task and at the story tip. A story hold at a
manager rung gets the same one seat dispatch a task halt gets. A factory defect never reaches a seat: it is held and filed.
Retries stop eating the round budget, the cap names the step that ran out, and a report's shape gets one reformat
dispatch instead of a halt. The spec station refuses tasks the factory cannot run before the spec PR opens.

Trust: every task touches `orchestrator/*`, which is guarded, so every task is built by hand on deep and reviewed deep.
Shell is the controller's: each builder writes the exact lines into its PR, the controller pastes them. No new seat, role,
station, config key or label. AGENTS.md: none. Task PRs merge into `story/honest-escalation/integration` at the bar; the
maintainer merges the story PR.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `orchestrator/escalation.py#rung` and `KINDS` | The one map: kind to category, action, evidence, rung; gains the cause | tasks 1 to 4 |
| `orchestrator/route.py#consult` and `#route` | One seat dispatch, the strict parse, the rung after the answer | task 2 |
| `orchestrator/route.py#routable` | Which halts reach a seat; gains the cause check | task 2 |
| `orchestrator/escalate.py#publish` | The held post on the PR or a bot issue | task 2 |
| `orchestrator/spec_station.py#setup` and `SpecRun` | A box with egress and worktrees at the default tip, the dispatch harness | tasks 2, 5 |
| `orchestrator/organize.py#hold` | The story's label and hold comment | tasks 1, 2 |
| `orchestrator/operations.py#tip_run` | The story tip's gate checks | task 1 |
| `orchestrator/dispatch.py#dispatch` and `#dispatch_once` | The retry, the cap, the containment check | tasks 3, 4 |
| `orchestrator/review.py#parse_review` and `#review` | The verdict table and the blocker rows | task 4 |
| `kit/scripts/ready.py#check_review` | The kit's reading of an incomplete blocker (advisory) | task 4 |
| `orchestrator/spec_station.py#by_hand`, `orchestrator/core.py#touches`, `orchestrator/task_loop.py#story_task` | Buildable tasks and their design Touches | task 5 |

## Approach ([REQ-V280-01] to [REQ-V280-08])

| Piece | Where | REQs |
|---|---|---|
| Cause in the map; `Held` takes a kind | `orchestrator/escalation.py`, `orchestrator/halt.py`, `orchestrator/task_loop.py#Held`, every `Held(` and decision `Halt(` site | [REQ-V280-01] [REQ-V280-02] |
| Story seat | `spec_station.StorySeat`, `orchestrator/organize.py#hold`, `prompts/manager.md` | [REQ-V280-03] |
| Factory defect | `orchestrator/route.py#routable`, `orchestrator/escalate.py#publish`, `orchestrator/organize.py#hold` | [REQ-V280-04] |
| Budget | `orchestrator/dispatch.py`, `orchestrator/passlist.py#pass_list`, two kinds | [REQ-V280-05] |
| Reformat | `prompts/reformat.md`, `orchestrator/review.py#review`, `orchestrator/build.py#build`, `orchestrator/assemble.py` | [REQ-V280-06] |
| Buildable tasks | `spec_station.unbuildable`, `orchestrator/spec_station.py#write`, `prompts/spec.md`, `fakes/specwrite.py` | [REQ-V280-07] |
| Docs, proof | README, playbook, how-it-works, CHANGELOG, `docs/evals/` | [REQ-V280-08] |

### The map with a cause ([REQ-V280-01] [REQ-V280-02], D1 to D3)

`KINDS[kind] = (category, action, evidence, rung, cause)`. `CAUSES = (FACTORY, ENVIRONMENT, SPEC, CORRECT, IMPOSSIBLE)` =
`("factory defect", "environment", "spec", "correct stop", "impossible task")`. `escalation.cause(kind, given, out_text="")`
returns `given`, else the kind's; for `gates` whose last red gate is a spec check (`escalation.spec_red`) it returns `spec`.

| Kind | Rung | Default cause |
|---|---|---|
| `infra`, `docker`, `preflight` | operations manager | environment |
| `gate-limit` | build manager | environment |
| `gates` | build manager | correct stop (spec when `spec_red`) |
| `budget-build` (new, task 3) | build manager | correct stop |
| `review` | inspection manager | correct stop |
| `budget-review` (new, task 3) | inspection manager | correct stop |
| `review-shape` | inspection manager | factory defect |
| `unexpected` | operations manager | factory defect |
| `tripwire` | maintainer | correct stop |
| `guarded-task` | maintainer | impossible task |
| `box-path` (#830, [REQ-V280-09]) | maintainer | impossible task |
| `decision` | board | none: each site names it |

`Halt(code, reason, kind=None, cause=None)`: code 1 with kind `decision` and no cause raises `ValueError` (a test-time
error; at run time `task.halt_of` turns it into `unexpected`). `.cause` is `escalation.cause(kind, cause)`.

The decision sites name their cause:

| Cause | Sites (function, reason) |
|---|---|
| spec | `orchestrator/build.py#build` (writer asks a decision); `orchestrator/passlist.py#write_list` (inspector asks; empty or unnumbered list); `orchestrator/spec_station.py#write` (spec_lint FAILs after the fix); `orchestrator/review.py#screened` (a bad `re:` line in a steering file at base) |
| environment | a kit script missing at base: `orchestrator/assemble.py#pr` (ready.py), `orchestrator/passlist.py#bad_cites`, `orchestrator/review.py#tier`, `orchestrator/spec_station.py#write`, `orchestrator/workspace.py#at_base`, `orchestrator/workspace.py#guarded`; the scanner missing: `orchestrator/record.py#pr_text`, `orchestrator/review.py#screened`; `orchestrator/review.py#tier` (reviewer model too shallow: config); `orchestrator/workspace.py#check_remote` (three sandbox remote refusals) |
| impossible task | `orchestrator/prepare.py#check_gates` (no Gates table at base; a row the box cannot run); `orchestrator/prepare.py#box_paths` and `orchestrator/build.py#build` (`box-path`: a path the box never writes, #830) |
| factory defect | `orchestrator/assemble.py#pr` (no Behaviour, the backstop; ready.py not ready); `orchestrator/publish.py#bar_check` (pr_body finding); `orchestrator/resume.py#recover` (a draft's recorded reason) |
| correct stop | `orchestrator/resume.py#escalation_row` (an escalated item holds the task); `orchestrator/resume.py#pr_rows` (row 9: closed PR, branch left) |

**Resume rows carry the cause** (they are dicts, raised later): `Resume.row(n, act, msg, kind=..., cause=...)`, and
`orchestrator/resume.py#resume` raises `Halt(1, d["msg"], kind=d["kind"], cause=d.get("cause"))`, so a rerun of a held
task keeps its reason instead of turning a missing cause into `internal error: ValueError`. Row causes: row 2 (an
escalated item holds the task) and row 9 (closed PR, branch left) `correct stop`; `Resume.unexpected` takes a cause too:
row 12 (an interrupted run with no recorded start time; with one it is row 12a, a reset, #785) `environment`, rows 8a and 14a `correct stop`, every other `unexpected` row keeps the kind's
`factory defect`. `post_row` (row 13) carries `cause` beside `category`, so `Escalate.repost` files a reposted factory
defect as one. The AST walk of REQ-V280-02 covers `row(..., kind="decision")` and `unexpected(...)` calls as well as
`Halt(` and `Held(`.

Builders confirm each function name against the code; a site this table misses gets the cause its reason names, listed in
the task PR. The pass list failing its citation check twice (`orchestrator/passlist.py#pass_list`, kind `review-shape`)
gets `cause="spec"`: its citations cite the spec, which the inspector cannot fix.

`Held(n, reason, kind, action, cause=None, seat=True)`: `.rung = escalation.rung(kind)`, `.cause` as for Halt;
`seat=False` (task 2) marks a hold no seat can change. The story holds:

| Site | Kind | Cause | Rung before → after |
|---|---|---|---|
| `orchestrator/organize.py#marker` (marker altered), `#stage` (marker gone), `#approval` (spec PR gone; merged by a non-maintainer), `#tip` (tasks.md missing) | `tripwire` | correct stop | maintainer → maintainer |
| `orchestrator/organize.py#feature` (the card's `Spec:` line fails) | `decision` | spec | maintainer → board |
| `orchestrator/organize.py#spec_step` (spec station halt) | `h.kind` | `h.cause` | `rung(h.kind)` → same |
| `orchestrator/task_loop.py#run_tasks` task exited 0 with no PR; `orchestrator/story_pr.py#close` (no story PR, branch not ahead) | `unexpected` | factory defect | maintainer → operations |
| `orchestrator/task_loop.py#run_tasks` task exited another code | `decision` | spec | board → board |
| `orchestrator/task_loop.py#move` live run; cannot move the sandbox; `orchestrator/story_pr.py` scanner, `gh pr create`, `gh pr edit`; `orchestrator/operations.py` merge-tree; tip gate container error | `infra` | environment | operations → operations |
| `orchestrator/task_loop.py#budget` (story over budget) | `decision` | correct stop | board → board |
| `orchestrator/operations.py#tip_gates` tip red; tip conflicts with the default branch | `gates` | correct stop | build → build |
| `orchestrator/operations.py#tip_run` no Gates table on the default branch | `decision` | impossible task | board → board |
| `orchestrator/operations.py#tip_run` timeout, export size, output cap | `gate-limit` | environment | maintainer → build |
| `orchestrator/operations.py#tip_run` environment fault | `docker` | environment | operations → operations |
| `orchestrator/operations.py#tip_run` exit neither 0 nor 1 | `unexpected` | factory defect | maintainer → operations |
| `orchestrator/operations.py#tip_run` green without one Gates block; block not ready at the tip | `tripwire` | correct stop | maintainer → maintainer |

Sinks: `orchestrator/escalate.py#escalate` writes `cause=` on the `escalated` line; `escalation.brief` and `safe_brief` print
`- cause: <cause>` under category; `orchestrator/organize.py#hold` writes `cause=` on `organize_held` and a `- cause:` line in the
comment.

### A story hold reaches its seat ([REQ-V280-03], D5)

```
organize.run ── Held h ──> hold(h, stage)
   rung(h.kind) in SEATS and h.cause != factory defect and plat and runtime container and not dry?
     no ──> label + comment (today)
     yes ─> released before for (repo, issue, stage)? ── yes ──> Board, note NOTE_ONCE, no dispatch
              no ──> StorySeat(cfg, plat, journal, n).ask(h, stage)   # own work dir <stem>-seat; SpecRun's box
                       ├─ writes escalation.story_brief(...) as <work>/escalation.md, then Route.consult(h, brief)
                       └─ any exception: (None, rung(h.kind), NOTE_FAILED), the hold below still posts
                 release ──> journal story_released (repo, issue, stage), bot comment (record), no label, run() returns 0
                 other   ──> label + comment at the answer's rung, the record or note quoted (route.Route.route's shape)
```

`StorySeat(SpecRun, Route)` in `orchestrator/spec_station.py`:

- **Its own work dir.** `self.work = STATE/work/<organizer journal stem>-seat` (and `base_wt`, `task_wt`, `reports`,
  `outbox` under it), so `SpecRun.setup`'s `outbox.mkdir` never meets a spec run's kept dir, and its cleanup removes only
  that dir: the `gates-<tip>.out` a tip hold names stays where `tip_run` wrote it. `review_wt` and `inputs` are None
  (`Dispatch.box` reads them); its templates hold `manager` (`prompts/manager.md`).
- **Brief first.** `ask` starts egress, runs `setup`, writes the story brief to `<work>/escalation.md` (so `fakes/manager.py`
  and `Workspace.verify`'s work listing see it, as in a task run), then `Route.consult`; it keeps the evidence and cleans
  its own dir.
- **Fails closed.** `organize.py#hold` calls `ask` inside a try: any exception, `setup`'s included, journals
  `manager_failed` and holds the story at `rung(h.kind)` with `NOTE_FAILED`; the label is set in a `finally` unless the
  seat's valid `release` was posted (a release sets no label), so no hold
  is lost.
- **Context.** For a stage after `spec`, `spec()` returns the feature's three spec files at the integration tip, so the
  seat's authority ("the approved design") is on the page; at the spec stage it is empty, as today.
- **The brief.** `escalation.story_brief(n, stage, h)` is What happened (category, cause, rung, the reason `clean`ed,
  capped and fenced as `brief` does: story reasons quote gh, git and agent output) and Do this for `story #<n>, stage
  <stage>`, without the task rerun command.
- **No seat for a cached outcome.** A red tip (cached per tip, `orchestrator/operations.py#tip_gates`) and a tip that
  conflicts with the default branch hold at the build manager with no seat: a rerun meets the same result, so a release
  would buy one deep dispatch whose only outcome is the Board. They carry `seat=False` on the `Held`.

`prompts/manager.md`: "A task halted" becomes "A task or a story stage halted"; a release of a stage reruns that stage
once. The release bound reads local journals for `story_released` with the same repo, issue and stage, as
`orchestrator/route.py#released_once` does (same shortcut comment). Unlike the task bound, which a maintainer reset
lifts, the story bound never lifts: a second hold of a released stage always goes to the Board. No new class of seat:
the three seats, their cards and the parse are unchanged.

### A factory defect is filed, never released ([REQ-V280-04], D4)

`orchestrator/route.py#routable` adds `and h.cause != escalation.FACTORY`; `orchestrator/organize.py#hold` skips the seat
the same way. In `orchestrator/escalate.py#publish`:

- **No PR.** The held post is already a bot issue; for a factory defect its title is `factory defect: <feature> task <n>`
  instead of `escalated:`. Same marker (`escalation`), so resume row 2 holds the task on it, as today.
- **A PR (a not-ready draft, a `bar_check` finding).** The PR gets its label and comment as today, and the defect is
  also filed as a bot issue with its **own marker obj `defect`** (key `task=<f>/<n> run=<id>`), titled as above, labelled `specter:follow-up`
  (an existing label: `create_issue` takes one), never `specter:escalated`. Resume (row 2's `find_issue(ESCALATED, "escalation", ...)`), `task_loop.py#hold_line` and
  `Escalate.repost` read only the `escalation` marker, so the filing never holds the task: removing the PR label (row 6)
  or a maintainer's close-and-delete (row 8) frees it as today. The filing is idempotent by `find_issue(None, "defect",
  key)`.

`orchestrator/organize.py#hold` files a story defect the same way: obj `defect`, key `story=<n> stage=<stage>
journal=<stem>`, title `factory defect: story #<n> (<stage>)`; the story issue's own label holds the story. One issue per
defect, not one per story. The issue goes to the run's repo.

### The budget ([REQ-V280-05], D6, D7)

`Dispatch.retries = 0` (class attribute; an instance counts its own). `dispatch_once(..., retry=False)`: a retry skips the
cap check and adds 1 to `self.retries`; the cap check is `self.dispatches - self.retries >= max_dispatches`.
`Dispatch.dispatch` drops its `capped` test: the network retry runs once with `retry=True`. `orchestrator/passlist.py#write_list` passes
`retry=True` for `passlist-cites`. At the cap: `Halt(1, "max_dispatches (N) reached before <role>", kind="budget-review"
if role == "inspector" else "budget-build")`. Two `KINDS` rows, category `AI-run budget spent`. The spec station's
`max_dispatches: 2` is unchanged. README's budget sentence says retries do not count.

### One reformat ([REQ-V280-06], D8, D9)

`prompts/reformat.md`: the role card, the fault, the old report fenced, the shape wanted, "write the whole report again to
REPORT; change no other file". It runs with `cwd` None (its outbox), `retry=True`. `dispatch_once`'s containment check
(`role == "inspector" or seat`) adds `template == "reformat"`, so a reformat that edits the task worktree halts `tripwire`.

- `orchestrator/review.py#review`: `parse_review(text)` raising `review-shape` gets one `reformat` dispatch (`review-<r>-reformat`,
  shape = `HEADER` and the six-cell rule); the second parse raises as today. **The reformat may not lose a blocker:**
  before it, count the original report's complete blocker rows (every line with a `|` whose first cell, list and quote
  markers dropped, reads `blocker`, as `kit/scripts/ready.py#check_review`'s `lead` rule reads them, inside or outside
  the table; complete = Location, Evidence, Trigger and Consequence all non-empty, and a row that does not split into 6
  cells counts as complete); when the reformatted table has fewer complete blockers, halt `review-shape` (cause factory
  defect). Counting complete blockers, not rows, closes the D8 path: a reformat that keeps a row but blanks its Evidence
  would turn it advisory at an equal row count. So a reformat can never turn a BLOCKED review into a CLEAN one. A blocker row with an empty Location,
  Evidence, Trigger or Consequence is an advisory, and the journal gets a `warning` naming its location; Fix may be empty.
  The comment above that loop changes to the kit's rule.
- `orchestrator/build.py#build`: after the writer dispatch's commit, trust check and decision check, `assemble.behaviour(report)` empty gets one reformat dispatch of the
  same role (`<template>-<r>-reformat`, shape = a `### Behaviour` section of `- ` bullets); still empty halts `unexpected`
  with cause factory defect, before the gates (after the trust check, so a planted trust path still halts `tripwire`, not a defect). This is stricter than today on purpose (D9):
  two misses in round 0 halt, where a later round could have supplied the section. `assemble.behaviour` is the regex `Assemble.pr`
  already uses, moved to a module function; `Assemble.pr` keeps its check as the backstop.

### Tasks the factory can run ([REQ-V280-07], D10)

`spec_station.unbuildable(tasks_md, design_md, f)`: for each buildable task (`spec_station.by_hand`'s rule: not the
story-PR task, not DECISION), a line when `core.touches(design_md, n)` is None (`task N: no "- **Touches:**" bullet under
"### Task N" in design.md`), or names no backticked path besides `.specs/features/<f>/tasks.md` and `tasks.md` (`task N:
Touches name only tasks.md, which the orchestrator ticks`). `SpecRun.write`: a draft whose spec_lint exits 0 but
`unbuildable` is not empty takes the FAIL path, the lines appended to the lint output the fix dispatch reads; after the fix,
either still failing halts as today (`decision`, cause spec). `prompts/spec.md` gains two rule bullets: each buildable
task's Touches go on a `- **Touches:**` bullet under `### Task N` in design.md, never only in tasks.md; no task whose only
work is to run or record the gates (each task PR carries the orchestrator's Gates block, and the story tip runs every
row), and a record-evidence step names a file the Builder edits and evidence it can produce. `fakes/specwrite.py` writes a
design Touches for its tasks.

## What each step costs and saves

| Step | Adds | Saves (Removes:) |
|---|---|---|
| Cause per kind | one field, one journal key | the hand triage of each halt's cause (11 of 18 were defects, #688) |
| Story seat | one deep dispatch per story hold at a manager rung (~0.3 USD) | a person's step-in for a flaky tip gate or an infra hold |
| Factory defect filed | one issue per defect | a defect released as fine (R3 run 3, finding 2) |
| Retries outside the cap | none | a Board halt for a round-2 review a retry used up |
| Reformat | one light or deep dispatch per slip | a whole halted task after its gates and reviews were paid |
| Buildable-task check | one regex pass per spec | a factory run on a task it cannot do (25 min, #661) |

## Decisions

| # | Decided (2026-12-18, planner on the maintainer's delegation, #686) | Rejected |
|---|---|---|
| D1 | `Held` takes a `KINDS` key: one map | a second rung table for story holds kept equal by a test |
| D2 | Tip gate faults take the task run's rungs (`gate-limit` to the build manager) | moving the task's `gate-limit` to the maintainer: a timeout is a task's to fix, a seat may release a flaky one |
| D3 | A default cause per kind; `decision` sites name theirs | a cause on every Halt call; a cause guessed from the reason text |
| D4 | A factory defect consults no seat and is filed as an issue | consult the seat, then refuse its release: a paid dispatch whose release is thrown away |
| D5 | The story seat reuses `SpecRun`'s box and `Route.consult`; release reruns the stage once | a new story-seat station; unbounded releases |
| D6 | Retries outside the cap; the cap stays 1 to 7 | raising the cap to 9: two retries still spend it, and it hides a retry storm |
| D7 | The cap halts `budget-build` or `budget-review` by role | keep `decision`; reuse `gates`/`review`, whose categories say "after the cap" falsely |
| D8 | An incomplete blocker is an advisory, as the kit reads it | the kit halts too (changes every session's bar); a reformat for it (pays for what the kit accepts) |
| D9 | The Behaviour check right after each build, one reformat | keep the assemble check only: found after the gates and reviews are paid |
| D10 | The buildable-task check in the spec station, fed to its lint-fix dispatch | a spec_lint rule: fails v220, v250 and v270 in this repo and every session that keeps Touches in tasks.md |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One map with a cause, story seats, retries outside the cap, one reformat** | Every stop names a cause and its owner; seats see story holds; fewer Board halts | ~200 orchestrator lines, one prompt, shell cases moved | `cause=` on every `escalated` and `organize_held` line; `story_released`; per-task revert | — |
| Do nothing | No change | 11 of 18 halts misfiled; story holds always wait for a person; retries cost a review | — | The v1 goal (#686) needs honest seats |
| Cause by an AI triage dispatch per halt | Reads any reason | A dispatch per halt; its verdict is a claim to check | Another agent to cap | The kind already knows the cause in most cases |

**Fit:** v1 (#686), part of #504; no new seat or role. Verdict: must.

**Reversibility and future look:** two-way doors. Each task reverts alone; the journal keys are additive. v266 (#682) can
merge the two gate-output checks once their kinds agree.

## Tests

- `orchestrator/tests/route_test.py`: the map's causes; the `decision` cause rule (AST walk over `orchestrator/*.py`);
  `routable` false for a factory defect; the factory-defect issue with a fake platform.
- `orchestrator/tests/operations_test.py`: every `Held(` takes a kind (AST walk); `hold` journals and posts the cause; the
  story seat with `fakes/manager.py` (release, once, board, Board rung, dry run, a red tip with no seat); a spec-stage hold
  whose seat setup raises still labels the story at its rung; the tip output named in the hold survives the seat's
  cleanup; the story factory-defect issue (two defects of one story file two issues);
  `spec_station.unbuildable`; the README's routing text.
- `orchestrator/tests/operations_tip_test.py`: tip timeout, cap and export at the build manager, exit 2 at operations.
- `orchestrator/tests/dispatch_test.py`: the budget cases.
- `orchestrator/tests/review_test.py`: reformat, the incomplete blocker, the writer Behaviour reformat; two blocker rows,
  one outside the table, reformatted to none, halt `review-shape`; a builder reformat that edits the task worktree halts
  `tripwire` (the inspector case is already true today, so it is not red first).
- `orchestrator/tests/resume_test.py`: rows 2 and 9 carry `cause="correct stop"` and `resume()` raises with it; a
  factory-defect filing on a PR does not match row 2, and a maintainer's close-and-delete reaches row 8.
- AST walks (REQ-V280-01, 02): `tip_run`'s `hold` lambda is inlined, or the walk accepts its parameter.
- Shell, the controller: `sections/organize.sh` o30 (tip holds' rungs), `sections/escalate.sh` o22 (the kinds loop, run22
  b's `max_dispatches`), `sections/review.sh` o5 (the `incomplete` cases now pass as advisories; the malformed case answers
  a reformat), `sections/publish.sh` o14 (no Behaviour now halts before any push). Each new guard line names its case.

## Rollout / rollback

On the next factory run; no config key, no label, no installer change. A project's journal gains `cause`. Rollback:
revert the task PR; the controller's shell lines go with it.

## Spec and doc impact

`orchestrator/README.md` (Routing by rung: cause, story holds, factory defects; the `Categories:` list and the kinds
table gain the cause column and `AI-run budget spent`; the budget sentence),
`kit/playbooks/escalate.md` (the factory paragraph), `docs/how-it-works.md` (the seats sentence), `CHANGELOG.md`. The
org chart (`docs/img/org-chart.svg`, `kit/docs/org-chart.html`) draws seats and reporting lines, not routing: unchanged.
`kit/docs/pipeline.md`, `kit/docs/model-routing.md` and `kit/docs/review-loop.md` (whose severity table already reads an
incomplete blocker as advisory) need no change. `.specs/features/v263-factory-quick-wins/requirements.md` marks
v263 requirement 06 superseded by REQ-V280-05 (task 3). **Not in this story:** `docs/img/ladder.svg` ("a seat in code answers a
routed halt in a specter-run") and `docs/overview/factory-flow.svg` ("the three manager seats answer their rung's
halts") go stale with task 2; v290 (docs truth) regenerates every diagram from the code, so they are left to it.
No `domains/` file.

## Tasks

Order: 1; then 2 and 3; then 4 (after 3: the reformat is a retry dispatch) and 5 (after 2: both edit `orchestrator/spec_station.py`);
then 6. The full task text is in tasks.md.

### Task 1
- **Touches:** `orchestrator/escalation.py` (`KINDS`, `CAUSES`, `cause`, `brief`, `safe_brief`), `orchestrator/halt.py`,
  `orchestrator/task_loop.py` (`Held` and its sites), `orchestrator/organize.py` (its `Held` sites, `hold`),
  `orchestrator/operations.py` (`tip_gates`, `tip_run`), `orchestrator/story_pr.py`, `orchestrator/escalate.py`
  (`escalate`), the decision sites in `orchestrator/assemble.py`, `orchestrator/build.py`, `orchestrator/dispatch.py`,
  `orchestrator/passlist.py`, `orchestrator/prepare.py`, `orchestrator/publish.py`, `orchestrator/record.py`,
  `orchestrator/resume.py` (`row`, `unexpected`, `post_row`, `resume`, the row causes), `orchestrator/review.py`,
  `orchestrator/spec_station.py`, `orchestrator/workspace.py`; `orchestrator/tests/resume_test.py`;
  `orchestrator/tests/route_test.py`, `orchestrator/tests/operations_test.py`, `orchestrator/tests/operations_tip_test.py`;
  `orchestrator/tests/sections/organize.sh` (the controller).

### Task 2
- **Touches:** `orchestrator/spec_station.py` (`StorySeat`), `orchestrator/organize.py` (`hold`, `run`),
  `orchestrator/operations.py` (`tip_gates`: `seat=False`), `orchestrator/task_loop.py` (`Held`'s `seat`),
  `orchestrator/resume.py` (`post_row`'s cause), `orchestrator/tests/resume_test.py`,
  `orchestrator/route.py` (`routable`), `orchestrator/escalate.py` (`Escalate.publish`), `orchestrator/escalation.py`
  (`story_brief`), `orchestrator/prompts/manager.md`, `orchestrator/tests/operations_test.py`,
  `orchestrator/tests/route_test.py`, `orchestrator/README.md` (Routing by rung), `kit/playbooks/escalate.md`,
  `docs/how-it-works.md`.

### Task 3
- **Touches:** `orchestrator/dispatch.py` (`Dispatch`, `dispatch`, `dispatch_once`), `orchestrator/passlist.py`
  (`pass_list`, `write_list`), `orchestrator/escalation.py` (two `KINDS` rows), `orchestrator/tests/dispatch_test.py`,
  `orchestrator/README.md` (the budget sentence), `.specs/features/v263-factory-quick-wins/requirements.md` (v263 requirement 06
  marked superseded), `orchestrator/tests/sections/escalate.sh` (the controller).

### Task 4
- **Touches:** new `orchestrator/prompts/reformat.md`, `orchestrator/review.py` (`review`), `orchestrator/build.py`
  (`build`), `orchestrator/assemble.py` (`behaviour`, `pr`), `orchestrator/dispatch.py` (`dispatch_once`'s containment
  check), `orchestrator/tests/review_test.py`, `orchestrator/README.md` (one line),
  `orchestrator/tests/sections/review.sh` and `orchestrator/tests/sections/publish.sh` (the controller).

### Task 5
- **Touches:** `orchestrator/spec_station.py` (`unbuildable`, `write`), `orchestrator/prompts/spec.md`,
  `orchestrator/fakes/specwrite.py`, `orchestrator/tests/operations_test.py`, `orchestrator/tests/sections/organize.sh`
  (the controller: o31's `good`-mode cases).

### Task 6
- **Touches:** new `docs/evals/<date>-v280-honest-escalation.md` (dated the day it runs), `CHANGELOG.md`; a scratch
  copy of specter (rebuilt from the integration tip as in `tests/live/factory/README.md`).

### Task 8
- **Touches:** `orchestrator/organize.py` (`hold`; `tip` moves out), `orchestrator/task_loop.py` (`tip`, `run_tasks`,
  `hold_line`), `orchestrator/escalate.py` (`post_escalation`, `publish`), `orchestrator/tests/operations_seat_test.py`,
  `orchestrator/tests/route_test.py`.
- The story hold's journal line moves after the seat's route, so it names the rung the comment went to; a dry run, which
  routes nothing, keeps the kind's own, and so does a kill during the seat (`SystemExit` passes `ask`'s `except Exception`),
  written in `hold`'s `finally`. The task's post journals its feature and number, the issue URL it got back from
  `gh issue create` and the routed rung, and the holds comment trusts the task's own line for a task held in the same pass
  (a reused pid can find another run's journal, so the feature and number must match). In the live run a list read ten
  seconds after the post found nothing; the cause was not confirmed, and the journal needs no read. Older holds, and a
  comment on a PR, are looked up as before.

### Task 9
- **Touches:** `orchestrator/task_loop.py` (`Held`), `orchestrator/operations.py` (`tip_run`), `orchestrator/escalation.py`
  (`story_brief`, `spec_red`), `orchestrator/review.py` (`complete_blockers`), `orchestrator/organize.py` (`LABELS`),
  `orchestrator/prepare.py`, `orchestrator/platform_gh.py` (`STOP`), `orchestrator/fakes/specwrite.py`,
  `orchestrator/tests/sections/organize.sh` (o31q) and the unit tests named in REQ-V280-11.
- The seat's box mounts its own work dir, not the run's, so a tip hold's output reaches the seat only through the brief.
  `spec_red` drives three things: the cause, the brief's "edit the spec" advice and the repeat-round exemption in
  `task.py`; gates.py's block is the one part of the output no gate command writes after, but its scope line quotes paths
  and a passing row quotes the gate's last output line, so only the rows count, each read with the shortest label. The host runtime's
  ignored-file check after a reformat (`git status --ignored` for the task worktree) is left out: no unit harness takes a
  real snapshot, so its red test needs a new fake mode and fixture, and the container runtime gates a fresh export.
