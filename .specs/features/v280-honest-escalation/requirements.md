# v280 Honest escalation: one rung map, a cause on every halt, no paid-for format halts — Requirements

Status: Done 2026-12-18 (story PR to main; live proof in `docs/evals/2026-12-18-v280-honest-escalation.md`; D1 to D10 decided by the
planner on the maintainer's delegation, #686; see design.md Decisions)
Tracker: #687 (one failure-to-rung map), #688 (a cause on every escalation; no release of a factory defect), #689 (a
format slip gets one reformat), #690 (the AI-run budget has slack; #261 item 3), #654 (the spec station writes task
Touches in tasks.md), #661 (the spec station writes tasks a factory box can't do). Part of #504, v1 (#686): lean the
factory out and make it usable on the maintainer's own GitHub repos. Branch `spec/v280-honest-escalation`; story branch
`story/honest-escalation/integration`. Size M: no new seat, role or station. Every task touches `orchestrator/*`
(guarded), so every task is built by hand.

## Why

Read at `840a001` (main, 2026-12-18) against the code trace `~/.specter-run/audit-2026-12-18/task-lifecycle.md`
(observations 1, 3, 4 and 10), each line checked again in this tree.

- **Two rung maps.** A task halt names a kind and `orchestrator/escalation.py#rung` maps it through `KINDS`; a story
  hold (`orchestrator/task_loop.py#Held`) names its rung by hand at every raise site. The same fault lands on
  different rungs (pinned at `840a001`):

  | Fault | Task gate run | Story tip gate |
  |---|---|---|
  | Timeout | build manager, `orchestrator/gaterun.py` (line 44 at `840a001`) | maintainer, `orchestrator/operations.py` (line 235 at `840a001`) |
  | Output over the cap | build manager, `orchestrator/gaterun.py` (line 54 at `840a001`) | maintainer, `orchestrator/operations.py` (line 240 at `840a001`) |
  | Exit neither 0 nor 1 | operations manager, `orchestrator/gaterun.py` (line 56 at `840a001`) | maintainer, `orchestrator/operations.py` (line 242 at `840a001`) |

- **Story holds never reach a seat.** Only a task run consults a seat (`orchestrator/route.py#routable`,
  `orchestrator/escalate.py#escalate`). `orchestrator/organize.py#hold` labels the story and comments for a person,
  whatever the rung.
- **No cause, and a release can hide a defect.** The `escalated` journal line carries category, kind and rung
  (`orchestrator/escalate.py`, lines 21-22 at `840a001`), never whether the factory, the environment, the spec or the
  task was at fault. About 11 of 18 recorded halts were factory or environment defects (#688). A seat may release any
  halt of its rung (`orchestrator/route.py#release`); the one live release hid a defect (R3 run 3, finding 2).
- **`decision` hides most causes.** 27 raise sites use `kind="decision"`: a missing kit script at the base, a sandbox
  remote, a reviewer model too shallow, a Gates table the box cannot run, the bar's own refusal of the factory's PR text,
  a spent budget. All go to the Board under one category.
- **Format slips are fatal and late.** A malformed verdict table halts at once (`orchestrator/review.py#parse_review`);
  so does a blocker row with an empty cell (`orchestrator/review.py`, lines 127-129 at `840a001`). A writer report
  without `### Behaviour` is found only in assemble (`orchestrator/assemble.py`, lines 157-158 at `840a001`), after
  every gate and review was paid.
- **Kit and factory disagree on an incomplete blocker.** The kit reads a blocker missing Location, Evidence, Trigger or
  Consequence as an advisory with a warning (`kit/scripts/ready.py#check_review`; `kit/docs/review-loop.md`, the
  severity table). The factory halts it as `review-shape` and also requires Fix.
- **The budget has no slack.** `max_dispatches` defaults to 7 and is capped at 7 (`orchestrator/core.py`, lines 115-117
  at `840a001`): exactly the pass list, three builds and three reviews. The pass-list citation retry
  (`orchestrator/passlist.py`, lines 27-29 at `840a001`) or a network retry (`orchestrator/dispatch.py`, lines 56-67 at
  `840a001`) spends one, so the round-2 review cannot run, and the cap halts as `kind="decision"` to the Board
  (`orchestrator/dispatch.py`, lines 73-74 at `840a001`). v263 made a network fault at the cap stay infra (v263
  requirement 06); the retry is still lost.
- **The spec station writes tasks the factory cannot run.** v260 run 10: task Touches written in tasks.md only, so
  `orchestrator/core.py#touches` returned none and the pass-list check failed open (#654). v260 run 11: a task whose
  only work was to run `gates.sh --docker` and record the result in tasks.md, which the box cannot run and the run rules
  forbid editing (#661). Nothing in `orchestrator/spec_station.py#write` checks either.

## User story

As the maintainer running the factory on my own repos, I want every stop to name its true cause and reach the rung that
owns it, story stops included, with no seat waving a factory bug through and no halt for a report's shape, so that what
reaches me is a real decision and every factory bug becomes an issue.

## Requirements

Terms: **the map** is `escalation.KINDS`. **A cause** is one of `factory defect`, `environment`, `spec`, `correct stop`,
`impossible task` (`escalation.CAUSES`). **A manager rung** is the build, inspection or operations manager
(`route.SEATS`). **A retry dispatch** is the network retry, the pass-list citation retry or a reformat dispatch.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V280-01] | **One map for task halts and story holds.** `Held(n, reason, kind, action, cause=None)` SHALL take a key of `KINDS`, never a rung, and its rung SHALL be `escalation.rung(kind)`. The story tip's gate checks SHALL use the kinds the task gate run uses for the same fault: timeout, output cap and export size `gate-limit`; an environment fault `docker`; a gate container error `infra`; an exit neither 0 nor 1 `unexpected`; a green output without one Gates block `tripwire`; red `gates`. Every other hold keeps its rung except those design.md's hold table moves. | `orchestrator/tests/operations_tip_test.py`: a tip timeout, output cap and export size hold at the build manager, an exit 2 at the operations manager, a red tip at the build manager; `orchestrator/tests/operations_test.py`: an AST walk of `orchestrator/*.py` finds every `Held(` call's third argument is a `KINDS` key or `h.kind`, and no `Held(` passes a rung constant. |
| [REQ-V280-02] | **A cause on every halt and hold.** Each `KINDS` entry SHALL carry a default cause from `CAUSES`; `decision` SHALL have none, so every `Halt(1, ..., kind="decision")` and `Held(..., "decision", ...)` names `cause=`. `Halt` and `Held` SHALL expose `.cause` (the given one, else the kind's). Resume rows SHALL carry their cause in the row dict and `resume.resume` SHALL raise with it, so a rerun of a held task keeps its reason. The `escalated` and `organize_held` journal lines, escalation.md's What happened, the held post and the story's hold comment SHALL carry `cause`. | `orchestrator/tests/route_test.py`: every `KINDS` cause is in `CAUSES` or None for `decision` only; an AST walk finds `cause=` on every decision Halt, Held and resume row; `orchestrator/tests/resume_test.py`: a rerun under row 2 and under row 9 halts `decision` with cause `correct stop`, never `unexpected`; `escalation.brief` for an `infra` halt holds `- cause: environment`; a `Halt(1, "x", kind="decision")` without a cause raises `ValueError`; `orchestrator/tests/operations_test.py`: `organize.hold` journals and posts `cause`. |
| [REQ-V280-03] | **A story hold at a manager rung reaches its seat.** When a `Held` has a manager rung, a cause other than `factory defect`, the platform, the container runtime and not `--dry-run`, the organizer SHALL consult that rung's seat once through `route.Route.consult`, on a box set up as the spec station's (`spec_station.SpecRun`) in its own work dir, with the story brief written there before the dispatch; any failure of the seat SHALL still hold the story at its rung (fail closed), and only a posted valid release leaves the story unlabelled, and the seat's cleanup SHALL leave the tip gate output the hold names. A red or conflicting tip consults no seat. `release` SHALL journal `story_released` (repo, issue, stage), post the record as one bot comment on the story issue, set no label and exit 0, so the next invocation reruns the stage. `board`, `maintainer`, an invalid answer or a failed seat SHALL hold the story at the rung the answer names (as `route.Route.route`), the record or note in the hold comment. A stage of a story a seat released once SHALL go to the Board with no dispatch; that bound never lifts. | `orchestrator/tests/operations_test.py`, with a fake seat (`fakes/manager.py`) and a fake platform: a tip timeout with `release` journals `story_released`, posts one comment, sets no label, returns 0; the same hold again dispatches nothing and holds at the Board; `board` labels the story with rung board; a Board-rung hold, a red tip and a `--dry-run` hold dispatch no seat; a spec-stage hold whose seat setup raises still labels the story at its rung; the tip output survives the seat's cleanup. |
| [REQ-V280-04] | **A factory defect is never released; it is filed.** A halt or hold whose cause is `factory defect` SHALL dispatch no seat (`route.Route.routable` false; the organizer skips the seat) and SHALL be held at its rung. Its escalation SHALL be filed as a bot issue titled `factory defect: <feature> task <n>` (a story: `factory defect: story #<n> (<stage>)`). With no task PR that issue is the held post; with one, it is a filing under its own marker obj `defect`, labelled `specter:follow-up`, which resume, the holds comment and the repost never read, so it never holds the task. | `orchestrator/tests/route_test.py`: an `unexpected` halt is not routable, an `infra` halt is; with a fake platform, a factory-defect halt with an open task PR labels and comments the PR and creates one `defect` issue with that title; a rerun creates no second issue; `orchestrator/tests/resume_test.py`: after that filing, a maintainer's close-and-delete reaches row 8, not row 2; `orchestrator/tests/operations_test.py`: a story hold of kind `unexpected` creates the issue and consults no seat; two defects of one story file two issues. |
| [REQ-V280-05] | **The budget has slack, and running out is not a decision.** A retry dispatch SHALL count in `dispatches` and the cost but not toward `max_dispatches`; the network retry SHALL run once also at the cap (superseding v263 requirement 06, no retry at the cap). A dispatch refused at the cap SHALL halt with kind `budget-build` (the builder or planner; build manager) or `budget-review` (the inspector; inspection manager), category `AI-run budget spent`, cause `correct stop`. | `orchestrator/tests/dispatch_test.py`: under cap 7, a pass list, a citation retry, a network retry, three builds and three reviews all run; cap 2 refusing a review halts `budget-review` at the inspection manager, refusing a build halts `budget-build` at the build manager; a network fault at the cap retries once; no path raises `decision` for the cap. |
| [REQ-V280-06] | **A format slip gets one reformat dispatch.** A `review-shape` fault of `parse_review` SHALL get one inspector dispatch on the `reformat` template (the fault named, the report quoted, its outbox as cwd, the task worktree unchanged or tripwire), parsed again; a second fault halts `review-shape` (cause `factory defect`), and so does a reformatted table with fewer complete blockers than the original report held (inside or outside its table; a row that does not split into 6 cells counts as complete), so a reformat never turns BLOCKED into CLEAN, also not by blanking a cell. A writer report with no `### Behaviour` bullet SHALL get one reformat dispatch of the same role after its build's commit, trust check and decision check (a tripwire or a decision outranks it), before the gates; a second miss halts `unexpected` (cause `factory defect`). A blocker row missing Location, Evidence, Trigger or Consequence SHALL be an advisory with a journal warning, as `kit/scripts/ready.py#check_review` reads it; an empty Fix cell is allowed. | `orchestrator/tests/review_test.py`: a malformed table then a valid one runs one reformat and returns the verdict; two malformed halt `review-shape`; two blocker rows, one outside the table, reformatted to none halt `review-shape`; a reformat that keeps a blocker row but blanks its Evidence halts `review-shape`; a blocker with no Evidence is an advisory and the task goes on; a builder reformat that edits the task worktree halts `tripwire`; a writer report without Behaviour then with it runs one reformat before the gates; twice without halts before any gate run (no `gate-*.out`). |
| [REQ-V280-07] | **The spec station writes tasks a factory box can run.** After spec_lint passes on a draft, the spec station SHALL check every buildable task (not the story-PR task, not a DECISION task): design.md has `### Task N` with a `- **Touches:**` bullet that names a backticked path other than the feature's own `tasks.md`. A failing task SHALL be treated as a spec_lint FAIL (one fix dispatch with the problem lines, then `Halt` kind `decision`, cause `spec`). The spec prompt SHALL name the design.md bullet as the one place for Touches and forbid a task whose only work is to run or record the gates. | `orchestrator/tests/operations_test.py`: `spec_station.unbuildable(tasks, design, f)` gives one line per task for Touches only in tasks.md, Touches naming only tasks.md, and no `### Task N`; none for the story-PR task, a DECISION task, or a valid spec; `grep -c "Touches" orchestrator/prompts/spec.md` is at least 1 and the prompt holds the gates-only rule. |
| [REQ-V280-08] | **Docs say what the code does, and a scratch copy shows it.** `orchestrator/README.md` (routing by rung, the budget sentence), `kit/playbooks/escalate.md` (cause, story seats, factory defects), `docs/how-it-works.md` (the seats sentence) and `CHANGELOG.md` SHALL match the code. A live run on a scratch copy of specter SHALL show a spec with design Touches for every buildable task, a story hold reaching a seat, and a cause on every `escalated` and `organize_held` line. | `python3 tests/org_check.py --root . --config orchestrator/config.example.json` exits 0; `sh tests/gates.sh --docker` exits 0 at the story tip; `docs/evals/<date>-v280-honest-escalation.md` holds the run's journal lines by cause and rung, and the seat's call on the story hold. |
| [REQ-V280-09] | **A path the box never writes stops before any dispatch, as the box guard** (#830, a real-repo run of a CI workflow task). `orchestrator/workspace.py#BOX_REFUSES` SHALL list the globs whose writes the box's agent asks a grant for, which a headless run never gets (`.github/workflows` and `.github/workflows/*`). When a backticked token of the task's design Touches (its declared writes; not its tasks.md text, whose Verify line may name a workflow it only reads) matches one, `prepare` SHALL halt `box-path` (maintainer rung, cause `impossible task`) after setup and before the preflight and any dispatch, naming the tokens and "a human lands this file". When a writer asks a decision and the CLI's own `permission_denials` for that dispatch hold a write whose file matches a glob under any folder, `build` SHALL halt `box-path`, not `decision` with cause `spec`, and its brief SHALL quote the writer's Decision needed section; its next action says to land the file by hand, settle the run and remove the `specter:escalated` label. | `orchestrator/tests/dispatch_test.py` BoxPath: a denied Write's file is journaled and kept per dispatch; Touches naming a workflow file or the folder (with or without a slash) halt `box-path` before the preflight; Touches naming none, `docs/.github/workflows/x.yml`, or a workflow named only in a Verify line prepare as before; a writer asking after a refused workflow write halts `box-path` and its brief quotes the question, after a refused write elsewhere still `decision`/`spec`. |
| [REQ-V280-10] | **The journal and the holds comment say where a hold sits** (#701, findings C and D of the v280 live run). `orchestrator/organize.py#hold` SHALL journal `organize_held` once the story seat has routed the hold, with the rung its comment is posted at: a stage released once, or a seat's board call, journals `board`, not the kind's own rung; a dry run, which routes nothing, and a kill during the seat's run journal the kind's rung. A task's post SHALL journal `escalation_posted` with its feature, its task number, the issue it made (none for a comment on its PR) and the routed rung, and the holds comment SHALL name a task held in the same pass from that task's own line, not from a GitHub list read (in the live run one found nothing ten seconds after the issue was made); without the line (a repost on resume writes none) it looks the item up on the platform as before. | `orchestrator/tests/operations_seat_test.py`: the release-once hold and the seat's board call journal `organize_held` at `board`, and a seat ended by `SystemExit` still journals it at the kind's rung; `orchestrator/tests/route_test.py` PostedHoldTest: the post journals the new issue and the routed rung; with GitHub's list showing nothing, the holds line names the journaled issue and rung; a journaled rung that is no ladder name reads `unknown`; another task's line is ignored; `run_tasks` hands the child's journal to the holds comment; with no such line, the platform lookup as before. |

## Out of scope

- **New seats, roles, stations or a Board seat in code.** The three manager seats are all; the Board stays a person.
- **Merging the duplicated gate-output checks** (`gaterun.Gates.gates` and `operations.tip_run`), worktree setup and
  integration-branch creation (observation 10's other half). The kinds agree; the code stays two copies until v266's
  Workspace object (#682) gives them one home.
- **A cross-family reviewer for round 2** (observation 2), the stop label in `dispatch_once` (11), the bar's
  self-reported SHAs (12), machine-local budgets (14).
- **Reformat for the pass list.** It keeps its citation retry; an empty or unnumbered pass list stays a `decision`.
- **spec_lint rules for Touches.** Three open features in this repo (v220, v250, v270) keep Touches in tasks.md only; a
  kit-wide rule would fail them. The check is the factory's, where a missing Touches costs a run.
- **`docs/img/ladder.svg` and `docs/overview/factory-flow.svg`.** Both go stale with REQ-V280-03 and 04; v290 (docs
  truth) regenerates the diagrams from the code, so they are left to it.
- **Filing the factory bug in specter's repo.** The issue goes to the project the run works on; the platform token
  reaches no other repo.

## Open decisions

None. D1 to D10 in design.md were decided on the maintainer's delegation (#686).
