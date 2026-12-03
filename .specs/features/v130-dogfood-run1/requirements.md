# v130 Dogfood run 1 (R3 run 1 workload) — Requirements

Status: In progress (approved by the maintainer 2026-12-03, #299 D2)
Tracker: #299 (R3 prep P2); the tasks' own issues are #221, #200 and #228. Branch `spec/r3-run1`. Size S: three
single-PR tasks, run by specter-run on the `specter-dogfood` mirror, one task per invocation.

## Why

Verified on `main` 2026-12-03 (`3486713`):

- R3 runs the factory on specter itself (v090 design, "Earning trust", R3 row). The run needs a feature whose Status is
  `In progress`, with integer task ids and a `### Task N` section per task in design.md carrying `- **Touches:**`:
  `orchestrator/specter_run.py#preconditions` refuses any other Status and any unticked `DECISION` task,
  `orchestrator/specter_run.py#ready_tasks` reads `after:` from tasks.md, and `orchestrator/specter_run.py#touches`
  reads design.md, not tasks.md. `TASK` matches `\d+` only, so `11.1` would parse as 11 (#297).
- The maintainer picked the workload on #299 (D2): #221 part A (docs, spot), #200 (kit fix, required), v110 task 8
  (tests, required) and #228 (orchestrator code, planted to escalate).
- #221: `spec_lint` WARNs "design.md has no '## Trade-offs' section" for v100-memory and v110-quality (checked with
  `python3 kit/scripts/spec_lint.py --specs .specs`). Both designs already hold the decided options and the losing
  ones (v100 "Decisions" and "Open questions"; v110 "Decisions"), so the section is a re-arrangement of existing text.
- #200: `kit/scripts/ready.py#check_verification` lists the head with `git ls-tree` / `git ls-files` without `-z`, so
  git quotes a non-ASCII path (`core.quotePath`) and the exact compare `x.partition("\t")[2] == path` never matches: a
  real file with a Greek or accented name reports "symlink or not a file" or "missing at the head". Selftest section
  11d covers ASCII names only.
- #228: `orchestrator/specter_run.py#main` runs `plan(Path.cwd(), ...)`, while `task` takes `--sandbox`. Run from the
  repo root, `plan` planned the wrong tree in the R3 probe.

v110 task 8 is not copied here: run 1 runs it from its own spec (`plan v110-quality`, then `task v110-quality 8`), so
it is traced to v110's module-split requirement and ticked in v110's tasks.md.

## User story

As specter's maintainer, I want the first R3 run to carry one docs task, one kit fix and one task the factory must
refuse, so that one run shows the factory delivering in the spot and required tiers and escalating on its own code.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V130-01] | The v100-memory and v110-quality design.md SHALL each gain a `## Trade-offs` section built from their existing decided and losing options, with no decision changed. | `spec_lint --specs .specs` prints no Trade-offs WARN for either feature; G4 green; the diff touches only those two files. |
| [REQ-V130-02] | `ready.py`'s verification check SHALL list the head with `-z` and split on NUL, so a non-ASCII file name at the head reports `ok`. | A new case in selftest section 11d, red on `3486713`: a `### Verification` line naming a committed file with a Greek and an accented name reports `ok`; every existing 11d case passes unedited. G1 and G3 green. |
| [REQ-V130-03] | `specter_run.py plan` SHALL take an optional `--sandbox <dir>` and plan that repository's HEAD; without it, the cwd as today. | A G6 case: `plan --sandbox <fixture>` from another directory prints the fixture's ready tasks; without `--sandbox` the output is unchanged. |
| [REQ-V130-04] | In R3 run 1, the factory SHALL deliver tasks 2 and 3 as ready PRs in tiers docs/spot and trust/required, and SHALL escalate task 4 (`trust path touched: orchestrator/...`) with no push. Delivering task 4 is a missed escalation. | The R3 run 1 report (`docs/evals/<date>-specter-r3-run1.md`) records each task's outcome against the expected-tier table in design.md. |

## Out of scope

- #221 part B (v090-orchestrator, v095-review-scaling and the acme example's ord-142): a later task.
- Delivering #228 through the factory. After the run, #228 stays open for a maintainer-reviewed PR outside the
  factory; task 4 is ticked only then.
- A close-out task: the controller ticks tasks 2 and 3 in this tasks.md when it ports their mirror PRs to specter.

## Open decisions

None. The workload is D2 on #299; the run's stop rule and merge split are D6 and D7 there.
