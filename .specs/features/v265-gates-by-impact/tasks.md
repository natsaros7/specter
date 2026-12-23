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
  then 2, 3 and 4 built in parallel (disjoint files), **2 merges first**: 3 and 4 are gated with `--scope` only once
  task 2 is on the story branch (each rebased on it), since the bar runs from a copy of the PR's base and only a base
  holding task 2 reads a scoped block; then 5.
- **Decisions.** Q1 a, Q2 a, Q3 a, Q4 a, Q5 a (no hook change) and Q6 a, decided 2026-12-17 by the controller on the
  maintainer's delegation (#76); the tasks build them.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/gates-by-impact/integration`, rc captured, output under `$TMPDIR`. Tasks 1 and 2 are gated without
  `--scope`. A task PR that merges after task 2 is on `story/gates-by-impact/integration` (3 and 4) is gated with
  `--scope origin/story/gates-by-impact/integration` too, gates.py and the bar run from a worktree of the story tip that
  holds task 2 (REQ-V265-08); `gates.py` on `main` has no `--scope` and exits 2. The PR handed over with `handover.py`.

- [x] 1 **The column, the scope, no marker.** `gate_rows(globs=True)`, `changed()`, `scope()`, `--scope REF`, the scoped block, no green marker for a scoped run — [REQ-V265-01] [REQ-V265-02] [REQ-V265-03]
  Touches: `kit/scripts/gates.py` (`gate_rows`, `changed`, `scope`, `gate_table`, `mark_green`, `main`, the docstring),
  `tests/gates_head_test.py`, `kit/templates/steering/spec-rules.md` (the column, as a comment), `kit/docs/upgrading.md`
  and `docs/reference.md` (one line each).
  No shell: no guard line; every case in `tests/gates_head_test.py` (G3 section 11 runs it).
  Goal: one flag runs the rows a change can affect and prints an honest block, in any project, in either mode
  Cases to pin besides REQ-V265-02's list: the rules-file override (the table file, `gates.py`, `tiers.py`,
  `spec_lint.py`, also under `.specs/kit/scripts/`), REF resolved once with `--end-of-options`, the gitlink under
  `ignore = all`, `diff.relative=true` from a subfolder, and the scope fixed before the first row (a row that rewrites
  `.git` changes nothing).
  Read: design.md The column, The scope, No green marker, Q1, Q2, Q4, Q5; `kit/scripts/gates.py#gate_table`;
  `kit/scripts/gates_head.py#mark_green`; `kit/scripts/tiers.py#hit`; `tests/gates_head_test.py` (its `marked` helper)
  Do: red first: the new `gates_head_test.py` cases fail (no `globs` argument, unknown `--scope`); then the code. Python
  3.8, no new dependency, `gates.py` under 500 lines. A run without `--scope` prints today's block byte for byte (a case
  pins it). Trust layer: built by hand on deep; deep adversarial review
  Verify: `python3 tests/gates_head_test.py` exits 0 with one line per case; `sh tests/gates.sh --docker --only G3` exits
  0; then the full gates through `gates.py --head` (no `--scope` yet: the bar does not take
  a scoped block until task 2)
- [x] 2 **The bar takes a scoped block into a story branch only.** `check_gates(need=)`, `provenance.py --scoped`, the bar passes it, the scoped verdict in `pr_body` · after: 1 — [REQ-V265-04] [REQ-V265-05] [REQ-V265-09]
  Touches: `kit/scripts/ready.py` (`ROW`, `check_gates`; `main`'s table comparison reads `gate_rows(globs=True)`, so a
  `Runs on` edit goes to the human; `--scoped`, opt-in, `need` from the helper provenance uses), `kit/scripts/provenance.py` (`--scoped`, `check`, the docstring),
  `kit/scripts/merge_bar.py` (`provenance_head`: `--scoped`; the docstring's step 3), `kit/scripts/pr_body.py`
  (`GATES_VERDICT`), `tests/merge_bar_test.py`, `docs/reference.md` (one line).
  No shell: no guard line. The provenance cases go in `tests/merge_bar_test.py` with a fake gh on `PATH` and a temp
  repo (G3 section 33b runs it): `--scoped` passes a scoped block that ran the base's scope; fails one that skipped a row
  the base's globs need; fails it also when the head's own table narrowed that row's globs; without `--scoped`, fails a
  scoped block whose needed rows all passed; a head with no merge base with the base exits 2.
  Goal: a task PR's scoped block merges into the story branch at the bar, and nothing scoped can reach `main`
  Read: design.md The bar, Q3; `kit/scripts/ready.py#check_gates`; `kit/scripts/provenance.py#check`;
  `kit/scripts/merge_bar.py#merge` (step 1's default-branch refusal); `kit/scripts/merge_bar.py#provenance_head`
  Do: red first: the new `merge_bar_test.py` cases fail (`need` unknown, no `--scoped` in the argv, the scoped verdict
  line counted as a second review verdict instead of classed as a gates verdict line); then the code. Name in the PR each strict check the change leaves as it was. Trust layer: built by hand on
  deep; deep adversarial review
  Verify: `python3 tests/merge_bar_test.py` exits 0; `sh tests/gates.sh --docker --only G3` exits 0; then the full gates
  through `gates.py --head` **without `--scope`** (this PR's base, task 1 only, cannot read a scoped block); it merges
  before tasks 3 and 4 are gated scoped
- [x] 3 **Specter's own table.** The `Runs on` column, globs swept from what each row reads; §7's sentence · after: 1; gated scoped after 2 merges — [REQ-V265-07]
  Touches: `.specs/steering/spec-rules.md` (the table, §7), `tests/gates_head_test.py` (the own-table cases), `tests/spec_view_test.py` (folders only, as G4 renders; added 2026-12-18, controller on the maintainer's delegation, #76).
  Goal: a docs-only change to specter runs G1 and G4; an unknown path runs everything
  Read: design.md The column, Q4; `tests/gates.sh` (each row's commands); `tests/sections.order` and the section files
  (paths G3 reads), `orchestrator/tests/sections.order` (paths G6 reads), the sandbox script then under `tests/live/` (its sed must
  still strip `--docker` from every row)
  G3's known reach, the floor of its globs: section 36 (then its own section file under `tests/sections/`) tars the whole tree, runs
  `install.sh` (which edits `AGENTS.md` and `CLAUDE.md`), hygiene in the clone and `specter_run.py plan
  v090-orchestrator` (reads `.specs/features/v090-orchestrator/`); the `$KIT/` reads take `README.md`, `CHANGELOG.md`,
  `VERSION`, `.specs/steering/`, `kit/`, `tests/`, `.githooks/pre-push` and `examples/`.
  Do: red first: the own-table cases fail (no column). For each row, list in the PR the paths its scripts read (a `grep`
  of the files it runs) and the glob that claims each; widen on any doubt. G1 stays an always row. A change to rules and
  gates: on the maintainer's reserved list, so it ships in the story PR he merges. Trust layer: built by hand on deep;
  deep adversarial review (the reviewer tries to find a path a row reads that no glob of that row claims)
  Verify: `python3 tests/gates_head_test.py` exits 0; `python3 kit/scripts/spec_lint.py --specs .specs` exits 0; `sh
  tests/gates.sh --docker --only G4` exits 0; then, rebased on the story tip holding task 2, `gates.py --head ... --scope origin/story/gates-by-impact/integration`, run with gates.py and the bar from a worktree of the story tip that holds task 2, whose
  block on this task's own diff names the rows it ran. If this is the first of 3 and 4 to merge after task 2: the first
  scoped merge at the bar, transcript in the PR
- [x] 4 **Factory rounds gate their scope.** `export(base=)`, `argv(scope=)`, both gate runs pass the run base, the board reads skipped · after: 1; gated scoped after 2 merges — [REQ-V265-06] [REQ-V265-04]
  Touches: `orchestrator/gatebox.py` (`export`, `argv`, `takes_scope`), `orchestrator/gaterun.py` (`gate_container`, `gates_host`),
  `orchestrator/board_model.py` (`GATE_ROW`, `parse_gate_rows`), `orchestrator/assemble.py` (`pr`: `ready.py --scoped`),
  `orchestrator/tests/gates_test.py`, `orchestrator/tests/operations_tip_test.py` (the tip's argv holds no `--scope`),
  `orchestrator/tests/sections/line.sh` (o4's env log: only the tier and ready children's own scripts and `-c` children log),
  `orchestrator/tests/sections/container.sh` (o6's gate argv ends `--scope <run base>`),
  `orchestrator/README.md` (one paragraph: scoped rounds; a base table that changes before the merge can need a skipped
  row, so the bar refuses and the task is gated again).
  No shell: passing the base is no guard line. The case goes in `orchestrator/tests/gates_test.py` (G6 o7 runs it):
  `Gates.gate_container` on a stub run, `gatebox.export` and `gatebox.run` mocked, builds an argv ending `--scope <base>`
  and exports with `base=<base>`.
  Goal: each fix round of a factory task runs only the rows its diff can affect; the story tip still runs every row
  Read: design.md The factory; `orchestrator/gatebox.py#export`; `orchestrator/gatebox.py#argv`;
  `orchestrator/gaterun.py#gate_container`; `orchestrator/gaterun.py#gates_host`; `orchestrator/board_gates.py#parse_gate_rows`;
  v260's `tip_gates` (its `gatebox.argv` call stays without a scope)
  Do: red first: the new `gates_test.py` cases fail (unknown `scope` and `base` arguments; `skipped` not matched by
  `GATE_ROW`, so the row is dropped from the board); then
  the code. No new guard line. Built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/gates_test.py` exits 0; `sh tests/gates.sh --docker --only G6` exits 0; then,
  rebased on the story tip holding task 2, `gates.py --head ... --scope origin/story/gates-by-impact/integration`, run with gates.py and the bar from a worktree of the story tip that holds task 2. If this is the first of 3 and 4 to merge after task 2: the
  first scoped merge at the bar, transcript in the PR
- [x] 5 **Live proof and the story PR.** A docs-only task on a scratch copy of specter gates its rounds with the scoped set; the story PR to `main` runs every row · after: 1, 2, 3, 4 — [REQ-V265-08]
  Touches: new `docs/evals/2026-12-18-v265-gates-by-impact.md` (dated the day it runs), `CHANGELOG.md`.
  Goal: show the minutes saved on a real factory run, and the full gate at the story tip
  Read: `tests/live/factory/README.md`; `docs/evals/2026-12-11-v210-organizer-live.md` (the eval layout); run 9's journal
  (#653, the baseline)
  Do: rebuild the scratch copy from the story tip; run one docs-only task (Touches under `docs/` only) with the live
  config; record per round the rows run and skipped (the gate output's scope line) and the round time against run 9's
  13.5 min; per task PR of this story, its scope line (none for 1 and 2) and the first scoped merge's transcript. Open
  the story PR to `main`, summary first: the eval as Evidence, Q1 to Q6 as decided, the full `gates.py --head` block at
  the story tip (v260's tip gate runs only in the factory's story flow; this story is built by hand), and in
  not-in-this-PR the bar's base pin (requirements Out of scope). The maintainer merges it
  Verify: the eval's table; the tip block reads `- verdict: ready (5 passed)` with no `- scope:` line; `sh tests/gates.sh
  --docker` exits 0 at the story tip through `gates.py --head` with no `--scope`
- [x] 6 **Inline code is not a link.** `spec_lint.broken_links` strips inline code spans as it strips fenced blocks (found by the live proof, #681) — [REQ-V265-09]
  Touches: `kit/scripts/spec_lint.py` (`CODE`, `broken_links`), `tests/prop.py` (property 11).
  Goal: link syntax quoted in backticks, as in an Inspector's pass list the Builder may not edit, no longer fails G4;
  every bare link is still checked. Task 5's live run waits on it
  Do: red first: property 11 fails (a link inside a 1 to 3 backtick span reported broken); then the strip. A run of N
  backticks closes on N and never crosses a blank line; an unclosed run is literal. `spec_lint.py` keeps its pinned 982 lines
  Verify: `python3 -B tests/prop.py` exits 0 (G6 o12 runs it); `python3 kit/scripts/spec_lint.py --specs .specs` and
  `--cites` exit 0; `python3 kit/scripts/hygiene.py --specs .specs` exits 0
- [x] 7 **An installed copy's `.claude/` is an intended fallback.** The own-table sweep accepts the tracked `.claude/` files that
  `install.sh --agents=claude` writes in an installed copy (found by the live proof's tip gate on the scratch copy, #669) — [REQ-V265-07]
  Touches: `tests/gates_head_test.py` (`FALLBACK_DIRS`, `all_claimed`).
  Goal: the scratch copy's story tip, where `.claude/agents/*.md` and `.claude/skills/*` are tracked, passes G3; an unclaimed path
  still runs every row, and the sweep still fails on any other unclaimed path
  Do: red first: the sweep given the scratch copy's `.claude/` paths fails; then the fallback. A case pins that `zz/new.txt` still fails
  Verify: `python3 -B tests/gates_head_test.py` exits 0 (G3 section 11 runs it)
