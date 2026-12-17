# v265 Gates by impact — Tasks

Deploy impact: kit and orchestrator. Projects get `gates.py --scope REF`, the optional `Runs on` column of the Gates table,
`provenance.py --scoped` and the merge bar passing it into story branches, on upgrade; nothing changes until a table has
the column. Specter's factory gates each task round with the scoped set; the story tip stays full (v260). No installer
change, no config key.

## ▶ Resume here (2026-12-17)

- **Goal.** #653: inside a task, run only the Gates rows its changed paths can affect; at the story PR, every row; `main`
  never gets less gating than today.
- **How.** Story branch `story/gates-by-impact/integration`, cut from `main` once v260 (#648) is there; task branches
  `story/gates-by-impact/task-<n>`. Tasks 1 to 3 are the trust row (`kit/scripts/*`, `tests/*`, `.specs/steering/*`):
  built by hand on deep, reviewed deep and adversarially. Task 4 touches `orchestrator/*`, which is guarded: built by
  hand on deep, reviewed deep. No shell: no task adds a guard line, so every case is Python. AGENTS.md: none. Waves: 1;
  then 2, 3 and 4 in parallel (disjoint files); then 5.
- **Decisions.** Q1 a, Q2 a, Q3 a, Q4 a, Q5 a (no hook change) and Q6 a, decided 2026-12-17 by the controller on the
  maintainer's delegation (#76); the tasks build them.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/gates-by-impact/integration`, rc captured, output under `$TMPDIR`; from task 2 on, with `--scope
  origin/story/gates-by-impact/integration` too (REQ-V265-08). The PR handed over with `handover.py`.

- [ ] 1 **The column, the scope, no marker.** `gate_rows(globs=True)`, `changed()`, `scope()`, `--scope REF`, the scoped block, no green marker for a scoped run — [REQ-V265-01] [REQ-V265-02] [REQ-V265-03]
  Touches: `kit/scripts/gates.py` (`gate_rows`, `changed`, `scope`, `gate_table`, `mark_green`, `main`, the docstring),
  `tests/gates_head_test.py`, `kit/templates/steering/spec-rules.md` (the column, as a comment), `kit/docs/upgrading.md`
  and `docs/reference.md` (one line each).
  No shell: no guard line; every case in `tests/gates_head_test.py` (G3 section 11 runs it).
  Goal: one flag runs the rows a change can affect and prints an honest block, in any project, in either mode
  Read: design.md The column, The scope, No green marker, Q1, Q2, Q4, Q5; `kit/scripts/gates.py#gate_table`;
  `kit/scripts/gates.py#mark_green`; `kit/scripts/tiers.py#hit`; `tests/gates_head_test.py` (its `marked` helper)
  Do: red first: the new `gates_head_test.py` cases fail (no `globs` argument, unknown `--scope`); then the code. Python
  3.8, no new dependency, `gates.py` under 500 lines. A run without `--scope` prints today's block byte for byte (a case
  pins it). Trust layer: built by hand on deep; deep adversarial review
  Verify: `python3 tests/gates_head_test.py` exits 0 with one line per case; `sh tests/gates.sh --docker --only G3` exits
  0; then the full gates through `gates.py --head` (no `--scope` yet: the bar does not take
  a scoped block until task 2)
- [ ] 2 **The bar takes a scoped block into a story branch only.** `check_gates(need=)`, `provenance.py --scoped`, the bar passes it, the scoped verdict in `pr_body` · after: 1 — [REQ-V265-04] [REQ-V265-05] [REQ-V265-09]
  Touches: `kit/scripts/ready.py` (`ROW`, `check_gates`; `main`'s table comparison reads `gate_rows(globs=True)`, so a
  `Runs on` edit goes to the human), `kit/scripts/provenance.py` (`--scoped`, `check`, the docstring),
  `kit/scripts/merge_bar.py` (`provenance_head`: `--scoped`; the docstring's step 3), `kit/scripts/pr_body.py`
  (`GATES_VERDICT`), `tests/merge_bar_test.py`, `docs/reference.md` (one line).
  No shell: no guard line. The provenance cases go in `tests/merge_bar_test.py` with a fake gh on `PATH` and a temp
  repo (G3 section 33b runs it): `--scoped` passes a scoped block that ran the base's scope; fails one that skipped a row
  the base's globs need; fails it also when the head's own table narrowed that row's globs; without `--scoped`, fails a
  scoped block whose needed rows all passed.
  Goal: a task PR's scoped block merges into the story branch at the bar, and nothing scoped can reach `main`
  Read: design.md The bar, Q3; `kit/scripts/ready.py#check_gates`; `kit/scripts/provenance.py#check`;
  `kit/scripts/merge_bar.py#merge` (step 1's default-branch refusal); `kit/scripts/merge_bar.py#provenance_head`
  Do: red first: the new `merge_bar_test.py` cases fail (`need` unknown, no `--scoped` in the argv, the scoped verdict not
  refused); then the code. Name in the PR each strict check the change leaves as it was. Trust layer: built by hand on
  deep; deep adversarial review
  Verify: `python3 tests/merge_bar_test.py` exits 0; `sh tests/gates.sh --docker --only G3` exits 0; then the full gates through `gates.py --head ... --scope ...`, and the bar merges this task's
  PR on its scoped block (the first one, transcript in the PR)
- [ ] 3 **Specter's own table.** The `Runs on` column, globs swept from what each row reads; §7's sentence · after: 1 — [REQ-V265-07]
  Touches: `.specs/steering/spec-rules.md` (the table, §7), `tests/gates_head_test.py` (the own-table cases).
  Goal: a docs-only change to specter runs G1 and G4; an unknown path runs everything
  Read: design.md The column, Q4; `tests/gates.sh` (each row's commands); `tests/sections.order` and the section files
  (paths G3 reads), `orchestrator/tests/sections.order` (paths G6 reads), `tests/live/dogfood/sandbox.sh` (its sed must
  still strip `--docker` from every row)
  Do: red first: the own-table cases fail (no column). For each row, list in the PR the paths its scripts read (a `grep`
  of the files it runs) and the glob that claims each; widen on any doubt. G1 stays an always row. A change to rules and
  gates: on the maintainer's reserved list, so it ships in the story PR he merges. Trust layer: built by hand on deep;
  deep adversarial review (the reviewer tries to find a path a row reads that no glob of that row claims)
  Verify: `python3 tests/gates_head_test.py` exits 0; `python3 kit/scripts/spec_lint.py --specs .specs` exits 0; `sh
  tests/gates.sh --docker --only G4` exits 0; then the full gates through `gates.py --head ... --scope ...`, whose block
  on this task's own diff names the rows it ran
- [ ] 4 **Factory rounds gate their scope.** `export(base=)`, `argv(scope=)`, both gate runs pass the run base, the board reads skipped · after: 1 — [REQ-V265-06] [REQ-V265-04]
  Touches: `orchestrator/gatebox.py` (`export`, `argv`), `orchestrator/gaterun.py` (`gate_container`, `gates_host`),
  `orchestrator/board_model.py` (`GATE_ROW`, `parse_gate_rows`), `orchestrator/tests/gates_test.py`,
  `orchestrator/README.md` (one paragraph).
  No shell: passing the base is no guard line. The case goes in `orchestrator/tests/gates_test.py` (G6 o7 runs it):
  `Gates.gate_container` on a stub run, `gatebox.export` and `gatebox.run` mocked, builds an argv ending `--scope <base>`
  and exports with `base=<base>`.
  Goal: each fix round of a factory task runs only the rows its diff can affect; the story tip still runs every row
  Read: design.md The factory; `orchestrator/gatebox.py#export`; `orchestrator/gatebox.py#argv`;
  `orchestrator/gaterun.py#gate_container`; `orchestrator/gaterun.py#gates_host`; `orchestrator/board_model.py#parse_gate_rows`;
  v260's `tip_gates` (its `gatebox.argv` call stays without a scope)
  Do: red first: the new `gates_test.py` cases fail (unknown `scope` and `base` arguments, `skipped` read as `bad`); then
  the code. No new guard line. Built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/gates_test.py` exits 0; `sh tests/gates.sh --docker --only G6` exits 0; then the full gates through `gates.py --head ... --scope ...`
- [ ] 5 **Live proof and the story PR.** A docs-only task on the dogfood mirror gates its rounds with the scoped set; the story PR to `main` runs every row · after: 1, 2, 3, 4 — [REQ-V265-08]
  Touches: new `docs/evals/2026-12-18-v265-gates-by-impact.md` (dated the day it runs), `CHANGELOG.md`.
  Goal: show the minutes saved on a real factory run, and the full gate at the story tip
  Read: `tests/live/dogfood/README.md`; `docs/evals/2026-12-11-v210-organizer-live.md` (the eval layout); run 9's journal
  (#653, the baseline)
  Do: rebuild the dogfood mirror from the story tip; run one docs-only task (Touches under `docs/` only) with the live
  config; record per round the rows run and skipped (the gate output's scope line) and the round time against run 9's
  13.5 min; per task PR of this story, its scope line. Open the story PR to `main`, summary first: the eval as Evidence,
  Q1 to Q6 as decided, the v260 tip gate's full block. The maintainer merges it
  Verify: the eval's table; the tip block reads `- verdict: ready (5 passed)` with no `- scope:` line; `sh tests/gates.sh
  --docker` exits 0 at the story tip through `gates.py --head` with no `--scope`
