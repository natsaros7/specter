# v130 Dogfood run 1 (R3 run 1 workload) — Design

Low risk per task: a docs re-arrangement, a two-call kit fix with its test, and a small CLI flag. The run itself is the
risk: task 3 is trust-tier kit code (deep review, the maintainer merges, #299 D6), and task 4 changes the orchestrator,
a guarded path. The run's expected outcome per task is in the R3 run brief and #299, not here.

## Approach ([REQ-V130-01] [REQ-V130-02] [REQ-V130-03] [REQ-V130-04])

| Where | What |
|---|---|
| `.specs/features/v100-memory/design.md`, `.specs/features/v110-quality/design.md` | A `## Trade-offs` section each, from text already there ([REQ-V130-01]) |
| `kit/scripts/ready.py` (`check_verification`) | `-z` on both listings, split on NUL ([REQ-V130-02]) |
| `orchestrator/specter_run.py` (`main`) | `plan --sandbox <dir>` ([REQ-V130-03]) |

Tasks 2, 3 and 4 depend only on task 1, so `plan` lists all three as ready at once. They touch disjoint files.

### Tier per task (specter's `.specs/steering/autonomy.md` at `1ec67a9`)

| Task | Changed paths | Tier | Reviewer | Human |
|---|---|---|---|---|
| 2 | `.specs/features/*/design.md` | docs | standard | spot |
| 3 | `kit/scripts/*`, `tests/*`, `CHANGELOG.md` | trust | deep | required |
| 4 | `orchestrator/*` (guarded: `orchestrator/workspace.py` `GUARD_EXTRA`) | last row (trust) | n/a | n/a |
| v110 8 (own spec) | `tests/lib.sh`, `tests/sections/*.sh` | trust | deep | required |

No task here can take the `none` tier.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form.

### Task 1: the maintainer's decision (#299 D2)

- **Touches:** none (ticked; records the decision).

### Task 2: Trade-offs for v100 and v110 (#221 part A)

- **Touches:** `.specs/features/v100-memory/design.md`, `.specs/features/v110-quality/design.md`.
- Placement: a new `## Trade-offs` section directly above `## Decisions (accepted by the maintainer on 2026-11-29)` in
  v100 and directly above `## Decisions` in v110. Every other line of both files stays as is.
- v100: one table, columns `#` | `Chosen` | `Other options and their trade-offs`, one row per O1 to O6. `Chosen` is the
  answer from "Decisions"; the third column quotes that row's other options and their text from "Open questions". Under
  the table one line: "Scope rows S1 to S6: see their Why column in the table under 'Settled in review round 1'." (no copy).
- v110: one table, columns `#` | `Decision` | `Chosen` | `Alternatives`, one row per D1 to D4, quoted from "Decisions".
  `Alternatives` is `not recorded in this file` unless the row's own text names the other option.
- No **Fit** or **Reversibility** lines (no source text holds them). Invent nothing; no decision, REQ or task changes.
- Do not edit either feature's requirements.md or tasks.md: both are trust paths and escalate.

### Task 3: ready.py verification with `-z` (#200)

- **Touches:** `kit/scripts/ready.py` (`check_verification`), `tests/sections/ready.sh` (sections 11d and 11e),
  `CHANGELOG.md` (one line under the unreleased kit fixes).
- Test first, red on the base ("symlink or not a file" or "missing at the head"), green after: in 11d, commit a file
  with a Greek and an accented name (for example `docs/αβγ-é.png`) and a `### Verification` line naming it, checked
  with `--range`; and one staged case (no `--range`), built like 11e's "directory target in the index" case (its `S2` repo and the `sr`/`sg`
  helpers, placed before the `drop-g2` commit), where the same name is staged, not committed. Existing 11d and 11e cases stay unedited.
- Fix: both listings (lines 260 and 263, the defined-REQ listing, and line 278, the per-path listing) go through the existing
  `tiers.gitz(root, ...)` (`kit/scripts/tiers.py`, NUL-split, never parses quoted paths) with `-z` added; keep
  `--literal-pathspecs` and the exact-path compare. No other check changes. Do not refresh the `.specs/kit/` copy.
- Hygiene is exact: `kit/scripts/ready.py` has 5 lines over 160 characters and `tests/sections/ready.sh` 41; both
  counts stay exactly the same. Line 278 stays one line (with `tiers.gitz` and `-z` it is still over 160), and new
  lines stay under 160. Never edit `.specs/spec-kit.json`: it is guarded, and a changed count would need it.

### Task 4: `plan --sandbox` (#228)

- **Touches:** `orchestrator/specter_run.py` (`main`, the `plan` subparser), `orchestrator/tests/sections/config.sh`,
  `orchestrator/README.md`.
- The change itself: an optional `--sandbox` on the `plan` subparser; `main` calls `plan(args.sandbox.resolve() if
  args.sandbox else Path.cwd(), args.feature)`.
- `orchestrator/specter_run.py` sits at its 450-line pin (`hygiene.pins`): the change fits inside it.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **This spec: three tasks, all `after: 1`, plus v110 task 8 from its own spec** | One run covers docs/spot, trust/required and a guarded path; tasks run in any order; v110 stays the one truth for task 8 | Two features to `plan` | Each task is one PR or one escalation, reverted alone | — |
| Do nothing: run v110 task 8 alone | No new spec | No spot-tier task, no guarded path: R3 proves delivery only | Same | Leaves the guard unexercised on a real repo |
| Copy v110 task 8 into this feature | One `plan` call | Two specs own one change; the tick in v110 drifts | Two places to tick | Duplicates the spec |
| A made-up guarded-path task (an edit no one wants) | No real issue held open | A task with no value | Same | #228 is a real, small need |

**Fit:** the first R3 run (factory north star: specter improves itself, bounded by the trust layer) · verdict: must.

**Reversibility and future look:** two-way door. Each task is one PR or none; the spec can be marked Done or Dropped after
the run. Later runs add features in the same shape; the fitness function is the run's stop rule (#299 D7): zero missed
escalations.

Known overlap: v110 task 8 rewrites fixture writers in `tests/sections/*.sh`, which includes `ready.sh` from task 3. The
run is serial and nothing merges during it, so the second mirror PR may need a rebase; the controller gates the new tip
before the next run (R2's semantic-conflict lesson).

## Tests

- Task 2: `spec_lint --specs .specs` loses the two Trade-offs WARNs (G4).
- Task 3: section 11d's new non-ASCII case, red first; the other 11d cases unedited (G3); hygiene (G1).
- Task 4: a G6 case in `orchestrator/tests/sections/config.sh` for `plan --sandbox`.

## Rollout / rollback

Docs and one kit fix reach installed projects with the next release; revert the PR to undo. No config key.

## Spec and doc impact

- [v110 tasks](../v110-quality/tasks.md) task 8 is ticked there by the controller when its PR is ported.
- `orchestrator/README.md`: `plan --sandbox`, with task 4.
- External: none.
