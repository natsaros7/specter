# v110 Whole-repo quality pass — Design

Eighteen PRs from the phase A audit ([report](../../../docs/reviews/2026-11-30-whole-repo-audit.md)). Six fix
behaviour, one adds tests only, nine move code, one consolidates parsers that differ, and the last re-audits. The
audit's sequence is kept; two behaviour pieces it had placed inside move PRs (the timed git of finding 13 and the
`run_group`/`child_env` convergence) move to task 17, so every move PR is a pure move.

## Kinds of PR and who merges them

| Kind | Rule | Merged by |
|---|---|---|
| **Move** | Code moves verbatim, names may go public, imports change. No observable behaviour changes ([REQ-V110-11]). A consolidation is a move only when a differential test shows the copies agree on every input the old callers accepted. | The controller, at the bar in #110: green gates at the head, a clean Opus review at the head, `provenance.py` PASS, property tests green ([REQ-V110-17]). Trust layer included. |
| **Tests** | Adds or reorganises tests; product code unchanged. | The controller, at the same bar. |
| **Behaviour (trust layer)** | Changes what the trust layer does: the Foreman's containment, gate running, review parsing, screening, push (`task.py`, `gatebox.py`, `specter_run.py`'s runner and git), the kit's decision scripts (`gates`, `tiers`, `ready`, `sort_diff`, `scan_text`, `spec_lint`, `provenance`), gate definitions and `AGENTS.md`. | The maintainer (D1). |
| **Behaviour (other)** | Changes behaviour outside the trust layer. | Open: O1. |

The audit marks its PR 1 "trust: no", but every change in it lands in `orchestrator/task.py` or the journal, and
`task.py` is on its own trust-layer list. This design follows the list: task 2 goes to the maintainer.

| Task | Audit PR | What | Kind | Merged by |
|---|---|---|---|---|
| 1 | 0 | #159 symbol citations; convert citations into files this feature edits | Behaviour (trust) | maintainer |
| 2 | 1 | Findings 1, 6, 7: `num` guard, bounded prompts, board slice and throttle | Behaviour (trust) | maintainer |
| 3 | 2 | Findings 4, 5: `orchestrator/scan.py`, Foreman fails closed; one unsafe-character class | Behaviour (trust) | maintainer |
| 4 | 3 | Finding 2: uninstall keeps edited files; install globals into a context (19) | Behaviour (other) | O1 |
| 5 | 4 | Finding 11, checks 1, 2, 4: G1 over every shell file, AGENTS.md rows, `hygiene.py` | Behaviour (trust), Human-required for AGENTS.md | maintainer |
| 6 | 5 | `tests/prop.py`, properties 1-4 and 7 | Tests | controller |
| 7 | 6a | `tests/lib.sh`, runner, `tests/sections/*.sh`, report every failure | Move (tests) | controller |
| 8 | 6b | Fixture builders `pr_text`, `profile`; renamed one-letter helpers | Move (tests) | controller |
| 9 | 7 | `orchestrator/selftest.sh` into `orchestrator/tests/`, shared lib and fake gh | Move (tests) | controller |
| 10 | 8 | `specter_run.py` into procs, config, journal, runner, specs, thin CLI | Move | controller |
| 11 | 9a | `task.py` into `stream.py`, `review.py`; properties 5, 6 | Move | controller |
| 12 | 9b | Gate running into `gatebox.py` | Move | controller |
| 13 | 9c | `verify.py` Workspace, `publish.py`; `task.py` is the loop | Move | controller |
| 14 | 10 | One `### Gates` block parser, one table-row reader, one capped read; properties 8, 10 | Behaviour (trust): the copies differ today | maintainer |
| 15 | 11 | `spec_lint.py` into `gitrefs.py`, `cites.py`, `platform.py`; property 9 | Move | controller |
| 16 | 12 | `tiers.py` into `evidence.py` | Move | controller |
| 17 | 13 | Finding 13 timed git, the spawn and env convergence, dead code (17), findings 18 and 20 | Behaviour (trust) | maintainer |
| 18 | 14 | Fresh audit, lower every pinned budget | Tests and config (budgets only tighten) | controller |

## Order constraints

- Task 1 (#159) goes first. Every later task edits a file that specs cite by line: `task.py`, `spec_lint.py`,
  `gates.py`, `install.py` and `tests/selftest.sh` all hold `path:line` citations today. An edit before the conversion
  turns G4 red or leaves a citation silently wrong.
- Task 6 (properties) goes before the moves of tasks 10 to 14, so its properties pin the code they move.
- Tasks 7 to 9 (the selftest splits) come after the fix tasks 2 to 6, which all add red-first cases to the two
  selftests. A verbatim move of a file that four open PRs are adding to only buys conflicts.
- Tasks 11, 12 and 13 run in order: each moves code out of `task.py`.
- Task 14 needs `review.py` (11) and the gate running in `gatebox.py` (12). Task 15 needs task 14, which moves
  `spec_lint`'s table readers onto `gates.split_row` before `spec_lint` is split. Task 16 needs `gitrefs.py` (15).
- Task 17 needs `procs.py` (10) and `gitrefs.py` (15).
- Task 4 touches only `install.py` and selftest section 6, so it runs beside tasks 2 and 3 (`after: 1`). Every other
  task waits for the open tasks numbered below it (`next-task.md`'s rule).

```mermaid
flowchart LR
  T1[1 cites] --> T2[2 usage, prompts, board] --> T3[3 screen, chars] --> T5[5 G1, hygiene]
  T1 --> T4[4 uninstall] --> T5
  T5 --> T6[6 properties] --> T7[7 tests split] --> T8[8 fixtures] --> T9[9 orch tests split]
  T9 --> T10[10 specter_run split] --> T11[11 stream, review] --> T12[12 gatebox] --> T13[13 verify, publish]
  T13 --> T14[14 one parser] --> T15[15 spec_lint split] --> T16[16 evidence] --> T17[17 hardening, dead code] --> T18[18 re-audit]
```

## Module map

### `orchestrator/task.py` (884 lines at `7b6c341`, target about 300)

| New module | Moves there | Why this seam |
|---|---|---|
| `stream.py` (pure, ~170) | `_open_regular`, `read_report`, `_stream`, `_text`, `read_stdout`, `piped`, `_clip`, the `*_MAX` caps, `USAGE`, plus `num` and `ts` from `board_model` | Hostile-input parsers with no state: unit and property tests reach them directly |
| `review.py` (pure, ~120) | `parse_review`, `HEADER`, `gates_text`, the masking body of `screened` as `screen(report, allowed, scan)`, `MASK*`, `KNOWN` | Verdict and PR-text parsing; the Foreman keeps only the journal writes |
| `verify.py` (~200) | a `Workspace` (sandbox, base_wt, task_wt, adm, work, inv) with `_manifest`, `gitstate`, `snapshot`, `taskgit`, `verify`, `nested_repos`, `changed`, `guarded`, `trust_check`, `TIERS_CHILD`, `GUARD_EXTRA` | The containment contract in one place: what may not change under a worker |
| `gatebox.py` (+~110) | `gates`, `gate_container`, `gates_host`, `env_fault`, `ENV_FAULTS`, `preflight`, `gates_env`, `check_gates` | gatebox is already gate policy and the gate container; host runs belong beside it |
| `publish.py` (~110) | `pr`, `check_remote`, `push`, `REMOTE_MARK`, `IDENT`, `run_setup` | What leaves the run: PR text and the one pushed ref |
| `task.py` (~300) | `Halt`, `TaskRun` (setup, dispatch, box, usage, keep, commit, review orchestration, `to_green`), `run_task`, `_cleanup`, `_keep` | The loop only |

### `orchestrator/specter_run.py` (420 lines, target about 60)

| New module | Moves there | Why |
|---|---|---|
| `procs.py` | `SAFE`, `NOCONF`, `ENV_ALLOW`, `GATES_ENV_EXTRA`, `_git` as `git`, `_show` as `show`, `_killpg`; task 17 adds `run_group` and `child_env` | One audited copy of the process and git rules |
| `config.py` | `die`, `warn_unknown`, `_runner`, `load_config`, `MODEL`, `ENV_NAME`, `BOX_ONLY`, `BOX_TOKEN` | Pure validation, its own tests (o1, o6) |
| `journal.py` | `STATE`, `Journal` (with task 2's throttle), `stop_requested`, `_prune_state` | The record the board and escalations read |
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
| `kit/scripts/platform.py` (~200) | `spec_lint` | `registry`, `members`, `platform_tasks`, `lint_members` |
| `kit/scripts/evidence.py` (~200) | `tiers` | `evidence`, `earned`, `findings` |

`spec_lint.py` drops to about 450 lines and `tiers.py` to about 600. `ready`, `sort_diff` and `provenance` import
`gitrefs` instead of both whole modules. The installer copies `kit/scripts/` whole, so new files ship with no
installer change, and `tiers.GUARDED` already covers `.specs/kit/*`.

### Selftests

- `tests/lib.sh`: `gitq`, `sect`, `fail` (ends the section), `check` (records and goes on), `pr_text`, `profile`, the
  fake gh.
- `tests/sections/`: `install.sh` (sections 2-9, 15, 15b, 15c), `lint.sh` (1, 1b, 4, 5e-5l, 10-13a, 26, 28b),
  `platform.sh` (27-27d), `tiers.sh` (13b-13e, 13c3, 14, 14b), `ready.sh` (11b-11e), `sort_diff.sh` (28),
  `scan_text.sh` (29), `eval.sh` (30, 31), `gh_tools.sh` (32, 33). No `DEPS` chain crosses a file, so `DEPS` goes.
- `tests/selftest.sh` (~80 lines): runs each file as `( . tests/lib.sh; . <file> )`, so environment, `PATH` and
  helpers cannot leak between files. It prints every failing file and check, the skips, `N failed of M`, and exits 1
  when any check failed ([REQ-V110-12]).
- The same for `orchestrator/selftest.sh`: `orchestrator/tests/o1.sh` to `o11.sh`, with `repo`, `cfg4`, `cfg6`, the
  fake docker and `fx` in `orchestrator/tests/lib.sh`. The fake gh is the one in `tests/lib.sh`.
- The runner's own meta-check runs it over two planted failing files in a temp dir: both failures print, the summary
  says 2, rc 1. A runner that swallows failures would make every gate green, so this check stays in the suite for good.

## The fixes

| REQ | Change |
|---|---|
| [REQ-V110-01] | `num` moves from `board_model` into a new `orchestrator/stream.py`; `read_stdout` and `board_model` import it. |
| [REQ-V110-02] | `uninstall` compares each file with its MANIFEST blob (`recorded` reads it) and removes only unedited files; edited ones are listed under `Kept (edited)`. A missing MANIFEST keeps today's marker rule. `ROOT`, `UP`, `OWNED`, `ARGS` become one context object passed down (finding 19). |
| [REQ-V110-03] | `CITE` gains a `#symbol` tail. A symbol resolves to a definition line: Python `def`/`class`, a shell `name()` head, or a `class`/`interface`/`record`/`enum`/`function` declaration. None is "symbol not found", more than one is "ambiguous". The WARN covers `path:line` into a non-`.md` file and into `.specs/features/<other>/`. `#L12` stays a line citation. The conversion rewrites every `path:line` into a file in any task's Touches below, history features included, because citations FAIL in every feature. |
| [REQ-V110-04] | A 20-line `orchestrator/scan.py` holds the loader. `screened` raises `Halt(1, kind="decision")` when the scanner does not load; `gates_text` and `proposal` withhold their text. `board_queue` keeps its own fail-open call. |
| [REQ-V110-05] | `scan_text.UNSAFE`, one character class (C0, C1, bidi, zero-width, tags); `sort_diff.q`, `tiers.label` and `ready` use it, and `escalation.clean` loads it. |
| [REQ-V110-06] | `to_green` sends the last gate output only, through `escalation.evidence`, capped, read with `errors="replace"`; the planner's diff gets a byte cap. |
| [REQ-V110-07] | `collect` slices the reverse-sorted journal list to `MAX_RUNS` before `build_run`. `Journal.write` renders on step-closing events, or when `board.html` is older than 2 s. |
| [REQ-V110-08] | `gitrefs.git(root, *args, binary=False)` with `timeout=600`, used by every kit git call; a timeout exits 2 naming the command. `procs.run_group(cmd, timeout, **popen)` replaces the four signal-safe spawns, `procs.child_env(*extra)` the six env dicts. Deltas: `preflight` no longer kills the group after a clean exit, its rc is always an int, `_lint` gets the scrubbed env and a timeout. |
| [REQ-V110-09] | `spec_sync_check` exits 1 on an unreadable config in block mode and 2 on a bare `--range`. |
| [REQ-V110-10] | The dead code the audit lists goes; `_runner` ignores `report`. |

## The new checks

`kit/scripts/hygiene.py` is a kit tool, so the lesson ships to any repo. Stdlib, configured by `spec-kit.json`
`hygiene`, run by specter's G1 ([REQ-V110-13], [REQ-V110-14]).

| Kind | Budget | Pinned at task 5, then lowered by the splits |
|---|---|---|
| `orchestrator/*.py` | 400 lines | `task.py` 884 (300 after task 13), `board_view.py` 424, `specter_run.py` 420 (60 after task 10) |
| `kit/scripts/*.py`, docstring counted | 500 lines | `spec_lint.py` 899 (450 after task 15), `tiers.py` 793 (600 after task 16), `install.py` 645 |
| test section files, `*/tests/*.sh` and `tests/sections/*.sh` | 400 lines | the two monoliths until tasks 7 and 9 |
| other shell scripts | 150 lines | none over today |
| one Python function (`ast`) | 80 lines | `tiers.evidence` 155, `lint_all` 95 |
| one line | 160 characters | a ratchet on the count per file |

The `VAR=x func` lint collects the names a shell file defines as `name() {` and flags `NAME=value… name` at the start
of a command. Inside `$( )` or `( )` it is advisory, since the subshell contains the leak. The per-file subshells of
task 7 contain any leak to one file.

G1 becomes `git ls-files -z '*.sh' .githooks kit/hooks | xargs -0 -n1 sh -n` plus `hygiene.py`; the Docker run adds a
`python:3.8-slim` `py_compile` of `kit/scripts/*.py` in task 17 ([REQ-V110-15]). AGENTS.md's rows become
`sh tests/gates.sh --only Gn`, and a G4 check fails on any other command ([REQ-V110-16]). Editing AGENTS.md goes
through the maintainer's `/writing-for-agents`, which the maintainer runs.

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
| 5 | after `screen`, `scan(out, [])` finds nothing; `redact` is idempotent; NFKC-equal inputs get equal verdicts; `PHRASE` and the shell `PATTERNS` flag the same phrases | scan_text, review, `scan-agent-text.sh` ([REQ-V110-18]) | 11 |
| 6 | `parse_review` raises only `Halt` and never loses a verdict row | review | 11 |
| 7 | `escalation.clean(x, cap)` holds no unsafe character, is idempotent and is at most `cap` long; `Halt.reason` likewise | escalation | 6 |
| 8 | `report_table` never crashes on random journal lines, and its exact total equals `math.fsum` of the rows; its `num`/`ts` copy agrees with `stream`'s | `report_table.py` ([REQ-V110-18]) | 14 |
| 9 | for generated `` `p:a-b,c` `` and `` `p#sym` `` citations every range comes back, and a never-matching shape stays unmatched | cites | 15 |
| 10 | SHA fields: random hex and junk never crash, and only 7 to 40 hex digits are accepted | `ready.check_gates`, `check_review`, provenance | 14 |

G3 and G6 run them with a random seed and print it, so a red run can be replayed.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Characterisation tests land green on the unchanged code
first (red first for a fix).

### Task 1: symbol citations (#159)

- **Touches:** `kit/scripts/spec_lint.py` (`CITE`, `cites`), `tests/selftest.sh` (a new section), `docs/reference.md`,
  `CHANGELOG.md`, and every `.specs/**/*.md` with a `path:line` into a file in a later task's Touches.

### Task 2: usage guard, bounded prompts, board slice and throttle

- **Touches:** new `orchestrator/stream.py` (`num`), `orchestrator/task.py` (`read_stdout`, `to_green`),
  `orchestrator/board_model.py` (`num`, `collect`), `orchestrator/specter_run.py` (`Journal.write`),
  `orchestrator/selftest.sh` (o4, o8, o10).

### Task 3: the Foreman's screen fails closed; one unsafe-character class

- **Touches:** new `orchestrator/scan.py`, `orchestrator/task.py` (`screened`, `gates_text`),
  `orchestrator/escalation.py` (`proposal`, `clean`), `orchestrator/board_queue.py` (`scanner`),
  `kit/scripts/scan_text.py`, `kit/scripts/sort_diff.py` (`q`), `kit/scripts/tiers.py` (`label`),
  `kit/scripts/ready.py`, `tests/selftest.sh` (section 28), `orchestrator/selftest.sh` (o11).

### Task 4: uninstall keeps edited files

- **Touches:** `kit/scripts/install.py` (`uninstall`, `ours`, the module globals), `tests/selftest.sh` (section 6).

### Task 5: G1 over every shell file, AGENTS.md rows, hygiene.py

- **Touches:** new `kit/scripts/hygiene.py`, `tests/gates.sh` (G1, G4), `AGENTS.md` (Gates table),
  `.specs/steering/spec-rules.md` (Definition of Done table), `.specs/spec-kit.json` (`hygiene`),
  `tests/selftest.sh` (a new section), `docs/reference.md`.

### Task 6: property tests

- **Touches:** new `tests/prop.py`, `tests/selftest.sh` (a new section), `orchestrator/selftest.sh` (a new section).

### Task 7: tests/selftest.sh into a runner, lib and section files

- **Touches:** `tests/selftest.sh`, new `tests/lib.sh`, new `tests/sections/*.sh`, `tests/gates.sh` (`SELFTEST_ONLY`),
  `.githooks/pre-push`, `AGENTS.md` map row (through `/writing-for-agents`).

### Task 8: fixture builders

- **Touches:** `tests/lib.sh` (`pr_text`, `profile`), `tests/sections/*.sh`.

### Task 9: orchestrator selftest into section files

- **Touches:** `orchestrator/selftest.sh`, new `orchestrator/tests/lib.sh`, new `orchestrator/tests/o*.sh`,
  `tests/lib.sh` (the shared fake gh), `orchestrator/README.md`.

### Task 10: specter_run.py split

- **Touches:** `orchestrator/specter_run.py`, new `orchestrator/procs.py`, `orchestrator/config.py`,
  `orchestrator/journal.py`, `orchestrator/runner.py`, `orchestrator/specs.py`; the imports in `orchestrator/task.py`,
  `orchestrator/gatebox.py`, `orchestrator/board.py`; `orchestrator/tests/o9.sh` (its file list).

### Task 11: stream.py and review.py out of task.py

- **Touches:** `orchestrator/task.py`, `orchestrator/stream.py`, new `orchestrator/review.py`, `tests/prop.py`,
  `orchestrator/tests/o10.sh`, `orchestrator/tests/o11.sh`.

### Task 12: gate running into gatebox.py

- **Touches:** `orchestrator/task.py`, `orchestrator/gatebox.py`.

### Task 13: verify.py and publish.py; task.py is the loop

- **Touches:** `orchestrator/task.py`, new `orchestrator/verify.py`, new `orchestrator/publish.py`,
  `.specs/spec-kit.json` (`task.py` pin).

### Task 14: one parser per format

- **Touches:** `kit/scripts/gates.py` (`parse_block`), `kit/scripts/ready.py`, `kit/scripts/spec_lint.py`
  (`registry`, `decision_rows`, `drift_rows`), `orchestrator/board_model.py`, `orchestrator/review.py`,
  `orchestrator/gatebox.py`, `orchestrator/publish.py`, `orchestrator/escalation.py`, `orchestrator/stream.py`
  (the capped read, `ts`), `examples/acme-shop/eval/report_table.py` (its differential test only), `tests/prop.py`.

### Task 15: spec_lint.py split

- **Touches:** `kit/scripts/spec_lint.py`, new `kit/scripts/gitrefs.py`, `kit/scripts/cites.py`,
  `kit/scripts/platform.py`; the imports in `kit/scripts/ready.py`, `kit/scripts/sort_diff.py`,
  `kit/scripts/provenance.py`, `kit/scripts/tiers.py`; `tests/prop.py`; `.specs/spec-kit.json` (pin).

### Task 16: evidence.py out of tiers.py

- **Touches:** `kit/scripts/tiers.py`, new `kit/scripts/evidence.py`, `.specs/spec-kit.json` (pin).

### Task 17: trust-layer hardening and dead code

- **Touches:** `kit/scripts/gitrefs.py` (timeout), the git calls in `kit/scripts/tiers.py`, `gates.py`, `ready.py`,
  `spec_lint.py`, `sort_diff.py`, `spec_sync_check.py`, `install.py`; `orchestrator/procs.py` (`run_group`,
  `child_env`), `orchestrator/runner.py`, `orchestrator/gatebox.py`, `orchestrator/specs.py` (`_lint`),
  `orchestrator/config.py` (`report`), `orchestrator/config.example.json`, `orchestrator/task.py` (`run_task`),
  `tests/readme_check.py`, `tests/gates.sh` (the 3.8 compile), `tests/sections/*.sh`, `orchestrator/tests/*.sh`.

### Task 18: fresh audit and lowered budgets

- **Touches:** new `docs/reviews/<date>-whole-repo-re-audit.md`, `.specs/spec-kit.json` (`hygiene` pins).

## Tests

- Fixes are red first on the unchanged code ([REQ-V110-01] to [REQ-V110-09]).
- Moves pass the characterisation tests and properties their task lists, unchanged, and the echoed section-id list
  before and after is identical ([REQ-V110-11]).
- Properties run with a random seed in every gate run and replay with `PROP_SEED` ([REQ-V110-17]).
- Checks that cannot run in the Docker gate (case folding, the empty mount, the unreadable-directory halt as root)
  print `SKIP <id>: <why>`, and the runner counts the skips, so a skip never reads as a pass ([REQ-V110-12]).

## Rollout / rollback

Each task is its own PR and reverts on its own. Moves revert cleanly in reverse order (13, 12, 11; 16, 15). An
installed project sees four changes on upgrade: uninstall keeps edited files, `spec_lint --cites` accepts
`path#symbol` and warns on `path:line` into code, the kit's git calls time out, and `spec_sync_check` block mode fails
on a broken config. The new kit files (`hygiene.py`, `gitrefs.py`, `cites.py`, `platform.py`, `evidence.py`) ship
inside `kit/scripts/`, so the installer needs no change. `hygiene.py` does nothing until a project runs it.

## Spec and doc impact

- `docs/reference.md`: the citation syntax, `hygiene.py`, the kit script list. `kit/docs/upgrading.md`: the four
  upgrade changes above. `CHANGELOG.md` per task.
- `AGENTS.md`: the Gates rows (task 5) and the map rows for `tests/sections/` and `orchestrator/tests/` (tasks 7 and 9),
  through `/writing-for-agents`.
- `.specs/steering/spec-rules.md` Definition of Done table already uses `sh tests/gates.sh --docker --only Gn`; task 5
  keeps it in line.
- `orchestrator/README.md`: the module list after tasks 10 to 13.
- External: none.

## Decisions

| # | Decision | Answer |
|---|---|---|
| D1 | Merge split (the maintainer, 2026-11-30, #110) | The controller merges moves and splits, trust layer included, at the bar; behaviour changes in the trust layer go to the maintainer |

## Open decisions

| # | Question | Options | Trade-offs | Recommended |
|---|---|---|---|---|
| O1 | Who merges task 4, the uninstall fix (behaviour outside the trust layer, not covered by D1) | (a) the maintainer; (b) the controller, at D1's bar | (a) one more PR for the maintainer, but the fix is about deleting user files, and a wrong compare loses data. (b) faster, and the red-first section 6 pins it | **(a)** |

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
| [REQ-V110-08] | The fixes | 17 |
| [REQ-V110-09] | The fixes | 17 |
| [REQ-V110-10] | The fixes | 17 |
| [REQ-V110-11] | Kinds of PR, Module map | 7 to 16 |
| [REQ-V110-12] | Selftests, Tests | 7, 9 |
| [REQ-V110-13] | The new checks | 5, 18 |
| [REQ-V110-14] | The new checks | 5 |
| [REQ-V110-15] | The new checks | 5, 17 |
| [REQ-V110-16] | The new checks | 5 |
| [REQ-V110-17] | Property tests | 6, 11, 14, 15 |
| [REQ-V110-18] | Property tests | 6, 11, 14 |
| [REQ-V110-19] | Kinds of PR | 18 |
