# v265 Gates by impact — Design

One idea, three places. **The table** says which paths each row checks, in an optional `Runs on` column. **`gates.py
--scope REF`** reads the changed paths since REF, runs the rows they can affect, and prints the others as skipped, with a
scope line and a verdict that names the skipped count. **The bar** accepts such a block into a story branch only, and only
when the rows the base's table needs for the PR's own diff all passed; into `main` nothing changes, and the story tip is
gated in full (v260's tip gate for a factory story, a full `gates.py --head` for a story built by hand). The factory passes `--scope <run base>` in each task run's gate rounds; the session passes it at
each task PR head.

Trust: `kit/scripts/*`, `tests/*` and `.specs/steering/*` are the trust row of `.specs/steering/autonomy.md`, so tasks 1
to 3 are built by hand on deep and reviewed deep and adversarially; task 4 touches `orchestrator/*`, which is guarded:
built by hand on deep, reviewed deep. The table edit (task 3) is a change to rules and gates, on the maintainer's reserved
list (`kit/roles/README.md`, note 5): it ships in the story PR he merges. **No shell in this story**: no new guard line
needs a `# guard:` section, so every case lives in the Python test file named per task, and `.githooks/pre-push` is not
changed (Q5 a). AGENTS.md: none. Task PRs merge into
`story/gates-by-impact/integration` at the bar; the maintainer merges the story PR.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `kit/scripts/gates.py#gate_rows` | The table reading; gains `globs=True`, its default return unchanged | tasks 1, 2, 3 |
| `kit/scripts/gates.py#gate_table` | Rows, lanes (`gates_parallel`), `not run` after a failure, the block | task 1 |
| `kit/scripts/gates_head.py#mark_green` | The green marker; a scoped run never calls it | task 1 |
| `kit/scripts/tiers.py#hit` | Glob matching: `fnmatch`, `*` crosses `/`, the folded key too | task 1 |
| `kit/scripts/ready.py#check_gates` | The block check the bar runs; gains `need` | task 2 |
| `kit/scripts/provenance.py#check` | The base's table at `baseRefOid` (`tiers.profile_at`), the head, the block | task 2 |
| `kit/scripts/merge_bar.py#merge` and `#provenance_head` | The default-branch refusal before provenance runs; the child's argv | task 2 |
| `orchestrator/gatebox.py#export` and `#argv` | The gate container's export and command; each gains one optional argument | task 4 |
| `orchestrator/gaterun.py#gate_container` and `#gates_host` | The two gate runs of a task round | task 4 |
| v260's `tip_gates` (v260 requirement 07, the tip gate) | The story tip's full gate run, through `gatebox.argv` with no scope | tasks 4, 5 |

## Approach ([REQ-V265-01] to [REQ-V265-09])

| Piece | Where | When | REQs |
|---|---|---|---|
| The column | `gates.gate_rows(text, globs=True)`; the template and §7 say it | a table read | [REQ-V265-01] |
| The scope and the scoped block | `gates.changed()`, `gates.scope()`, `gate_table(..., scope=)`, `--scope REF` | every scoped run | [REQ-V265-02] |
| No green marker for a scoped run | `main`'s `full` flag | a green `--head --scope` run | [REQ-V265-03] |
| Strict stays strict | `check_gates` with no `need`; `provenance.py` with no `--scoped`; v260's tip gate | every check into `main` | [REQ-V265-04] |
| Scoped into a story branch | `check_gates(need=)`, `provenance.py --scoped`, `merge_bar.py` | each task PR at the bar | [REQ-V265-05] |
| Factory rounds | `gatebox.export(base=)`, `gatebox.argv(scope=)`, `gaterun.py`, `board_model.py` | each task round | [REQ-V265-06] |
| Specter's table | `.specs/steering/spec-rules.md` | task 3 | [REQ-V265-07] |
| Proof; nothing else changed | `docs/evals/`, every task head | task 5; every task | [REQ-V265-08] [REQ-V265-09] |

### The column ([REQ-V265-01], Q1 a)

```
| # | Gate | Command | Runs on |
|---|---|---|---|
| G1 | Shell syntax and hygiene | `sh tests/gates.sh --docker --only G1` | |
| G2 | Example specs lint and citations | `sh tests/gates.sh --docker --only G2` | `examples/acme-shop/*` `kit/scripts/*` |
```

`gate_rows` already reads cells by header name, so a fourth column changes nothing for its current callers. With
`globs=True` it also returns the code spans of the `runs on` cell (header matched case-blind, as `gate` and `command` are).
Words without backticks in the cell (`always`) are no glob. The default return stays `(label, command)`: `gatebox.rows`,
`spec_lint`, `ready`, `provenance` and `tests/prop.py` case 3 unpack pairs.

### The scope ([REQ-V265-02], Q2 a, Q4 a)

Two small functions in `gates.py`, under its 500-line budget (346 lines today):

- `changed(root, ref)`: `git rev-parse --verify --quiet --end-of-options REF^{commit}`, and from then on only that
  40-hex sha, never REF, as `gates.py#main` does for `--head`; `<B>` = `git merge-base <sha> HEAD`, or the sha when that
  has no answer (the factory's export holds the base and the head at depth 1, and the base is the task's fork point);
  `git diff --no-renames --no-relative --ignore-submodules=none --name-only -z <B>` (the working tree against `<B>`: equal
  to HEAD in an export and in `--head`'s copy, the edits too in a hand run; `--ignore-submodules=none` as
  `orchestrator/build.py:66` does, so a gitlink bump under `ignore = all` is not hidden) plus `git ls-files --others
  --exclude-standard --full-name -z`, both run at the repo top, so every path is from the top whatever `diff.relative`
  or the cwd say. Returns `(paths, B)` or `(None, why)` on any git failure. `--no-renames` lists both ends of a rename.
- `scope(rows, paths, rules)`: `(labels, why)`. Every label, with the reason, when `paths` is None or empty; when a path
  is `rules` (the Gates table file being run, from the top), `kit/scripts/gates.py`, `kit/scripts/tiers.py` or
  `kit/scripts/spec_lint.py`, also under `.specs/kit/scripts/` (a rules change: an edited command in a skipped row
  would otherwise never run inside the story); or when a path matches no glob of any row (the first such path is
  named). Else the always rows plus each scoped row with a matching glob. The matching is `tiers.hit`'s: `gates.py` loads `tiers.py` by path, as it loads `scan_text.py` in `evidence`,
  only when `--scope` is given (`tiers` pulls in `spec_lint`, which a plain run does not need). A load failure is a
  scope of every row, never a skipped row.

The scope is computed once, before the first row runs: in the gate box the export's `.git` is on the writable mount
and the rows run worker code, so nothing a row writes can widen or narrow it. `gate_table` gets the labels: a row outside them prints `skipped (out of scope)` and is not run; a lane runs only its rows
inside them. The scope line goes before `- started at:`. A failure still turns the later in-scope rows to `not run`.

```
### Gates
- G1 Shell syntax and hygiene: pass (G1: 412 shell files parse)
- G2 Example specs lint and citations: skipped (out of scope)
- G3 Selftest: skipped (out of scope)
- G4 Specter's own specs and README: pass (look_check: ok)
- G6 Orchestrator selftest: skipped (out of scope)
- scope: 3 changed paths since 0f26ff7; 2 of 5 rows
- started at: 1a2b3c4
- commit: 1a2b3c4
- verdict: ready (2 passed, 3 out of scope)
```

### No green marker ([REQ-V265-03], Q5 a)

`main` sets `full = False` when `--scope` is given, as it does for `--file`, so `mark_green` is never called for a scoped
run, even one whose scope was every row. No other marker is written; the pre-push hook is not changed.

### The bar ([REQ-V265-04] [REQ-V265-05], Q3 a)

`check_gates(text, labels, head, ranged, staged=False, need=None)`. With `need` None nothing changes. With a set: `ROW`
also reads `skipped (out of scope)`; a label outside `need` passes when it reads `pass (...)` or skipped; a label inside
`need` must read `pass (...)`; the verdict may be `ready (N passed, S out of scope)`.

`provenance.py --scoped`: after the base's rows are read, `B` = `git merge-base baseRefOid head`, the paths =
`git diff --no-renames --no-relative --ignore-submodules=none --name-only -z B head`, `need` =
`gates.scope(rows_with_globs_at_the_base, paths, rel)`. A merge base with no answer, or any git failure, is a `Fail`
(exit 2, refused): `_lib.git` raises by default, and the call keeps that. The base's
table, never the head's: a head that narrows a row's globs cannot narrow its own check. The PASS line adds `scoped: <k> of
<m> rows`. Everything else (the head, the review, the merge walk) is unchanged.

A base table that changes between the factory round and the merge (task 3 landing, say) can need rows the block
skipped: the bar refuses, and the task is gated again (fail closed). `orchestrator/README.md` says so in one line.

`merge_bar.py#provenance_head` appends `--scoped`, and its docstring's step 3 says so. Step 1 already refuses a base that is the default branch, so the flag
never reaches a PR into `main`. Provenance run by hand stays strict.

`ready.py --range A...B --scoped` (opt-in, 2026-12-18, controller on the maintainer's delegation, #76): the factory's
assemble step runs ready.py on a task PR into its integration branch, and a scoped round would otherwise always end
as a draft. `need` comes from `ready.scoped_need`, the one helper `provenance.py --scoped` also calls (the rules path
from the repo top). Without the flag ready.py stays strict; `--scoped` refuses `--auto-merge` and a missing `--range`.

`pr_body.py`'s `GATES_VERDICT` gains the optional `, \w+ out of scope`, so a scoped verdict line inside a Review block is
classed as a gates verdict line, not the review's VERDICT, as `ready (N passed)` is today (without it, the line would
count as a second review verdict).

### The factory ([REQ-V265-06])

`gatebox.export(sandbox, head, dest, base=None)`: with `base`, one more `git fetch -q --no-tags --depth 1` of it before the
checkout. `gatebox.argv(..., scope=None)`: with `scope`, `--scope <sha>` appended after `--file`. `gaterun.py` passes
`base=self.base` and `scope=self.base` in `gate_container`, and `--scope self.base` in `gates_host` (the task worktree
has the history). v260's `tip_gates` calls both without them: the tip runs every row. `board_model.GATE_ROW` does not
match `skipped (out of scope)` today, so the row is dropped from the board; it gains that form and maps it to `todo`, so
the board shows a skipped row grey.

The gate box's `--file <base table>` is the base's table, so the factory scopes with the base's globs, the same ones the
bar checks.

## What each step costs and saves

Working rule 25: every check says what it removes. Times are estimates unless named as measured.

| Step | Adds | Saves (Removes:) |
|---|---|---|
| `changed()` and `scope()` | two git calls, under 1 s | for a docs-only task, G2, G3 and G6 per round: most of the 13.5 min measured per round in run 9, an estimated 10 min or more of it |
| Scoped verdict at the bar | one merge-base and one diff in provenance, under 1 s | the 5.5 min measured `gates.py --head` per task head shrinks to the scoped rows |
| Full gate at the story tip (v260's tip gate for a factory story, task 5's `gates.py --head` for this one) | none new | the risk a map misses a cross-path break: caught at the story tip, before `main` |
| Rules-file override in `scope()` | one set lookup | an edited gate command skipped inside the story because a project glob claimed the table file |

## Decisions

### Q1 Where does the path to row map live?
- a: An optional `Runs on` column in the project's Gates table, backticked globs per row; an empty cell, or no column, runs the row always — one place to read what runs and on what; back-compat for free (no column = every row, as today); the table is already guarded and treated as code; any edit changes its blob, so the marker and `ready.py`'s table check see it.
- b: A `gates_scope` map in `spec-kit.json` keyed by gate id — the table stays as it is; two places to keep in step, and a renamed gate silently drops its map.
- c: A separate `## Gate scope` table in `spec-rules.md` — readable; a second table to parse and to keep in step with the first.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

### Q2 What is the scope computed from?
- a: The diff of the gated tree against the merge base with REF (the story branch), plus untracked files — the truth of what changed; a worker that edits outside its Touches still gets the rows those files need; works in any repo and by hand.
- b: The task's Touches (`orchestrator/dispatch.py#touched_paths`) — known before the build; misses what a worker changes outside them, and a session has no Touches to read.
- c: The union of both — safe; adds a factory-only input for no gain over a, since the diff already holds every changed file.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

### Q3 How is a scoped run marked and judged?
- a: Skipped rows print `skipped (out of scope)`, one `- scope:` line, a verdict naming the skipped count; the strict check stays as it is, so `main` refuses the block unchanged; `provenance.py --scoped`, passed only by the merge bar (which refuses default-branch bases), recomputes the needed rows from the base's table and the PR's diff — honest, and checked against git rather than the block's own claim.
- b: Reuse `gates_partial_env`: a scoped run sets a listed variable — no marker, but the block looks full, so it lies about what ran, and the bar cannot tell.
- c: A second heading, `### Gates (scoped)` — visible; every reader of `### Gates` (`pr_body.py`, `ready.py`, the factory's tripwire, the board) needs a second case.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

### Q4 Which rows always run, and what does an unclaimed path do?
- a: A row with no globs always runs; a changed path no glob of any row matches makes the run every row — the safe default: a new folder nobody mapped is gated in full until someone claims it; the project chooses its cheap always rows (specter: G1).
- b: A row with no globs always runs; an unclaimed path adds nothing — more skipping; a forgotten folder is checked only by the always rows until the story tip.
- c: A fixed kit list of always rows — no project choice; the kit cannot know which rows are cheap.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

### Q5 What does a scoped run mean for the pre-push hook's skip?
- a: Nothing: no marker, so the push runs every row — simplest; a session pays the full run at each task push, more than today.
- b: A scoped marker under `specter/scoped/`, honoured only when no pushed ref is the default branch — the task push costs nothing extra; a push to `main` still needs the green marker or a full run; the bar checks the scope again at merge.
- c: Sessions push scoped heads with `SPECTER_SKIP_GATES=1` — no code; turns the guardrail off by habit.
- recommended: b
- decided: a 2026-12-17 controller (maintainer's delegation, #76). The hook is not enabled in the maintainer's clone (`core.hooksPath` unset) and the factory never pushes through it, so a scoped marker buys nothing on today's paths; it would add a second marker kind, a hook edit and a shell test, each `.sh` edit a prompt for the maintainer.

### Q6 Do the gate box's CPUs and lanes belong in this story?
- a: No: `box_cpus` stays config (4 on the live config from run 11, #653; 6 since 2026-12-17, on the 8-CPU `factory` VM) and `gates_parallel` already runs G3 and G6 side by side — the story stays small, as the maintainer asked; the proof measures with the live config.
- b: Raise the shipped default `box_cpus` here — one line; changes every project's box size, which is a host decision, not the kit's.
- c: Run every row in its own lane in the box — faster on many cores; rows that share writable paths break, which `gates_parallel`'s opt-in exists to prevent.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

## Choices made here

| Choice | Why |
|---|---|
| One flag, `--scope REF`, in both modes | The factory's box and a session's `--head` run compute the scope the same way, from the trusted gates.py and the table it runs |
| The bar recomputes the scope, from the base's table | The block's own scope line is the head's claim; provenance's job is that claims agree with git |
| `merge_bar.py` passes `--scoped`, provenance stays strict by default | The bar already refuses a default-branch base; a hand run of provenance on a story PR keeps today's verdict |
| The export fetches the base commit | The trusted gates.py names the changed paths inside the box; the orchestrator does not pass a list the worker could shape |
| No green marker for any scoped run, even one that ran every row | One rule, no special case |
| No hook change (Q5 a) | `shortcut: a scoped head pays the hook's full run where the hook is enabled; upgrade trigger: a scoped push becoming the slow step` |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Scope by diff in gates.py, checked again at the bar, full at the tip** | Docs-only rounds in minutes; the block says what ran; `main` unchanged | One column, one flag through three scripts, one argument through the factory | The scope line in every block; skipped rows grey on the board; revert a task PR to drop a piece; delete the column to go back to every row | — |
| Do nothing | No change | 40 of 62 min of gates on a docs task (run 9); 5.5 min per head | — | The maintainer asked for it next |
| Pick tests inside rows (G3 sections, G6 cases) | Finer; even a kit change skips most of G3 | A map per section, in shell; the partial-run guard would need to change | Many more ways to be wrong | A row is the unit the table, the bar and the block know |

**Fit:** milestone 0.15.0, the gate inspection seat of #597. Verdict: prio (the maintainer's order, before v270).

**Reversibility and future look:** two-way doors. Without the column a project gets today's runs; removing `--scoped`
from the bar restores the strict check. A later story can scope inside rows (section globs) on the same `scope()`.

## Tests

- `tests/gates_head_test.py` (existing, G3 section 11): the column, `changed()`, `scope()` and its fallbacks, the scoped
  block and verdict, lanes, no green marker for a scoped run; a `tiers` load failure gives every row; the rules-file
  override; REF resolved once (`--end-of-options`); a gitlink under `ignore = all`; `diff.relative=true` from a
  subfolder; the scope fixed before the first row; specter's own table (task 3).
- `tests/merge_bar_test.py` (existing, G3 section 33b): `check_gates` with and without `need`; the bar's `--scoped`;
  `pr_body`'s scoped verdict pattern; `provenance.py` with and without `--scoped` against a fake gh and a temp repo,
  and its exit 2 on a head with no merge base.
- `orchestrator/tests/gates_test.py` (existing, G6 o7): `argv` with and without a scope; `export` with a base;
  `board_model.parse_gate_rows`; `Gates.gate_container` on a stub run (mocked export and run) passing the run base.
- No shell: no new guard line needs a section.

## Rollout / rollback

Projects get the flag and the column on upgrade; nothing changes until a table has the column and a caller passes
`--scope`. The factory passes it on the next release; specter's own table gets the column in task 3. Rollback: revert the
task PR; deleting the column alone returns every run to every row.

## Spec and doc impact

`kit/templates/steering/spec-rules.md` (the column, commented), `.specs/steering/spec-rules.md` (§7 and the table),
`kit/docs/upgrading.md` (the column, `--scope`), `docs/reference.md` (`gates.py --scope`, `provenance.py --scoped`),
`orchestrator/README.md` (scoped rounds), `CHANGELOG.md`. AGENTS.md: none.

## Tasks

Order: 1; then 2, 3 and 4 built in parallel; 2 merges first, then 3 and 4 are gated with `--scope` from a worktree of the
story tip that holds task 2; then 5. The full task text is in tasks.md.

### Task 1
- **Touches:** `kit/scripts/gates.py` (`gate_rows`, `changed`, `scope`, `gate_table`, `mark_green`, `main`, the docstring),
  `tests/gates_head_test.py`, `kit/templates/steering/spec-rules.md` (the column, as a comment), `kit/docs/upgrading.md`
  and `docs/reference.md` (one line each).

### Task 2
- **Touches:** `kit/scripts/ready.py` (`ROW`, `check_gates`; `main`'s table comparison reads `gate_rows(globs=True)`, so a
  `Runs on` edit goes to the human; `--scoped`, opt-in, `need` from the helper provenance uses), `kit/scripts/provenance.py` (`--scoped`, `check`, the docstring),
  `kit/scripts/merge_bar.py` (`provenance_head`: `--scoped`; the docstring's step 3), `kit/scripts/pr_body.py`
  (`GATES_VERDICT`), `tests/merge_bar_test.py`, `docs/reference.md` (one line).

### Task 3
- **Touches:** `.specs/steering/spec-rules.md` (the table, §7), `tests/gates_head_test.py` (the own-table cases), `tests/spec_view_test.py` (folders only, as G4 renders; added 2026-12-18, controller on the maintainer's delegation, #76).

### Task 4
- **Touches:** `orchestrator/gatebox.py` (`export`, `argv`, `takes_scope`), `orchestrator/gaterun.py` (`gate_container`, `gates_host`),
  `orchestrator/board_model.py` (`GATE_ROW`, `parse_gate_rows`), `orchestrator/assemble.py` (`pr`), `orchestrator/tests/gates_test.py`,
  `orchestrator/tests/operations_tip_test.py`, `orchestrator/README.md` (one paragraph). Widened 2026-12-18 (controller,
  maintainer's delegation, #76; recorded on #653): a scoped round's PR needs `ready.py --scoped` (task 2), passed by `assemble.pr`
  under the same `gatebox.takes_scope` probe as the rounds, which needs both the base's `gates.py --scope` and `ready.py --scoped`.
  Widened again 2026-12-18 (same delegation): `orchestrator/tests/sections/line.sh`, o4's fixture. It logged env whenever the
  base's `tiers.py` was imported, so `gates.py --scope` importing it inside the gates child (DOCKER_* on purpose) read as a
  leak; it now logs only when `tiers.py` or `ready.py` is the child's own script, or the child is `python3 -c` (the trust check).
  And `orchestrator/tests/sections/container.sh`: o6 pins the gate container's exact argv, which now ends `--scope <run base>`.

### Task 5
- **Touches:** new `docs/evals/2026-12-18-v265-gates-by-impact.md` (dated the day it runs), `CHANGELOG.md`.

### Task 6
- **Touches:** `kit/scripts/spec_lint.py` (`CODE`, `broken_links`), `tests/prop.py` (property 11). Found by the live proof (#681).

### Task 7
- **Touches:** `tests/gates_head_test.py` (`FALLBACK_DIRS`, `all_claimed`). Found by the live proof's tip gate on the scratch copy (#669).
