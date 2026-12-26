# v265 Gates by impact: a task runs the rows its diff can affect, the story PR runs them all — Requirements

Status: Done 2026-12-18 (story PR to main; Q1 to Q6 by the controller on the maintainer's delegation, #76; see design.md Decisions)
Tracker: #653 (gates by impact per task, full set at the story PR), the gate inspection seat of #597 (fill the org chart's
seats); part of #343, milestone 0.15.0. Ordered by the maintainer on 2026-12-17: the next story after v260, before v270 (#650).
Branch `spec/v265-gates-by-impact`; story branch `story/gates-by-impact/integration`. Size S to M: one flag and one
optional table column in `gates.py`, one flag through the bar, one argument through the factory's gate run, specter's own
table, a live proof. Builds on v260 (#599, story PR #648): its tip gate is the full run a factory story relies on, so v260 is on
`main` before the story branch is cut.

## Why

Every gate run runs every row, whatever the change touched:

- **Inside a factory run.** Each fix round gates the head in the gate box (`orchestrator/gaterun.py#gate_container`),
  13.5 min a round under `box_cpus: 2`. v260 run 9 (a scratch-copy card's task 2, Touches `docs/ui/brief.md` only) spent
  40 of its 62 min on three full gate rounds (journal `20261217T153948-98692`, #653). The rows that check the
  orchestrator and the installer cannot fail on a docs file, yet they took most of that time.
- **At a task PR head.** `gates.py --head` (`kit/scripts/gates.py#main`) takes 5.5 min on the factory VM, once per head,
  for the Gates block the bar reads.
- **What already exists.** A run of some of the rows is already a notion, but only as a failure: `--file` and the
  `gates_partial_env` variables stop the green marker (`kit/scripts/gates_head.py#mark_green`), and the bar refuses a block
  with a row that is not `pass` (`kit/scripts/ready.py#check_gates`, read by `kit/scripts/provenance.py#check`). So
  nothing can say "these rows ran, those could not be affected" and have a story branch accept it.
- **What stays the safety net.** The merge bar refuses any PR whose base is the default branch
  (`kit/scripts/merge_bar.py#merge`), and only the maintainer merges into `main`. For a factory story, v260's tip gate
  (its requirement 07) gates the story PR's tip with the full table in the gate container. For a story the session
  builds (this one), `main` is protected by the strict `provenance.py` or `ready.py` on the story PR and by the full
  `gates.py --head` at the story tip (task 5): v260's tip gate runs only in the factory's story flow.

Quick win already taken, config only: the live config's `box_cpus` went from 2 to 4 from run 11 on (#653), then to 6 on
the 8-CPU `factory` VM (2026-12-17).

## User story

As the maintainer, I want a task's fix rounds and its task PR head to run only the Gates rows its changed paths can
affect, and the story PR to `main` to run every row, so that a docs-only task costs minutes instead of most of an hour and
`main` never gets less gating than today.

## Requirements

Terms: **the column** is an optional `Runs on` column of the project's Gates table, holding backticked globs. **A scoped
row** has one or more globs there; **an always row** has none. **The changed paths** are `git diff --no-renames
--no-relative --ignore-submodules=none --name-only -z <B>` in the gated tree plus `git ls-files --others
--exclude-standard --full-name -z`, all from the repo top, where REF is first resolved to a 40-hex sha (`git rev-parse
--verify --end-of-options REF^{commit}`) and `<B>` is `git merge-base <sha> HEAD`, or the sha itself when git finds no
merge base (a shallow export holding both commits). **The scope** of a set of changed paths is
every always row plus every scoped row with a glob that matches one of them; it is **every row** when there is no changed
path, when REF does not resolve or git fails, when any changed path matches no glob of any row (an unclaimed path), or when a
changed path is the Gates table file being run, `kit/scripts/gates.py`, `kit/scripts/tiers.py` or
`kit/scripts/spec_lint.py` (as installed: `.specs/kit/scripts/...`), whatever the project's globs say (a rules change).
Globs match as `kit/scripts/tiers.py#hit` does (`fnmatch`, `*` crosses `/`, the path or its folded key). **A scoped run**
is a gates.py run given `--scope`; **a scoped block** is its `### Gates` block with one or more rows skipped.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V265-01] | **The table can say which paths a row checks** (design.md Q1). `gates.gate_rows(text)` SHALL return what it returns today, and `gates.gate_rows(text, globs=True)` SHALL return `(label, command, globs)`, the globs being the code spans of the row's `Runs on` cell; a table without the column, or a row with an empty cell, gives `()`. spec_lint, the org check and the gate container's `gatebox.rows` read a table with the column as they read it without. | `tests/gates_head_test.py` (G3 section 11): a table with the column gives the globs per row and the same `(label, command)` pairs as the table without it; a table without it gives `()` for every row; `python3 kit/scripts/spec_lint.py --specs .specs` and `sh tests/gates.sh --docker --only G4` exit 0 with the column in specter's table (task 3). |
| [REQ-V265-02] | **A scoped run runs the scope and says so** (design.md Q2, Q3, Q4). `gates.py --scope REF`, in either mode, SHALL compute the scope before the first row runs, and SHALL run only the rows of the scope, in table order and lanes, and print each other row as `- <label>: skipped (out of scope)`; then, before `- started at:`, one line `- scope: <n> changed paths since <B7>; <k> of <m> rows`, or `- scope: every row (<why>)` naming the fallback. A green scoped block with a skipped row ends `- verdict: ready (<k> passed, <s> out of scope)`; with none skipped, `- verdict: ready (<m> passed)`; a red one keeps today's `not ready (F failed, R not run)`. Without `--scope`, the output is byte for byte today's. | `tests/gates_head_test.py`: a change to `docs/x.md` with rows G1 (always), G2 `src/*` and G3 `docs/*` runs G1 and G3 and prints G2 skipped and `ready (2 passed, 1 out of scope)`; a change to `.gitignore` (unclaimed) runs every row and prints `every row (unclaimed path .gitignore)`; a change to the Gates table file, or to `kit/scripts/gates.py`, runs every row even when a glob claims it; a REF that does not resolve runs every row; a REF spelt as an option (`--output=x`) is refused by `rev-parse` and runs every row; a gitlink bump under `ignore = all` is a changed path; with `diff.relative=true` set and the run started in a subfolder, the paths are still from the repo top; a row that rewrites the export's `.git` after the first row does not change the scope; no changed path runs every row; a table without the column runs every row; a scoped G2 in `gates_parallel` with G3 runs only G3 in the lane; a run without `--scope` matches today's block. |
| [REQ-V265-03] | **A scoped run never vouches for a tree** (design.md Q5). A run given `--scope` SHALL NOT write the green marker (`<git common dir>/specter/green/`). No other marker is written, and `.githooks/pre-push` is not changed: a push of a scoped head runs the hook's gates where the hook is enabled. | `tests/gates_head_test.py`: a green `--head --scope` run writes nothing under `green/`, also when its scope was every row; the same run without `--scope` writes the marker (today's case); `git diff --stat origin/main -- .githooks/pre-push` is empty. |
| [REQ-V265-04] | **`main` never gets less gating than today.** `ready.check_gates` without a scope, `provenance.py` without `--scoped`, and the v260 tip gate SHALL keep today's verdicts: a scoped block with a skipped row fails them (the row is not `pass`, the verdict is not `ready (N passed)`). The tip gate SHALL run `gatebox.argv` without a scope. `merge_bar.py` keeps refusing a PR whose base is the default branch before provenance runs. | `tests/merge_bar_test.py`: a scoped block fails `ready.check_gates` with no `need`; `orchestrator/tests/gates_test.py`: `gatebox.argv(...)` with no scope holds no `--scope`; `tests/merge_bar_test.py` with a fake gh: `provenance.py` without `--scoped` fails a scoped block whose needed rows all passed; `git diff --stat origin/main -- kit/scripts/merge_bar.py` shows only the provenance argument and its docstring's step 3 (REQ-V265-05). |
| [REQ-V265-05] | **A story branch accepts a scoped block that covers its diff** (design.md Q3). `ready.check_gates(..., need=S)` SHALL accept `skipped (out of scope)` for a label outside S and the scoped verdict; a label in S still needs `pass`. `provenance.py --scoped` SHALL compute S as the scope of `git merge-base baseRefOid head`..head (with `--ignore-submodules=none --no-relative`) under the base's Gates table (never the head's), and pass it; a merge base with no answer, or any git failure, is a `Fail` (exit 2, refused); every other check is unchanged. `merge_bar.py` SHALL run provenance with `--scoped`, after it has refused a default-branch base. `ready.py --range A...B --scoped` (opt-in, decided 2026-12-18 by the controller on the maintainer's delegation, #76) SHALL compute `need` with the same shared helper as `provenance.py --scoped`, and fail the same way. | `tests/merge_bar_test.py`: `check_gates` with `need={"G1","G3"}` accepts G2 skipped and fails G3 skipped; the bar's provenance argv holds `--scoped`; with a fake gh, `provenance.py --scoped` passes a scoped block that ran the base table's scope; fails one that skipped a row the base's globs need, also when the head's own table narrowed that row's globs; passes a full block; a head with no merge base with baseRefOid exits 2; `ready.py --scoped` passes a scoped block covering its diff (exit 0), fails one with a needed row skipped and the same block without `--scoped` (exit 1), and fails with no merge base. |
| [REQ-V265-06] | **A factory task run gates its scope.** In a task run the gate run SHALL pass `--scope <run base>` (the sandbox's base commit, `orchestrator/prepare.py#setup`), in the gate container and on the host; `gatebox.export` SHALL also fetch that commit at depth 1 so the export can name the changed paths. The board SHALL read a skipped row as not run, not as failed. No config key: a project without the column gets every row, as today. When the round was scoped, `assemble` SHALL run the base's `ready.py` with `--scoped` (the PR targets the integration branch); when it was not (an older `gates.py` or `ready.py` at the base), without it. | `orchestrator/tests/gates_test.py`: `gatebox.argv(..., scope=sha)` ends with `--scope <sha>`; `export(..., base=sha)` leaves both commits in the export and `git diff --name-only <sha> HEAD` there names the head's change; `board_model.parse_gate_rows` reads `skipped (out of scope)` as `todo`; `Gates.gate_container` on a stub run, with `gatebox.export` and `gatebox.run` mocked, builds a docker argv ending `--scope <base>` and exports with `base=<base>`; `assemble.pr` on a scoped green round passes `--scoped` to ready.py and stays ready, and on an older kit passes none. |
| [REQ-V265-07] | **Specter's own table says what each row checks.** `.specs/steering/spec-rules.md` SHALL gain the column: G1 stays an always row (cheap, reads every file); G2, G3, G4 and G6 get globs swept from the paths their scripts read, widened on any doubt, and together they claim every tracked path of a docs-only, a kit-only and an orchestrator-only change. §7 gains one sentence on the column. | `tests/gates_head_test.py`, on the repo's own table: `docs/x.md` and `.specs/features/x/tasks.md` give G1 and G4; `orchestrator/x.py` gives G1 and G6 at least; `kit/scripts/x.py` gives every row; `.gitignore` gives every row; every path `git ls-files` lists today is claimed by a glob or listed in the test as an intended fallback. |
| [REQ-V265-08] | **Proof on a scratch copy of specter and on this story's own PRs.** A factory run of a docs-only task on the scratch copy SHALL gate each round with the scoped set, and every task head of this story whose PR merges after task 2 is on `story/gates-by-impact/integration` SHALL be gated with `gates.py --head ... --scope origin/story/gates-by-impact/integration`, gates.py and the bar run from a worktree of the story tip that holds task 2. Task 2's own head, and task 1's, are gated without `--scope`: the base the bar runs from cannot read a scoped block until task 2 is on it. | `docs/evals/` gets a dated eval: the run's rounds, the rows each ran and skipped, and the round times against run 9's 13.5 min; per task PR the scope line (none for tasks 1 and 2); the transcript of the first scoped merge (task 3 or 4, whichever merges first after task 2); the story tip's full `gates.py --head` block. |
| [REQ-V265-09] | **Everything else stays as it is.** No new dependency; kit scripts stay Python 3.8 clean and inside their line budgets; `spec_lint.py`'s broken-link check changes only to skip link syntax in inline code (#681); `pr_body.py`'s gates-verdict pattern also knows the scoped verdict, so a scoped verdict line inside a Review block is classed as a gates verdict line, not the review's VERDICT; every gate green. | `tests/merge_bar_test.py`: a Review block holding `VERDICT: CLEAN` and `- verdict: ready (2 passed, 3 out of scope)` is read with one review verdict, the scoped line classed as a gates verdict line, not the review's VERDICT; `tests/prop.py` property 11; `sh tests/gates.sh --docker` exits 0 at the story tip, run through `gates.py --head` with no `--scope`. |

> Superseded in part by v430 (#656): REQ-V265-03 and REQ-V265-04 no longer hold where `spec-kit.json` sets
> `gates_docs_rows`. A `--head` run scoped at its base that ran every row or the docs rows writes the green marker,
> and `provenance.py` without `--scoped` takes a docs-only scoped block (v430, "Docs-only heads").

## Out of scope

- **Scope by the task's Touches.** The diff is the truth; a worker can change files outside its Touches (design.md Q2).
- **Scope inside a row.** A row is the unit: G3's sections or G6's cases are not picked by path. `SELFTEST_ONLY` and
  `ORCH_SELFTEST_ONLY` stay partial runs that fail the gate (`tests/gates.sh`).
- **More CPUs or new lanes in the gate box.** `box_cpus` is config and already 6 on the live config (8-CPU VM); `gates_parallel`
  already runs G3 and G6 side by side (design.md Q6).
- **`ready.py`'s own readiness check accepting a scoped block by default.** Without `--scoped` it stays strict. `--scoped` is
  opt-in, for a factory task PR into its integration branch; the bar is still the acceptance.
- **A scoped run of the story tip or of a push to the default branch.** Never: that is the point of REQ-V265-04.
- **The bar's base pin.** `merge_bar.py#land` pins the head (`sha=`) but not the base: a retarget to `main` between
  step 5's re-read and the merge call could land a scoped block, reported only afterwards (exit 3). Older than this
  story; rulesets on `main` (a required review) close it. Named in the story PR's not-in-this-PR.
