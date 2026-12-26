# v110 Whole-repo quality pass — Requirements

Status: In progress (approved by the maintainer 2026-11-30; O1 answered as D2)
Tracker: #110 (related: #159 symbol citations). Branch `spec/v110-quality`. Size L: 14 PRs in this pass, 9 deferred (D3), most of them mechanical.
Source: the phase A audit, [docs/reviews/2026-11-30-whole-repo-audit.md](../../../docs/reviews/2026-11-30-whole-repo-audit.md),
read at `7b6c341` with every gate green.

## Why

The maintainer, 2026-11-29: "i bet you will do this in the review phase of the code but i see task.py for example is
huge.same for selftest.sh and so on". On 2026-11-30: "i had told you to do a review of your own code. do you do that?",
and "if you need to add property based testing in your sets then do it. the more reliable a test is the better". The
pass had been deferred three times while the code grew. #110 makes it the next and only item, and slice 2 waits for it.
It is done when a fresh audit finds no Important issues.

Growth, measured with `wc -l` at `7b6c341` against the sizes #110's comments logged:

| File | Before | At `7b6c341` |
|---|---|---|
| `orchestrator/task.py` | 484 (start of the sprint, #110) | 884 |
| `orchestrator/selftest.sh` | 302 (at `575ca2d`, rechecked with `git show`) | 1230 |
| `tests/selftest.sh` | 1831 (at `502ba3e`, #110) | 2175 |
| `orchestrator/specter_run.py` | 346 (at `502ba3e`) | 420 |
| `kit/scripts/spec_lint.py` | 899 | 899 |
| `kit/scripts/tiers.py` | 793 | 793 |

Verified bugs. Code this feature moves is cited as plain text pinned to `7b6c341` (the new-feature playbook's rule), so
these lines stay true after the moves:

- **A huge cost number crashes the usage reader.** `read_stdout` in `orchestrator/task.py` (lines 151-154 at
  `7b6c341`, moved by this feature) calls `math.isfinite` on the `total_cost_usd` it reads from the agent CLI's last
  line. Its docstring says it never raises. Checked: `python3 -c "import math; math.isfinite(10**400)"` raises
  `OverflowError: int too large to convert to float`, and nothing on the path catches it, so the task escalates as an
  internal error. `num` in `orchestrator/board_model.py` (lines 33-38 at `7b6c341`) already catches it. Parked in #110
  since 2026-11-29.
- **Uninstall deletes files the user edited.** `uninstall` in `kit/scripts/install.py` removes what `ours` recognises,
  and `ours` (line 299 at `7b6c341`) looks only for a marker. The audit reproduced it: an installed
  `.claude/agents/reviewer.md` with one appended line is gone after uninstall. The upgrade path backs edited files up
  through `keep`; uninstall does not, and selftest section 6 checks only files that never held the marker.
- **Citations pass when they point at the wrong code.** `cites` in `kit/scripts/spec_lint.py` checks only that the
  file exists and the cited line is not blank. The audit counted 89 `path:line` citations in specter's `.specs/`, many
  into files this feature splits. After a move most still land on some non-blank line and pass while citing other
  code; the ones past the new end of file turn G4 red in the middle of a pure move (#159).
- **The orchestrator's injection screen fails open.** `screened` in `orchestrator/task.py` masks the lines `scan_text.py`
  flags before the reviewer reads a report. It gets the scanner from `scanner` in `orchestrator/board_queue.py`, a
  loader in the board's UI module that answers `None` when `kit/scripts/scan_text.py` fails to load. `screened` then
  hands the raw report over, and `flagged` swallows every exception and answers "clean". Read at `7b6c341`.
- **File names carry bidi and invisible characters into the PR text.** `q` in `kit/scripts/sort_diff.py` drops C0
  controls and surrogates only, so C1 controls, bidi overrides and zero-width characters reach the `### Where to look`
  block. The `- set by:` line in `tiers.py` and the verification lines in `ready.py` print names with no cleaning.
- **Every earlier gate output goes into the next prompt, whole**, up to 10 MB each in container mode and uncapped on
  the host, read with a strict decode (`to_green` in `orchestrator/task.py` at `7b6c341`).
- **The board is rebuilt from all history on every journal line** (`Journal.write` in `orchestrator/specter_run.py`
  and `collect` in `orchestrator/board_model.py` at `7b6c341`), so the task loop slows as history grows.
- **Kit scripts call git with no timeout.** Under CI or the pre-commit hook a FIFO planted as `.gitignore` or a held
  index lock hangs the job. `_lint` in `orchestrator/specter_run.py` runs spec_lint with the full environment and no
  timeout.
- **Both selftests stop at the first failure.** `fail()` is `exit 1` on line 12 of `tests/selftest.sh` and of
  `orchestrator/selftest.sh` (checked with `grep -n '^fail()'`). Three retro reports said a test was "not seen red"
  for that reason.
- **`spec_sync_check.py` in block mode lets a broken config through**: a corrupt `spec-kit.json` prints "check skipped"
  and exits 0, and a bare `--range` is an `IndexError` traceback.

What drifts. G1 is a hand-written list that misses `kit/hooks/pre-commit`, `examples/acme-shop/scripts/scan-agent-text.sh`
and the 37 `orchestrator/fakes/*.sh` (`ls | wc -l`). The Gates table in `AGENTS.md` differs from what `tests/gates.sh` runs (G1 adds
`merge-task.sh`, G2 fails on "0 citations", G4 adds the release check). Six helpers exist in two to six copies that
already differ (table rows, `### Gates` block readers, control-character stripping, capped reads, `num`/`ts`, the git
hardening env). The `VAR=x func` env leak bit twice on 2026-11-29 (#110). The audit lists each copy by name.

## User story

As the maintainer, I want the code agents copy from to be small, single-purpose and tested by properties, with the
real bugs fixed and checks that stop it growing back, so that slice 2 starts from code I would accept in review.

## Decisions that block implementation

| # | Decision | Answer |
|---|---|---|
| D1 | Who merges what (the maintainer, 2026-11-30, #110) | The maintainer's words, "Mechanical moves: me; fixes: you", picked this option, which the controller (the "I") wrote: "I merge pure moves and splits (no behaviour change) after green gates, clean Opus review at the head, provenance.py PASS and the property tests green. The bug fixes that change trust-layer behaviour still come to you". The maintainer merges 11 of the 23 tasks (task 4 included, by D2) and the controller the other 12 (widened by D4; cut by D3). That is more than #110's "about 4" because the move PRs were kept pure: every piece of behaviour that sat inside a move (the timed git, the spawn convergence, the gh-wrapper merge, the selftest runner, the `Workspace` class, the parser merge) became its own maintainer task. |
| D2 | Who merges task 4, the uninstall fix (the maintainer, 2026-11-30, #169) | "O1 (a) I merge task 4": the maintainer. |
| D3 | Scope cut (the maintainer, 2026-11-30, evening) | Asked how to finish at the measured pace (3 tasks a wave, about 6 more waves for all 23), the maintainer picked "Cut at 14": tasks 1 to 14 finish this pass, then slice 2. Tasks 15 to 23 go to the backlog with their issues open (#190, #184, #185, #186, #191, #187, #192, #193, #188), to run between factory runs. Requirements met only by those tasks stay open until they land. |
| D4 | Who merges, widened (the maintainer, 2026-11-30, evening) | "you have so many open PRs. start merging my man": for the rest of this pass the controller also merges the maintainer's tasks at D1's bar (gates at the head, a clean Opus review at the head, provenance PASS). AGENTS.md (`/writing-for-agents`), releases and settings stay with the maintainer. |

## Requirements

### Behaviour changes (the fixes)

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-01] | When the agent CLI's last line carries a cost or token value that is not a finite number (a 400-digit int, NaN, a string), the usage reader shall drop that value and never raise. | o10 gains a `total_cost_usd` of `10**400`: red on `7b6c341` (internal-error escalation), green after; usage shows no cost and the task carries on. Property 1. |
| [REQ-V110-02] | Install shall record the pre-commit hook in `OWNED`, so MANIFEST carries its blob like the agents, skill and Cursor rule. When uninstall finds one of these files whose bytes differ from its MANIFEST blob, it shall keep the file and list it under `Kept (edited)`; unedited files are removed as today. With no MANIFEST, uninstall shall delete none of them: it moves every file `ours` recognises into `.specter-uninstalled/<same path>`, the hook into the flat `.specter-uninstalled/git-hooks/pre-commit` (a `.git` path component there would look like a nested repo to `nested_repos` and to a later install), and lists each move. A hook with no MANIFEST row (every install before this change, or a hooks dir outside the repo, which gets no row) is removed only when its bytes equal the installed `.specs/kit/hooks/pre-commit`; otherwise it is kept and listed under `Kept (edited)`. | Selftest section 6, red first: (1) with MANIFEST, an edited agent, skill, hook and `.mdc` survive and are listed, unedited ones are gone; (2) with MANIFEST removed before uninstall, nothing recognised is deleted, each file sits under `.specter-uninstalled/` with its bytes unchanged, and no entry under it is named `.git`; (3) with a MANIFEST that has no hook row, an edited hook is kept and listed, an unedited one is removed. |
| [REQ-V110-03] | `spec_lint --cites` shall accept `` `path#symbol` ``, resolved by a definition of the symbol in the file (FAIL when missing or defined more than once), and the sha-pinned plain-text form of the new-feature playbook (`` `path` (lines a-b at `<sha>`) ``), which is never resolved against the tree and never warned on. In features that are not Done or Dropped it shall WARN on a `path:line` into a file the feature's own design lists under `- **Touches:**` (the design's one machine-readable list of what it moves or deletes) and on a `path:line` into another feature's spec, and on nothing else (#159 items 1 and 2). | New selftest section: symbol found, missing, ambiguous; the plain-text form passes with no WARN; each WARN fires and does not change the exit code; a `path:line` into code the feature does not touch gets no WARN; the `--cites` count on acme-shop is unchanged. After the task, `--cites` on `.specs` lists no `path:line` into a file this feature edits; citations into shell section files (no `name()` head) use the plain-text form. |
| [REQ-V110-04] | When the orchestrator cannot load `kit/scripts/scan_text.py`, it shall halt as a decision before any reviewer reads a report; PR text and the report's words in the escalation shall be withheld, and the Halt reason shall be the fixed string `the injection scanner did not load (kit/scripts/scan_text.py): report withheld`. The board page keeps failing open. | o11: scanner path broken → `Halt(kind="decision")` with that reason, no reviewer dispatched, nothing pushed. Red first. The board's existing fail-open case stays green. |
| [REQ-V110-05] | File names printed in review aids (`sort_diff`'s `### Where to look`, `tiers`' `- set by:`, `ready`'s verification lines) shall be cleaned by one character class, `scan_text.UNSAFE`: C0, C1, bidi controls, zero-width, tag characters and U+2028/2029. `escalation.clean` keeps its own copy, pinned equal to `scan_text.UNSAFE` by a test, because it builds Halt reasons and must not fail when the scanner cannot load. | Selftest section 28: a file named `a<U+202E>txt.exe` and one with U+200B show no raw control in any of the three outputs. Red first. Property 7. |
| [REQ-V110-06] | A fix round shall send only the last gate output, as its raw tail (`tail_text`, not `escalation.evidence`, which drops the `### Gates` block this acceptance needs), cut to its **last** `GATE_OUT_MAX` = 64 000 bytes (the `GATE FAILED` line and the `### Gates` block sit at the end) and read with `errors="replace"`; the planner's diff shall be cut to `DIFF_MAX` = 200 000 bytes, with a line that marks the cut. | o4c: a 20 MB gate output and a file with invalid UTF-8 give no internal error; the prompt's gate-output part is at most 64 000 bytes and still holds the `GATE FAILED` line and the `### Gates` block; its diff part is at most 200 000 bytes plus the cut marker, which is present. |
| [REQ-V110-07] | Building the board shall read at most `MAX_RUNS` = 50 journals (the constant `board_view` already uses), and the board shall be rendered only on events that start a run or an agent step (`task_start`, `dispatch`) and events that close a step (`dispatched`, `dispatch_failed`, `gate`, `review`, `pr`, the end events `pushed`, `escalated`, `stopped`), never on a clock. | o8: with 60 journals, `collect` builds 50 runs; a run is on the board right after `task_start`; a run of 40 events of which 8 start a run or an agent step or close a step renders the board exactly 8 times. |
| [REQ-V110-08] | Every git call in the kit scripts and in the orchestrator's spec lint shall run through `gitrefs.git(root, *args, binary=False, timeout=600)` with the scrubbed environment, and a timeout shall exit 2 naming the command. The orchestrator's child processes shall start through one `run_group` and one `child_env`, and the kit's and the board's gh calls through one wrapper, `track.gh`, with one error line and the caller's timeout (the board keeps failing soft). | Selftest: `gitrefs.git` called with `timeout=2` on a repo whose `.gitignore` is a FIFO exits 2 naming the command, not a hang. G6: `preflight` no longer kills the group after a clean exit and its rc is always an int. Sections 32 and 33 and the board's refresh case pass with the gh deltas task 22 lists. |
| [REQ-V110-09] | `spec_sync_check.py` in block mode shall exit 1 on an unreadable or invalid `spec-kit.json`, and shall refuse a bare `--range` with exit 2 and a usage line. | Sync-check selftest section gains both cases, red first. |
| [REQ-V110-10] | Dead code shall go: the tiers git env block, `drift_rows`' unused `max_age`, `run_task`'s unused `repo`, the stale SECURITY.md branches and `TODO(gates.sh)` docstring in `tests/readme_check.py`. A `runners.*.report` key shall be accepted and ignored, and leave `config.example.json`. | G1 to G4 and G6 green; an old config with `"report": "file"` still loads (o1). |

### No other behaviour changes

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-11] | The moves and splits (`task.py`, `specter_run.py`, `spec_lint.py`, `tiers.py`, both selftests, the shared helpers) shall change no observable behaviour. A consolidation of copies counts as a move only when a differential test shows the copies agree on every input the old callers accepted; otherwise it is a behaviour change and lands as one. | The characterisation tests each task lists pass unchanged before and after it; the property tests ([REQ-V110-17]) pass with a fixed seed and random seeds on both sides; the sorted list of section ids each selftest echoes is the same before and after, so regrouping sections into files does not break the check. |

### The selftest runner (a behaviour change in the gates)

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-12] | Both selftests shall run through one shared runner that runs every section in its own subshell, so one red check never hides the rest of a file; records every failing check and goes on; prints every failure, a `N failed of M` summary and `SKIP <id>: <why>` for every skipped check, counting the skips; and exits 1 if any check failed. `SELFTEST_ONLY` (for `tests/selftest.sh`) and `ORCH_SELFTEST_ONLY` (for `orchestrator/selftest.sh`) select section ids, and a run they leave empty fails, as `ORCH_SELFTEST_ONLY` does today. | A permanent meta-check runs the runner over planted files in a temp dir: one file with two failing sections and one with a failing section print all three failures, the summary counts 3, rc 1; an `ORCH_SELFTEST_ONLY` that matches nothing exits non-zero. |

### One reader per format (a behaviour change: the copies differ today)

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-20] | Each format shall have one reader: the `### Gates` block (`gates.parse_block`, for `ready`, `board_model`, the orchestrator's `gates_text`, green-shape check and PR text, and `escalation.evidence`), Markdown table rows (`gates.split_row`, for `spec_lint`'s `registry`, `decision_rows`, `drift_rows` and `parse_review`), and capped reads (one helper in `orchestrator/stream.py`). `report_table.py` ships alone and keeps its `num`, `ts` and `CTRL` copies under a differential test. Where the old copies disagree the shared reader's answer wins, and each disagreement is a listed delta. Known deltas: `parse_review` and `drift_rows` stop splitting a cell on an escaped pipe, as `split_row` does; `escalation.evidence_text` gets the shared cap (it is uncapped today); `ready.ROW` and `board_model.GATE_ROW` differ on rows the differential property finds, listed per row at the PR; `report_table.CTRL` (adds U+2028/2029, lacks zero-width) becomes equal to `scan_text.UNSAFE`. `gatebox.rows`, which takes every code span where `gate_rows` demands one, does not change: it reads the base's kit, and property 3 pins it on the rows `gate_rows` accepts. | The differential properties run on the old copies first; every disagreement they print is in the PR's delta list. Ready sections 11b to 11e, o8 gate rows, property 1 and the `report_table` test green after; G5 green, since `report_table.py` changes. |

### New checks, so the drift cannot come back

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-13] | A stdlib `kit/scripts/hygiene.py`, configured by the `hygiene` key in `spec-kit.json`, shall enforce size budgets as a ratchet: lines per file kind, a Python function's own lines (by `ast`, a nested def counted once, in itself; budget 80) and the count of over-long lines per file. A file over its budget is pinned at its exact current size: growing FAILs, and shrinking FAILs until the pin follows, so pins stay exact; a new file gets the default. A function over 80 lines passes only when it is on the named exception list and carries a `shortcut:` comment naming what lowers it: `tiers.evidence` (149) and `spec_lint.lint_all` (96) name task 19 (#191, deferred); `install.install`, `ready.check_review` and `ready.main`, over at `7b6c341` but missed by the audit, name #203. It walks the tree itself (skipping `.git`, `target`, `node_modules`, nested repos and virtualenvs, so it needs no git) and FAILs on an empty file list. Specter's G1 runs it. | Selftest section for hygiene: over budget FAILs, a pinned file that shrinks FAILs until its pin follows, one that grows FAILs, a new file over the default FAILs, a function over 80 lines FAILs unless listed, an empty tree FAILs. |
| [REQ-V110-14] | `hygiene.py` shall flag `NAME=value… func` at the start of a command, where `func` is a function defined in a shell file, and report a match inside `$( )` or `( )` as advisory. It suggests `( export NAME=value; func )`. | Selftest: a hit FAILs, a subshell hit is advisory, a plain command with the same shape is no hit. On `7b6c341` it finds the one advisory case the audit names. |
| [REQ-V110-15] | G1 shall check the syntax of every shell file, listed with `find` (`*.sh`, `.githooks/*`, `kit/hooks/*`, pruning `.git`, `target` and `node_modules`), never with `git ls-files`: the Docker run copies the tree without `.git`. It passes the names through `find … -exec sh -c '<loop>' sh {} +`, never `$(find …)`, so a name with a space survives; the loop runs one `sh -n` per file and prints its count, and G1 FAILs (`G1: no shell files found`, rc 1) when the counts sum to 0. The Docker G1 shall also `py_compile` `kit/scripts/*.py` under Python 3.8, in a second `python:3.8-slim` container launched from the host side of `tests/gates.sh`. | A planted syntax error in `kit/hooks/pre-commit` and in an `orchestrator/fakes/*.sh` each turn G1 red, on the host and on a copy of the tree without `.git` (the shape `--docker` sees); a planted error in a shell file whose name has a space turns G1 red; G1 run in an empty temp dir exits non-zero; a 3.9-only construct in a kit script turns the Docker G1 red. |
| [REQ-V110-16] | The AGENTS.md Gates rows for G1 to G4 and G6 shall be `sh tests/gates.sh --only Gn`, so `tests/gates.sh` is the one source of those commands; a G4 check shall enforce it. G5 keeps its own command, `sh tests/acme-build.sh --docker`, as a stated exception (`gates.sh` does not run G5), and the check ignores the G5 row and its note. | The G4 check FAILs on a G1 to G4 or G6 row with any other command, passes on the new table, and passes with the G5 row as it is. |
| [REQ-V110-17] | A stdlib `tests/prop.py` shall run seeded property tests: `check(name, gen, prop, n)` draws from `random.Random(seed)`, the seed comes from `PROP_SEED` or a random draw, and a failure prints `PROP_SEED=<seed>`, the case number and `repr(case)`. The gates print the seed on every run. The ten properties in design.md land with the tasks that list them. A property that is red on today's code is a bug: it goes to a behaviour task, never a quiet fix inside a move PR. | Each property is green with `PROP_SEED` fixed and with random seeds. Planting the `7b6c341` `read_stdout` makes property 1 fail and print a seed that reproduces it. |
| [REQ-V110-18] | Every copy that must ship alone (`gatebox.rows`, `specter_run`'s task and Status grammar, the shell phrase list in `scan-agent-text.sh`, `report_table`'s `num`/`ts`/`CTRL`, `escalation.UNSAFE`, `board_queue.OWNER`) shall have a differential test against its source. | Properties 3, 4 and 5, the `report_table` test and the equality checks fail when one side changes and the other does not. |

### Done

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-19] | The pass is done when a fresh whole-repo audit, by a reviewer that did not write this code, finds no Must-fix or Should-fix issue in the code, every pinned size budget is lowered to the new sizes and the function exception list is empty. | The new audit report in `docs/reviews/`, and the lowered pins and empty exception list in `.specs/spec-kit.json`. This pass closes at task 14 (D3): REQ-V110-19, REQ-V110-09 and REQ-V110-20, and the parts of REQ-V110-08, 10, 11, 13, 15, 17 and 18 traced to tasks 15 to 23, carry to the backlog and stay open. |

## Behaviour deltas

Every observable change is in [REQ-V110-01] to [REQ-V110-10], [REQ-V110-12], [REQ-V110-20] and the two merges tasks 21
and 22 list (deferred, D3) (the worktree-add copies and the gh wrappers, which differ today). Task 15's `Workspace` class (deferred, D3) changes no output
but rewires the containment code, so it goes to the maintainer as behaviour. Nothing else changes. The maintainer signs
the listed deltas off by approving this spec; a delta a differential test finds later is approved at its task's PR.

## Out of scope

- The Markdown review of #110 (README, AGENTS.md, PHILOSOPHY.md, GO.md, kit docs, prompts). It comes after the code
  pass, as its own spec, so the docs describe the final shape.
- The Java code, `board_view.py`'s HTML, CSS and JS beyond structure, `orchestrator/container/Dockerfile`, `tests/live/`.
- #159 item 3, the citation check on the post-change tree in the pre-flight. It stays on #159.
- Parallel selftest runs (`-j`). The per-section subshells make them possible later.
- The audit's six left-out items (lines over 140 characters, the board's hardcoded column name, repeated `registry()`
  parses, `--specs` with no value, a bad `spec-kit.json` traceback in `spec_lint`), except where a task already touches
  the line.
- Any new dependency. Everything stays stdlib, Python 3.8+.

## Open decisions

None. O1 was answered as D2.
