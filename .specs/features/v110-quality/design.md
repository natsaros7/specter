# v110 Whole-repo quality pass — Design

This pass is tasks 1 to 14 of the audit's 23 PRs ([report](../../../docs/reviews/2026-11-30-whole-repo-audit.md));
15 to 23 are deferred to the backlog (D3). D1 split the 23: eleven to the maintainer (the fixes 1 to 4, the gate changes
5, the selftest runner 10, the `Workspace` class 15, the parser merge 16 and the hardening 20 to 22) and twelve to the
controller (the property tests 6, the moves 7, 8, 9, 11 to 14, 17 to 19 and the re-audit 23). D4 widens that: for the
rest of the pass the controller merges the maintainer's tasks too. The audit's sequence is kept. Every behaviour piece
it had placed inside a move PR became its own task (the timed git of finding 13 in 20, the `run_group`/`child_env`
convergence in 21, the selftest runner in 10, the `Workspace` class in 15), so every move PR is a pure move.

## Kinds of PR and who merges them

| Kind | Rule | Merged by |
|---|---|---|
| **Move** | Code moves verbatim, names may go public, imports change. No observable behaviour changes ([REQ-V110-11]). A consolidation is a move only when a differential test shows the copies agree on every input the old callers accepted. | The controller, at the bar in #110: green gates at the head, a clean Opus review at the head, `provenance.py` PASS, property tests green ([REQ-V110-17]). Trust layer included. |
| **Tests** | Adds or reorganises tests; product code unchanged. | The controller, at the same bar. |
| **Behaviour (trust layer)** | Changes what the trust layer does: the orchestrator's containment, gate running, review parsing, screening, push (`task.py` and its station modules (#259), `gatebox.py`, `specter_run.py`'s runner and git), the kit's decision scripts (`gates`, `tiers`, `ready`, `sort_diff`, `scan_text`, `spec_lint`, `provenance`), gate definitions and `AGENTS.md`. | The maintainer (D1). |
| **Behaviour (other)** | Changes behaviour outside the trust layer. | The maintainer (D2 for task 4). |

The audit marks its PR 1 "trust: no", but every change in it lands in `orchestrator/task.py` or the journal, and
`task.py` is on its own trust-layer list. This design follows the list: task 2 goes to the maintainer.

D4 overrides the "Merged by" column for the rest of the pass, except the AGENTS.md rows (`/writing-for-agents`), releases and settings, which stay with the maintainer. Rows 15 to 23 are deferred (D3).

| Task | Audit PR | What | Kind | Merged by |
|---|---|---|---|---|
| 1 | 0 | #159 symbol citations; convert citations into files this feature edits | Behaviour (trust) | maintainer |
| 2 | 1 | Findings 1, 6, 7: `num` guard, bounded prompts, board slice and throttle | Behaviour (trust) | maintainer |
| 3 | 2 | Findings 4, 5: `orchestrator/scan.py`, the orchestrator fails closed; one unsafe-character class | Behaviour (trust) | maintainer |
| 4 | 3 | Finding 2: uninstall keeps edited files, the hook in MANIFEST, a backup dir with no MANIFEST; install globals into a context (19) | Behaviour (other) | maintainer (D2) |
| 5 | 4 | Finding 11, checks 1, 2, 4: G1 over every shell file by `find`, AGENTS.md rows, `hygiene.py` | Behaviour (trust), Human-required for AGENTS.md | maintainer |
| 6 | 5 | `tests/prop.py`, properties 1-7 and 9 on today's code | Tests | controller |
| 7 | 6a | `tests/lib.sh`, `tests/sections/*.sh`; runner semantics unchanged | Move (tests) | controller |
| 8 | 6b | Fixture builders `pr_text`, `profile`; renamed one-letter helpers | Move (tests) | controller |
| 9 | 7 | `orchestrator/selftest.sh` into `orchestrator/tests/`, shared lib and fake gh; runner semantics unchanged | Move (tests) | controller |
| 10 | 6a, 7 | One shared runner: a subshell per section, every failure reported; `gates.sh`, `pre-push`, AGENTS.md | Behaviour (trust), Human-required for AGENTS.md | maintainer |
| 11 | 8 | `specter_run.py` into procs, config, journal, runner, specs, thin CLI | Move | controller |
| 12 | 9a | `task.py` into stations on a line (#259 step 1): shared `halt`, `stream`, `workspace`, `record`, `dispatch` | Move | controller |
| 13 | 9b | Stations `prepare`, `passlist`, `build`, `gaterun`, `review`, `assemble`, `publish`, `escalate`; reconcile in `resume.py` (one PR with 12 and 14) | Move | controller |
| 14 | 9c | `task.py` is the line: `run_task` and the fix-round loop | Move | controller |
| 15 | 9c | `workspace.py`'s mixin into a `Workspace` object; typed handoffs between stations (#259 step 2) | Behaviour (trust): rewires the containment code | maintainer (deferred, D3) |
| 16 | 10 | One `### Gates` block parser, one table-row reader, one capped read; properties 8, 10 | Behaviour (trust): the copies differ today | maintainer (deferred, D3) |
| 17 | 11 | `spec_lint.py` into `gitrefs.py`, `cites.py`, `members.py` | Move | controller (deferred, D3) |
| 18 | 12 | `tiers.py` into `evidence.py` | Move | controller (deferred, D3) |
| 19 | 16 | Split `evidence` and `lint_all` under the 80-line function budget, under a seeded old-against-new differential test | Move (split) | controller (deferred, D3) |
| 20 | 13 | Kit hardening: finding 13 timed git, finding 18 (`spec_sync_check`), finding 20 (the 3.8 compile), the kit's dead code (17) | Behaviour (trust) | maintainer (deferred, D3) |
| 21 | 13 | Orchestrator processes: `run_group`, `child_env`, `preflight`, `_lint`, the worktree-add merge, `run_task`'s `repo`, the `report` key | Behaviour (trust) | maintainer (deferred, D3) |
| 22 | 13 | The gh-wrapper merge | Behaviour (trust) | maintainer (deferred, D3) |
| 23 | 14 | Fresh audit, lower every pinned budget | Tests and config (budgets only tighten) | controller (deferred, D3) |

## Order constraints

- Task 1 (#159) goes first. Every later task edits a file that specs cite by line: `task.py`, `spec_lint.py`,
  `gates.py`, `install.py` and `tests/selftest.sh` all hold `path:line` citations today. An edit before the conversion
  turns G4 red or leaves a citation silently wrong.
- Task 3 runs beside task 2 (the maintainer, 2026-11-30: "parallelize what you can"): they share `task.py` and
  `orchestrator/selftest.sh`, but in separate functions (`screened`, `gates_text` against `read_stdout`, `to_green`) and
  separate selftest sections (o11 against o4, o8, o10).
- Task 6 (properties) goes before the moves of tasks 11 to 19, so its properties pin the code they move.
- Tasks 7 to 9 (the selftest splits) come after the fix tasks 2 to 6, which all add red-first cases to the two
  selftests. A verbatim move of a file that four open PRs are adding to only buys conflicts. Task 10 changes the
  runner once both files are split, so one PR changes one shared runner.
- Tasks 12, 13 and 14 land as one PR (#259 step 1), after task 9's selftest split. Task 15 needs `workspace.py` (12).
- Task 16 needs `review.py` and `gaterun.py` (13). Task 17 needs task 16, which moves
  `spec_lint`'s table readers onto `gates.split_row` before `spec_lint` is split. Task 18 needs `gitrefs.py` (17).
  Task 19 needs `evidence.py` (18).
- Task 20 needs `gitrefs.py` (17). Tasks 20, 21 and 22 run in that order: 21 needs `procs.py` (11) and edits
  `task.py` after the moves, and 22 edits `provenance.py` after 20 moves its git calls onto `gitrefs.git`, which leaves
  `provenance.run` with gh calls only. Task 23 comes last.
- Task 4 touches only `install.py`, selftest section 6 and `upgrading.md`, so it runs beside tasks 2 and 3 (`after: 1`). Every other
  task waits for the open tasks numbered below it (`next-task.md`'s rule).

```mermaid
flowchart LR
  T1[1 cites] --> T2[2 usage, prompts, board] --> T3[3 screen, chars] --> T5[5 G1, hygiene]
  T1 --> T4[4 uninstall] --> T5
  T5 --> T6[6 properties] --> T7[7 tests split] --> T8[8 fixtures] --> T9[9 orch tests split] --> T10[10 runner]
  T10 --> T11[11 specter_run split] --> T12[12 stream, review] --> T13[13 gatebox] --> T14[14 verify, publish]
  T14 --> T15[15 Workspace] --> T16[16 one parser] --> T17[17 spec_lint split] --> T18[18 evidence] --> T19[19 long functions]
  T19 --> T20[20 kit hardening] --> T21[21 orchestrator processes] --> T22[22 gh wrapper] --> T23[23 re-audit]
```

## Module map

### `orchestrator/task.py`: stations on a line (#259; 1,176 lines at `eef1d1d`)

Each station does its part and hands its work to the next; `run_task` is the line and calls them in order; the journal,
the kept evidence and the plan row are the recorder every station writes to. Step 1 (tasks 12 to 14) is a pure move: each
station is a mixin whose methods move byte for byte, and `TaskRun` stays the carrier. Step 2 (task 15) gives each station
a typed handoff in and out and cuts the places where one station still reads another's state through the carrier.

```
0 precheck   TaskSpec{cfg, sandbox, feature, n, plat}       -> ok | exit code
1 reconcile  TaskSpec + journal + platform                  -> fresh | exit | repost | recover; then the claim
2 prepare    TaskSpec + work dir                            -> Workspace{base, head, worktrees, invariants}
3 pass list  Workspace                                      -> PassList{text, round0}
  loop, bounded by ROUNDS: 4 build -> Built{head, report}; 5 gates -> GateResult{rc, output}; 6 review -> Verdict{tier, rows, feedback}
7 assemble   Workspace, report, last gate output, Verdict   -> PrText{pr.md, ready, stop}
8 publish    Workspace, branch, PrText, advisories          -> Published{pr url, number, follow-up}
9 escalate   Halt, the run's ledger                         -> exit 1 (3 on STOP)
```

| Module | Kind | Holds |
|---|---|---|
| `halt.py` | shared | `Halt` |
| `stream.py` | shared | `num`, `read_stdout` and its parsers, `_open_regular`, the `*_MAX` caps, `USAGE` |
| `workspace.py` | shared | `Workspace`: worktree git, invariants and `verify`, `commit`, `guarded`, `kit`, `check_remote`, `gates_env`; `read_report`, `tail_text`, `_manifest`, `_cleanup` |
| `record.py` | shared | `Record`: `mark_start`, `keep`, `body`, `plan_row`, `soft_row`; `pr_text`, `_keep`, `_stopped` |
| `dispatch.py` | shared | `Dispatch`: `dispatch` (one retry on a network error), `box`, `usage`, `spec`, `task_line`; `ROUNDS`, `FAMILY_TIER` |
| `prepare.py` | station | `precheck`, `run_setup`; `Prepare`: `prepare`, `setup`, `preflight`, `check_gates` |
| `resume.py` | station (reconcile) | the resume table, `resume`, `unmerged`; `Reconcile`: `claim`, `recover` |
| `passlist.py` | station | `PassList.pass_list` |
| `build.py` | station | `Build`: `build`, `trust_check` |
| `gaterun.py` | station | `Gates`: `gates`, `gate_container`, `gates_host`; `env_fault` (not `gates.py`: `kit/scripts` shares `sys.path` in `tests/prop.py`) |
| `review.py` | station | `Review`: `tier`, `screened`, `review`; `parse_review`, `HEADER`, `MASK`, `KNOWN` |
| `assemble.py` | station | `Assemble.pr`, `gates_text` |
| `publish.py` | station | `Publish`: `tripwire`, `push`, `push_platform`, `open_pr`, `opened`, `follow_up`, `finish` |
| `escalate.py` | station | `escalate` (the brief, journal line, post, board); `Escalate`: `post_escalation`, `publish`, `repost` |
| `task.py` | the line | `TaskRun` (the carrier: `__init__`, `to_green`, the fix-round loop), `run_task`; re-exports what the tests import |

Stations import shared modules only, with named exceptions step 2 removes: `assemble` reads `review.HEADER`, `prepare`
reads `resume.ESCALATED` and calls `resume.unmerged`, `escalate` reads `resume.ESCALATED`, and the shared `record`
calls `resume.proc_start`. Step 2 also cuts the reaches through the carrier: `recover` calling publish, `resume`
calling `repost`, `review` writing the workspace invariants, `assemble` reading review's rows and build's report,
`publish` reading assemble's `stop`.

### `orchestrator/specter_run.py` (420 lines, target about 60)

| New module | Moves there | Why |
|---|---|---|
| `procs.py` | `SAFE`, `NOCONF`, `ENV_ALLOW`, `GATES_ENV_EXTRA`, `_git` as `git`, `_show` as `show`, `_killpg`; task 21 adds `run_group`, `child_env` and the one worktree-add helper | One audited copy of the process and git rules |
| `config.py` | `die`, `warn_unknown`, `_runner`, `load_config`, `MODEL`, `ENV_NAME`, `BOX_ONLY`, `BOX_TOKEN` | Pure validation, its own tests (o1, o6) |
| `journal.py` | `STATE`, `Journal` (with task 2's step-closing render), `stop_requested`, `_prune_state` | The record the board and escalations read |
| `runner.py` | `box_cmd`, `_box_kill`, `run_role`, `_term_to_exit`, `BOX_M2` | Running one agent |
| `specs.py` | `TASK`, `AFTER`, `STATUS`, `FEATURE`, `task_items`, `ready_tasks`, `touches`, `preconditions`, `_lint`, `plan` | Reading a feature's spec |
| `specter_run.py` | `main` | CLI only; the `sys.modules.setdefault` workaround for the circular import goes, because nothing imports the CLI any more |

`task.py` and `gatebox.py` import the public names (`git`, `show`, `killpg`) instead of reaching into
`specter_run`'s private ones.

### Kit scripts

| New file | Comes from | Moves there |
|---|---|---|
| `kit/scripts/gitrefs.py` (~150) | `spec_lint` | the git hardening env (once), `git`/`gitz`, `fold`, `branch_ref`, `merged_ref`, `merged_commits`, `profile_at` |
| `kit/scripts/cites.py` (~110) | `spec_lint` | `CITE`, `parse_ranges`, `cites`, `repos`, and task 1's symbol lookup |
| `kit/scripts/members.py` (~200) | `spec_lint` | `registry`, `members`, `platform_tasks`, `lint_members` (not `platform.py`: kit scripts run with their own directory first on `sys.path`, so that name would shadow the standard library's `platform` for `uuid` and others) |
| `kit/scripts/evidence.py` (~200) | `tiers` | `evidence`, `earned`, `findings` |

`spec_lint.py` drops to about 450 lines and `tiers.py` to about 600. `ready`, `sort_diff` and `provenance` import
`gitrefs` instead of both whole modules, and `provenance` takes `REPO` from `track` instead of its copy. The installer copies `kit/scripts/` whole, so new files ship with no
installer change, and `tiers.GUARDED` already covers `.specs/kit/*`.

### Selftests

- `tests/lib.sh`: `gitq`, `sect`, `fail`, `pr_text` and `profile` (task 8), the fake gh. In task 7 `fail` is still
  `exit 1`; task 10 makes it end the section only.
- `tests/sections/`, every id listed:
  - `install.sh`: 2, 3, 4, 5, 5b, 5c, 5d, 6, 7, 8, 9, 15, 15b, 15c (4 lints a fresh install and needs 2).
  - `lint.sh`: 1, 1b, 5e, 5f, 5f2, 5g, 5h, 5i, 5j, 5k, 5l, 10, 11, 12, 13, 13a, 26, 28b.
  - `tiers.sh`: 13b, 13b2, 13b3, 13c, 13c2, 13c3, 13d, 13e, 14, 14b.
  - `ready.sh`: 11b, 11c, 11d, 11e.
  - `platform.sh`: 27, 27b, 27c, 27d.
  - The rest: `sort_diff.sh` (28), `scan_text.sh` (29), `eval.sh` (30, 31), `gh_tools.sh` (32, 33).

  Checked against `DEPS` at `7b6c341`, exactly one chain crosses a file: `13c3:13` (tiers.sh needs lint.sh). So
  `DEPS` stays.
- Task 7: `tests/selftest.sh` sources `tests/lib.sh` and then each section file into the one shell, in the files'
  order. `fail`, `DEPS` and `SELFTEST_ONLY` behave as today; only the layout and the order change, so the check is the
  sorted section-id list.
- Task 9: the same for `orchestrator/selftest.sh`: `orchestrator/tests/lib.sh` (`repo`, `cfg4`, `cfg6`, `fx`, the fake
  docker, the platform helpers) and `orchestrator/tests/sections/*.sh`, named for the station each section mirrors, with
  `orchestrator/tests/sections.order` and the order check of task 7.
- Task 10: one runner, `tests/run.sh`, used by both. It runs every section as `( . <lib>; <needed…>; <section> )`, so
  environment, `PATH` and helpers cannot leak between sections and one red check never hides the rest of its file.
  A subshell isolates variables, not files, so sourcing `<lib>` creates a fresh `TMP` (and `HOME` under it) for each
  subshell and removes it on exit. Without that, a needed section that already ran alone would rerun on its own
  leftovers (section 13's `commit -m base` finds nothing to commit).
  `DEPS` stays in the runner: the sections a needer needs (transitively, in `DEPS` order) run inside the needer's
  subshell before it, wherever they live, so no section body changes. A needed section that runs again inside a
  needer costs time; the PR reports the full run's time before and after. It prints every failing section and check,
  the skips, `N failed of M`, and exits 1 when any check failed. `SELFTEST_ONLY` and `ORCH_SELFTEST_ONLY` select
  section ids, and a run they leave empty fails ([REQ-V110-12]).
- The runner's own meta-check runs it over planted files in a temp dir: one file with two failing sections and one
  with a failing section print three failures, the summary says 3, rc 1. A second planted pair covers `DEPS` on a
  full run: a needed section that writes a file and fails if the file already exists, and its needer in another file.
  The pair passes both when the needed section runs alone and when it runs again inside the needer. A runner that swallows failures would make
  every gate green, so this check stays in the suite for good.

## The fixes

| REQ | Change |
|---|---|
| [REQ-V110-01] | `num` moves from `board_model` into a new `orchestrator/stream.py`; `read_stdout` and `board_model` import it. |
| [REQ-V110-02] | `install_hook` appends the hook to `OWNED`, so MANIFEST gets its blob; a hooks dir outside the repo gets no row (`shown` would print an absolute path). `uninstall` compares each file with its MANIFEST blob (`recorded` reads it) and removes only unedited files; edited ones are listed under `Kept (edited)`. With no MANIFEST it cannot tell edited from unedited, so it deletes nothing it recognises: each such file moves to `.specter-uninstalled/<same path>` and is listed; the hook moves to the flat `.specter-uninstalled/git-hooks/pre-commit`, because `.specter-uninstalled/.git/hooks/…` would hold a `.git` entry that `nested_repos` (`*/.git`, any case) and a later install read as a nested repo. A hook with no MANIFEST row (every install before this change, or a hooks dir outside the repo) is removed only when its bytes equal the installed `.specs/kit/hooks/pre-commit`, compared before `.specs/kit/` goes; otherwise it is kept and listed under `Kept (edited)`. `ROOT`, `UP`, `OWNED`, `ARGS` become one context object passed down (finding 19). |
| [REQ-V110-03] | `CITE` gains a `#symbol` tail. A symbol resolves to a definition line: Python `def`/`class`, a shell `name()` head, or a `class`/`interface`/`record`/`enum`/`function` declaration. None is "symbol not found", more than one is "ambiguous". The playbook's sha-pinned plain-text form, `` `path` (lines a-b at `<sha>`) ``, is recognised and left alone: never resolved against the tree, never warned on. The WARN, in features not Done or Dropped, covers a `path:line` into a file named in the feature's own `- **Touches:**` lines and one into `.specs/features/<other>/`, nothing wider. `#L12` stays a line citation. The conversion rewrites every `path:line` into a file in any task's Touches below, history features included, because citations FAIL in every feature; citations into shell section files, which have no `name()` head, take the plain-text form. |
| [REQ-V110-04] | A 20-line `orchestrator/scan.py` holds the loader. `screened` raises `Halt(1, "the injection scanner did not load (kit/scripts/scan_text.py): report withheld", kind="decision")` when the scanner does not load; `gates_text` and `proposal` withhold the report's text. `board_queue` keeps its own fail-open call. |
| [REQ-V110-05] | `scan_text.UNSAFE`, one character class (C0, C1, bidi, zero-width, tags, U+2028/2029); `sort_diff.q`, `tiers.label` and `ready` use it. `escalation.clean` keeps its own copy, pinned equal by a test: it builds Halt reasons, including the one above, so it must work when the scanner does not load. |
| [REQ-V110-06] | `to_green` sends the last gate output only, as its raw tail through `task.tail_text` (not `escalation.evidence`: it drops the `### Gates` block that o4c asserts), keeping its last `GATE_OUT_MAX = 64_000` bytes (the `GATE FAILED` line and the `### Gates` block are at the end; o4c asserts both survive), read with `errors="replace"`; the planner's diff is cut to `DIFF_MAX = 200_000` bytes and a `[diff cut at 200000 bytes]` line marks the cut. |
| [REQ-V110-07] | `collect` slices the reverse-sorted journal list to `MAX_RUNS` (50; the constant moves from `board_view` to `board_model`) before `build_run`; the escalations still waiting and today's totals then see only those runs, a `shortcut:` until a day runs more than 50 tasks. `Journal.write` renders only on the events in `RENDER_ON`, those that start a run or an agent step (`task_start`, `dispatch`) and those that close a step (`dispatched`, `dispatch_failed`, `gate`, `review`, `pr`, `pushed`, `escalated`, `stopped`), with no clock, so o8 counts renders exactly. |
| [REQ-V110-08] | Task 20: `gitrefs.git(root, *args, binary=False, timeout=600)`, used by every kit git call; a timeout exits 2 naming the command. The selftest passes `timeout=2`, so no env knob is needed. Task 21: `procs.run_group(cmd, timeout, **popen)` replaces the four signal-safe spawns, `procs.child_env(*extra)` the six env dicts. Deltas: `preflight` no longer kills the group after a clean exit, its rc is always an int, `_lint` gets the scrubbed env and a timeout. Task 22: one gh wrapper for `track`, `provenance` and `board_queue.refresh`. |
| [REQ-V110-09] | `spec_sync_check` exits 1 on an unreadable config in block mode and 2 on a bare `--range`. |
| [REQ-V110-10] | The dead code the audit lists goes: the kit's in task 20, `run_task`'s `repo` in task 21; `_runner` ignores `report` (21). |

## The new checks

`kit/scripts/hygiene.py` is a kit tool, so the lesson ships to any repo. Stdlib, configured by `spec-kit.json`
`hygiene`, run by specter's G1 ([REQ-V110-13], [REQ-V110-14]).

| Kind | Budget | Over budget at the audit (`7b6c341`); spec-kit.json holds the live pins |
|---|---|---|
| `orchestrator/*.py` | 400 lines | `task.py` 884 (300 after task 14), `board_view.py` 424, `specter_run.py` 420 (60 after task 11) |
| `kit/scripts/*.py`, docstring counted | 500 lines | `spec_lint.py` 899 (450 after task 17), `tiers.py` 793 (600 after task 18), `install.py` 645 |
| test section files, `*/tests/*.sh` and `tests/sections/*.sh` | 400 lines | the two monoliths until tasks 7 and 9 |
| other shell scripts | 150 lines | `tests/live/github/sandbox.sh` 179 |
| one Python function (`ast`, its own lines: a nested def counts once, in itself) | 80 lines | none pinned: a named exception list of five, each carrying a `# shortcut:` comment. `tiers.evidence` (149) and `spec_lint.lint_all` (96) name task 19 (#191, deferred); `install.install` (137), `ready.check_review` (87) and `ready.main` (114), over at `7b6c341` but missed by the audit, name #203. The list empties when those land |
| one line | 160 characters | a ratchet on the count per file |

The `VAR=x func` lint collects the names a shell file defines as `name() {` and flags `NAME=value… name` at the start
of a command. Inside `$( )` or `( )` it is advisory, since the subshell contains the leak. The per-file subshells of
task 7 contain any leak to one file.

G1 lists its files with `find . \( -name .git -o -name target -o -name node_modules \) -prune -o -type f \( -name '*.sh'
-o -path './.githooks/*' -o -path './kit/hooks/*' \) -exec sh -c '<loop>' sh {} +`, never `git ls-files`:
`gates.sh --docker` copies the tree without `.git`, where `git ls-files` prints a fatal error and an `xargs` pipeline
still exits 0. Names reach the loop as arguments, never through `$(find …)`, so a name with a space survives. The loop
(`for f do sh -n "$f" || exit 1; …; done`) runs `sh -n` on each file (`sh -n a b` checks only `a`, and one loop per
batch keeps the process count down on hosts with scanners) and prints its batch's count; `find` exits non-zero when a
batch fails, and G1 sums the counts and exits 1 with `G1: no shell files found` when the sum is 0. The selftest runs G1
on a copy of the tree without `.git`, the shape the Docker run sees. Then `hygiene.py`, which walks
the tree the same way. In task 20 the host side of `gates.sh --docker` starts a second container, `python:3.8-slim`,
for the `py_compile` of `kit/scripts/*.py` ([REQ-V110-15]). AGENTS.md's G1 to G4 and G6 rows become
`sh tests/gates.sh --only Gn`, and a G4 check fails on any other command in those rows. G5 keeps
`sh tests/acme-build.sh --docker`, stated in the row as the exception, and the check skips the G5 row and its note
([REQ-V110-16]). Editing AGENTS.md goes through the maintainer's `/writing-for-agents`, which the maintainer runs.

## Property tests

`tests/prop.py`, about 40 lines, stdlib ([REQ-V110-17]). `check(name, gen, prop, n=300)` draws from
`random.Random(seed)`; the seed is `PROP_SEED` or `random.randrange(2**32)`; a failure prints `PROP_SEED=<seed>`, the
case number and `repr(case)`. Generators draw from a small alphabet that leans toward the tokens each parser cares
about: `|`, backticks, `\r`, `\n`, U+202E, U+200B, NFKC fullwidth forms, huge ints, `NaN`, nested lists.

| # | Property | Target | Task |
|---|---|---|---|
| 1 | `read_stdout` never raises and returns its schema for any list of JSON lines | `read_stdout` | 6 |
| 2 | `drop_block(put_block(x)) == x` and `drop_line(ensure_line(x)) == x`, byte for byte (CRLF, no final newline, empty, markers in text) | `install.py` | 6 |
| 3 | `gatebox.rows(t)` equals the commands of `gates.gate_rows(t)` for every `t` that `gate_rows` accepts | gatebox, gates ([REQ-V110-18]) | 6 |
| 4 | `specter_run.task_items` and `spec_lint.task_blocks` give the same tasks; the two `STATUS` regexes agree | specs, spec_lint ([REQ-V110-18]) | 6 |
| 5 | after `TaskRun.screened` (called on a stub run that holds the report and an allow-list), `scan(out, [])` finds nothing; `redact` is idempotent; NFKC-equal inputs get equal verdicts; `PHRASE` and the shell `PATTERNS` flag the same phrases | `review.py` (task 12); scan_text, `scan-agent-text.sh` ([REQ-V110-18]) | 6 |
| 6 | `parse_review` raises only `Halt` and never loses a verdict row | `review.py` (task 12) | 6 |
| 7 | `escalation.clean(x, cap)` holds no unsafe character, is idempotent and is at most `cap` long; `Halt.reason` likewise | escalation | 6 |
| 8 | `report_table` never crashes on random journal lines, and its exact total equals `math.fsum` of the rows; its `num`/`ts` copy agrees with `stream`'s | `report_table.py` ([REQ-V110-18]) | 16 |
| 9 | for generated `` `p:a-b,c` `` and `` `p#sym` `` citations every range comes back, and a never-matching shape stays unmatched | `spec_lint.CITE` and `parse_ranges` today, `cites.py` after task 17 | 6 |
| 10 | SHA fields: random hex and junk never crash, and only 7 to 40 hex digits are accepted | `ready.check_gates`, `check_review`, provenance | 16 |

Properties 5, 6 and 9 are written against today's functions by their current names, so they are green on the unmoved
code and follow the functions through tasks 12 and 17. A property that is red on today's code is a bug: it is
reported and fixed in a behaviour task, never quietly inside a move PR. G3 and G6 run every property with a random
seed and print the seed on every run, so a red run can be replayed.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Characterisation tests land green on the unchanged code
first (red first for a fix).

### Task 1: symbol citations (#159)

- **Touches:** `kit/scripts/spec_lint.py` (`CITE`, `cites`), `tests/selftest.sh` (a new section), `docs/reference.md`,
  `kit/playbooks/new-feature.md` (the forms), `CHANGELOG.md`, and every `.specs/**/*.md` with a `path:line` into a
  file in a later task's Touches.

### Task 2: usage guard, bounded prompts, board slice and render

- **Touches:** new `orchestrator/stream.py` (`num`), `orchestrator/task.py` (`read_stdout`, `tail_text`, `to_green`),
  `orchestrator/board_model.py` (`num`, `MAX_RUNS`, `collect`), `orchestrator/board_view.py` (`MAX_RUNS` import),
  `orchestrator/specter_run.py` (`Journal.write`, `RENDER_ON`, `_git`, `SAFE`), `orchestrator/prompts/planner-fix.md`,
  `orchestrator/selftest.sh` (o4, o8, o10).
- Amended in its PR: the orchestrator's own git calls set `maintenance.auto=false` and `gc.auto=0` in `SAFE`, because a commit's
  background maintenance repack wrote `info/refs` and tripped the gitdir check (o4d's gc case is red without them).

### Task 3: the orchestrator's screen fails closed; one unsafe-character class

- **Touches:** new `orchestrator/scan.py`, `orchestrator/task.py` (`screened`, `gates_text`),
  `orchestrator/escalation.py` (`proposal`, the `UNSAFE` equality check), `orchestrator/board_queue.py` (`scanner`),
  `kit/scripts/scan_text.py`, `kit/scripts/sort_diff.py` (`q`), `kit/scripts/tiers.py` (`label`),
  `kit/scripts/ready.py`, `tests/selftest.sh` (section 28), `orchestrator/selftest.sh` (o11).

### Task 4: uninstall keeps edited files

- **Touches:** `kit/scripts/install.py` (`install_hook`, `uninstall`, `ours`, the module globals), `tests/selftest.sh`
  (section 6), `kit/docs/upgrading.md`.

### Task 5: G1 over every shell file, AGENTS.md rows, hygiene.py

- **Touches:** new `kit/scripts/hygiene.py`, `tests/gates.sh` (G1, G4), `AGENTS.md` (Gates table),
  `.specs/steering/spec-rules.md` (Definition of Done table), `.specs/spec-kit.json` (`hygiene`),
  `kit/scripts/tiers.py` and `kit/scripts/spec_lint.py` (the two `shortcut:` comments), `tests/selftest.sh` (a new
  section), `docs/reference.md`.

### Task 6: property tests

- **Touches:** new `tests/prop.py`, `tests/selftest.sh` (a new section), `orchestrator/selftest.sh` (a new section).

### Task 7: tests/selftest.sh into lib and section files

- **Touches:** `tests/selftest.sh`, new `tests/lib.sh`, new `tests/sections/*.sh`.

### Task 8: fixture builders

- **Touches:** `tests/lib.sh` (`pr_text`, `profile`), `tests/sections/*.sh`.

### Task 9: orchestrator selftest into section files

- **Touches:** `orchestrator/selftest.sh`, new `orchestrator/tests/lib.sh`, new `orchestrator/tests/sections/*.sh`,
  new `orchestrator/tests/sections.order`, `.specs/spec-kit.json` (its pins).

### Task 10: one runner that reports every failure

- **Touches:** new `tests/run.sh`, `tests/selftest.sh`, `orchestrator/selftest.sh`, `tests/lib.sh` (`fail`, `check`,
  `skip`), `orchestrator/tests/lib.sh` (the section bodies do not change; `DEPS` moves into the runner),
  `tests/gates.sh` (`SELFTEST_ONLY`, `ORCH_SELFTEST_ONLY`), `.githooks/pre-push`, `AGENTS.md` map rows (through
  `/writing-for-agents`).

### Task 11: specter_run.py split

- **Touches:** `orchestrator/specter_run.py`, new `orchestrator/procs.py`, `orchestrator/config.py`,
  `orchestrator/journal.py`, `orchestrator/runner.py`, `orchestrator/specs.py`; the imports in `orchestrator/task.py`,
  `orchestrator/gatebox.py`, `orchestrator/board.py`; `orchestrator/board_queue.py` (`OWNER` check);
  `orchestrator/tests/o9.sh` (its file list).

### Tasks 12 to 14: task.py into stations on a line (one PR, #259 step 1)

- **Touches:** `orchestrator/task.py`, `orchestrator/stream.py`, `orchestrator/resume.py`, new `orchestrator/halt.py`,
  `workspace.py`, `record.py`, `dispatch.py`, `prepare.py`, `passlist.py`, `build.py`, `gaterun.py`, `review.py`,
  `assemble.py`, `publish.py`, `escalate.py`; `tests/prop.py` (property 5 patches `review._git`); the o9 section (every
  module's `Halt(1)`); `orchestrator/README.md`; `.specs/spec-kit.json` (`task.py` pin).

### Task 15: the Workspace object and typed handoffs (#259 step 2)

- **Touches:** `orchestrator/workspace.py`, every station module, `orchestrator/task.py` (the line passes handoffs).

### Task 16: one parser per format

- **Touches:** `kit/scripts/gates.py` (`parse_block`), `kit/scripts/ready.py`, `kit/scripts/spec_lint.py`
  (`registry`, `decision_rows`, `drift_rows`), `orchestrator/board_model.py`, `orchestrator/review.py`,
  `orchestrator/gatebox.py`, `orchestrator/publish.py`, `orchestrator/escalation.py`, `orchestrator/stream.py`
  (the capped read, `ts`), `examples/acme-shop/eval/report_table.py` (`CTRL` and its differential test),
  `tests/prop.py`.

### Task 17: spec_lint.py split

- **Touches:** `kit/scripts/spec_lint.py`, new `kit/scripts/gitrefs.py`, `kit/scripts/cites.py`,
  `kit/scripts/members.py`; the imports in `kit/scripts/ready.py`, `kit/scripts/sort_diff.py`,
  `kit/scripts/provenance.py` (and its `REPO`), `kit/scripts/tiers.py`; `tests/prop.py`; `.specs/spec-kit.json` (pin).

### Task 18: evidence.py out of tiers.py

- **Touches:** `kit/scripts/tiers.py`, new `kit/scripts/evidence.py`, `.specs/spec-kit.json` (pin).

### Task 19: the two long functions

- **Touches:** `kit/scripts/evidence.py` (`evidence`), `kit/scripts/spec_lint.py` (`lint_all`),
  `.specs/spec-kit.json` (the function exception list), `tests/selftest.sh` or `tests/sections/*.sh` (the differential
  test).
- **Why the controller merges:** both are decision-script code, so the split counts as a move only on a seeded
  differential test: it loads the old function from the base commit (`git show <base>:<path>` into a temp module) and
  compares its output with the new one's on generated fixtures (the `tiers` evidence windows, `lint_all` over the
  example and planted specs). Without that test the task is a behaviour change and goes to the maintainer.

### Task 20: kit hardening

- **Touches:** `kit/scripts/gitrefs.py` (timeout), the git calls in `kit/scripts/tiers.py`, `gates.py`, `ready.py`,
  `spec_lint.py`, `sort_diff.py`, `spec_sync_check.py`, `install.py`, `provenance.py` (`git`) and `spec_report.py`
  (which keeps its 30 s by passing `timeout=30`); `tests/readme_check.py`, `tests/gates.sh` (the 3.8
  compile), `tests/sections/*.sh`.

### Task 21: orchestrator processes

- **Touches:** `orchestrator/procs.py` (`run_group`, `child_env`, the worktree-add helper), `orchestrator/runner.py`,
  `orchestrator/gatebox.py`, `orchestrator/specs.py` (`_lint`), `orchestrator/config.py` (`report`),
  `orchestrator/config.example.json`, `orchestrator/task.py` (`run_task`, `setup`, `review`), `orchestrator/tests/*.sh`.
- **Deltas:** the worktree-add copies differ today: `task.setup` checks the new worktree's HEAD, `task.review` checks
  only the admin dir, `_lint` checks only the rc; after, all three run `setup`'s checks. The PR lists the exact before
  and after.

### Task 22: one gh wrapper

- **Touches:** `kit/scripts/track.py` (`gh`), `kit/scripts/provenance.py` (`run`), `orchestrator/board_queue.py`
  (`refresh`, a `track` loader), `tests/sections/gh_tools.sh`, `orchestrator/tests/*.sh`.
- **Where it lives:** `track.gh`, which gains a `timeout` argument (default 120). `provenance` already imports `track`
  for `REPO` (task 17), so `provenance.run` becomes a call to `track.gh`. `board_queue` loads `kit/scripts/track.py`
  the same way `scanner` loads `scan_text.py`: if the load fails, `refresh` says so once and returns 1, so it fails soft as
  today. It catches `track.Fail` the same way. `refresh` also fails soft today on a `RecursionError` from a deeply
  nested reply, so `track.gh` catches `(ValueError, RecursionError)` from `json.loads` and raises `Fail`, which hardens
  `provenance` too; the board's refresh check gains a deeply nested reply. `board_queue.OWNER` stays a copy under its equality check.
- **Deltas:** timeouts stay per caller (60 s for the board, 120 s for the kit), passed as the argument. The error line
  becomes `track.gh`'s for all three: today `provenance.run` prints `gh exited N` with the first three words of the
  command and `board_queue` prints `queue: gh exited N`. The PR lists the exact before and after.

### Task 23: fresh audit and lowered budgets

- **Touches:** new `docs/reviews/<date>-whole-repo-re-audit.md`, `.specs/spec-kit.json` (`hygiene` pins).

## Tests

- Fixes are red first on the unchanged code ([REQ-V110-01] to [REQ-V110-09]).
- Moves pass the characterisation tests and properties their task lists, unchanged, and the sorted section-id list
  each selftest echoes is the same before and after ([REQ-V110-11]).
- Properties run with a random seed in every gate run and replay with `PROP_SEED` ([REQ-V110-17]).
- Checks that cannot run in the Docker gate (case folding, the empty mount, the unreadable-directory halt as root)
  print `SKIP <id>: <why>`, and the task 10 runner counts the skips, so a skip never reads as a pass ([REQ-V110-12]).

## Rollout / rollback

Each task is its own PR and reverts on its own. Moves revert cleanly in reverse order (15, 14, 13, 12; 19, 18, 17), of which 15, 19, 18 and 17 are deferred (D3).
An installed project sees three behaviour changes on upgrade in this pass, listed in tasks.md's deploy impact:
uninstall (task 4), citations (1) and cleaned file names (3). Only `hygiene.py` ships in this pass; `gitrefs.py`,
`cites.py`, `members.py` and `evidence.py` are deferred (D3). It ships inside `kit/scripts/`, so the installer needs no change. `hygiene.py` does nothing until a project
runs it.

## Spec and doc impact

- `docs/reference.md`: the citation forms, `hygiene.py`, the kit script list. `kit/docs/upgrading.md`: the three
  upgrade changes above. `CHANGELOG.md` per task.
- `AGENTS.md`: the Gates rows (task 5) and the map rows for `tests/sections/` and `orchestrator/tests/` (task 10),
  through `/writing-for-agents`.
- `.specs/steering/spec-rules.md` Definition of Done table already uses `sh tests/gates.sh --docker --only Gn`; task 5
  keeps it in line.
- `orchestrator/README.md`: the module list after tasks 11 to 15.
- External: none.

## Trade-offs

| # | Decision | Chosen | Alternatives |
|---|---|---|---|
| D1 | Merge split (the maintainer, 2026-11-30, #110) | "Mechanical moves: me; fixes: you" picked the controller's option, quoted whole because the short form is ambiguous alone: "I merge pure moves and splits (no behaviour change) after green gates, clean Opus review at the head, provenance.py PASS and the property tests green. The bug fixes that change trust-layer behaviour still come to you". Result: the maintainer merges 11 tasks (1, 2, 3, 4, 5, 10, 15, 16, 20, 21, 22, with task 4 the maintainer's by D2), the controller 12 (widened by D4; cut by D3). #110 expected about 4 for the maintainer; the count is higher because the move PRs were kept pure, and each behaviour piece that sat inside a move (the runner, the `Workspace` class, the parser merge, the timed git, the spawn convergence and the gh-wrapper merge) became its own maintainer task (widened by D4; cut by D3) | not recorded in this file |
| D2 | Who merges task 4, the uninstall fix (the maintainer, 2026-11-30, #169; was O1) | "O1 (a) I merge task 4": the maintainer. A wrong compare there loses user data. | not recorded in this file |
| D3 | Scope cut (the maintainer, 2026-11-30, evening) | "Cut at 14": tasks 1 to 14 finish this pass, 15 to 23 go to the backlog (issues stay open). requirements.md D3 | not recorded in this file |
| D4 | Merge authority widened (the maintainer, 2026-11-30, evening) | "start merging my man": the controller merges the maintainer's tasks too, at D1's bar, for the rest of this pass. requirements.md D4 | not recorded in this file |

## Decisions

| # | Decision | Answer |
|---|---|---|
| D1 | Merge split (the maintainer, 2026-11-30, #110) | "Mechanical moves: me; fixes: you" picked the controller's option, quoted whole because the short form is ambiguous alone: "I merge pure moves and splits (no behaviour change) after green gates, clean Opus review at the head, provenance.py PASS and the property tests green. The bug fixes that change trust-layer behaviour still come to you". Result: the maintainer merges 11 tasks (1, 2, 3, 4, 5, 10, 15, 16, 20, 21, 22, with task 4 the maintainer's by D2), the controller 12 (widened by D4; cut by D3). #110 expected about 4 for the maintainer; the count is higher because the move PRs were kept pure, and each behaviour piece that sat inside a move (the runner, the `Workspace` class, the parser merge, the timed git, the spawn convergence and the gh-wrapper merge) became its own maintainer task (widened by D4; cut by D3) |
| D2 | Who merges task 4, the uninstall fix (the maintainer, 2026-11-30, #169; was O1) | "O1 (a) I merge task 4": the maintainer. A wrong compare there loses user data. |
| D3 | Scope cut (the maintainer, 2026-11-30, evening) | "Cut at 14": tasks 1 to 14 finish this pass, 15 to 23 go to the backlog (issues stay open). requirements.md D3 |
| D4 | Merge authority widened (the maintainer, 2026-11-30, evening) | "start merging my man": the controller merges the maintainer's tasks too, at D1's bar, for the rest of this pass. requirements.md D4 |

## Open decisions

None. O1 was answered as D2 (see Decisions).

## Traceability

| Requirement | Section | Task |
|---|---|---|
| [REQ-V110-01] | The fixes | 2 |
| [REQ-V110-02] | The fixes | 4 |
| [REQ-V110-03] | The fixes | 1 |
| [REQ-V110-04] | The fixes | 3 |
| [REQ-V110-05] | The fixes | 3 |
| [REQ-V110-06] | The fixes | 2 |
| [REQ-V110-07] | The fixes | 2 |
| [REQ-V110-08] | The fixes | 20, 21, 22 |
| [REQ-V110-09] | The fixes | 20 (deferred, D3) |
| [REQ-V110-10] | The fixes | 20, 21 |
| [REQ-V110-11] | Kinds of PR, Module map | 7 to 9, 11 to 19 |
| [REQ-V110-12] | Selftests, Tests | 10 |
| [REQ-V110-13] | The new checks | 5, 14, 17, 18, 19, 23 |
| [REQ-V110-14] | The new checks | 5 |
| [REQ-V110-15] | The new checks | 5, 20 |
| [REQ-V110-16] | The new checks | 5 |
| [REQ-V110-17] | Property tests | 6, 12, 16, 17 |
| [REQ-V110-18] | Property tests | 6, 11, 16 |
| [REQ-V110-19] | Kinds of PR | 23 (deferred, D3) |
| [REQ-V110-20] | Module map, Property tests, Task 16 | 16 (deferred, D3) |
