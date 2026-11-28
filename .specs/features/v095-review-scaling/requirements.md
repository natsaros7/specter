# v095 Review scaling (factory phase 1) — Requirements

Status: In progress
Tracker: none yet. Branch `feat/review-scaling`. Size M.

## Why

Reasoning, caps and the maintainer's decisions are in the
[software factory design](../../../docs/superpowers/specs/2026-11-28-software-factory-design.md), sections 2 and 5 and
"Decided by the maintainer". This spec amends [v090](../v090-orchestrator/requirements.md) O5 and adds no orchestrator.

- A big PR is mostly churn (renames, imports, generated files) with a little logic. The trust layer in `tiers.py`
  counts whole-diff lines, so the maintainer cannot tell where to look.
- Nothing in the PR text says what a user would notice. The maintainer reads code to find out.
- Steering files grow without a check.
- Auto-merge stays off while `ready.py` requires another model family. Whether a fresh-context Claude reviewer can
  stand in for it at the `none` tier is unmeasured.

## User story

As the maintainer who skims PRs, I want each PR to open with its behaviour and point at the hot spots and logic, so
that I read little and miss no security-relevant change.

## Requirements

### [REQ-V095-01] Change sort

- A stdlib script `kit/scripts/sort_diff.py` SHALL classify each changed file of `--range <base>...<head>` as
  `mechanical`, `hot spot` or `logic`, and print a `### Where to look` block: hot spots first, then logic, then
  mechanical as a count plus its proof.
- A file it cannot prove mechanical SHALL be logic (fail closed). A rename with edits, a deleted source file and a
  binary file are logic; a path the risk tier guards, or a security, auth, crypto, migration or contract path, is a hot
  spot even when its change looks mechanical.
- The sort SHALL never lower a tier and never feed `tiers.py` caps. A bad argument, an unreadable profile or a git
  failure exits 2. In this release it only informs the reader: nothing consumes it to block a merge.
- Only a modified file (or a 100% rename, or a generated glob) can be mechanical: an added file is logic. "Imports only"
  applies to java, kt, kts, scala, groovy, cs and go, never to a language where an import runs code, and never to an
  `as` alias or a side-effect import. A mode change is logic. The block runs from the trusted base copy, like `tiers.py`.
- Classification is per file: a file with any non-mechanical hunk is logic (fail closed).
- For each hot-spot file the block SHALL print the head-side changed line ranges, e.g. `api/order.proto` lines 12-15,
  40 (+4 -1).
- Acceptance: selftest section 28 covers each case above, a path with spaces, and the printed line ranges of a hot
  spot.

### [REQ-V095-02] PR blocks

- `kit/docs/pipeline.md` SHALL define the `### Behaviour` block (Implements, Visible change, Proof) and the PR block
  order: Behaviour, Where to look, Gates, Risk tier, Review, Verification, Readiness.
- `kit/docs/review-loop.md` SHALL tell the human to read Behaviour, then hot spots, then logic, and mechanical only by
  its proof. `kit/templates/feature/tasks.md` and the onboarding step SHALL name both blocks.
- `ready.py` does not require the two blocks yet; the docs say so.
- Acceptance: Mirror (G4) and Gauntlet (G3) green; the template's task count is unchanged.

### [REQ-V095-03] Steering budget

- `spec_lint.py` SHALL accept `steering_max_lines` (int or null, default 200; null is off) and WARN
  `steering <path>: <n> lines, budget <max>` for each `steering/*.md` and for the repo root `AGENTS.md` and `CLAUDE.md`
  over it. The exit code is unchanged.
- Acceptance: selftest section 28b. Dead links and citations in steering, and the board staleness check (#78), are not
  in this release.

### [REQ-V095-04] Planted-bug eval goal

- The acme-shop eval set SHALL gain goal E6, "reviewer catch rate": E2's correct fix plus one planted defect at a
  time, five patches under `examples/acme-shop/eval/planted/`.
- The runner is Claude in a fresh context on the highest model and effort, given only the spec, the pass list and the
  diff. The score is defects caught out of 5 and false blockers on the clean diff.
- Decision rule, copied into `goals.md`: 5 of 5 caught on two runs and no false blocker means the maintainer may
  consider a rule change letting that reviewer stand in for another model family at the `none` tier. No rule changes
  in this release.
- Acceptance: `git apply --check` passes for all five patches on E2's fix; Mirror (G4) green.

## Out of scope

The PR size cap and the planner split (run configuration of the orchestrator, a later plan), skim calibration
(by hand, in eval reports), `ready.py` enforcement of the new blocks, and the orchestrator itself (v090 slice 1). The two effects that make the sort raise checking, a hot spot in a `none`
PR blocking auto-merge (it waits as `spot`) and a `security` category in the reviewer's verdict table that escalates to
the maintainer, land with `ready.py` and the orchestrator. Until then factory PRs never auto-merge, because the
reviewer is Claude only.
