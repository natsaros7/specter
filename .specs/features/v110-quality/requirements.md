# v110 Whole-repo quality pass — Requirements

Status: Proposed
Tracker: #110 (related: #159 symbol citations). Branch `spec/v110-quality`. Size L: 18 PRs, most of them mechanical.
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
- **The Foreman's injection screen fails open.** `screened` in `orchestrator/task.py` masks the lines `scan_text.py`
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
and the 37 `orchestrator/fakes/*.sh` (`ls | wc -l`; the audit said 36). The Gates table in `AGENTS.md` differs from what `tests/gates.sh` runs (G1 adds
`merge-task.sh`, G2 fails on "0 citations", G4 adds the release check). Six helpers exist in two to six copies that
already differ (table rows, `### Gates` block readers, control-character stripping, capped reads, `num`/`ts`, the git
hardening env). The `VAR=x func` env leak bit twice on 2026-11-29 (#110). The audit lists each copy by name.

## User story

As the maintainer, I want the code agents copy from to be small, single-purpose and tested by properties, with the
real bugs fixed and checks that stop it growing back, so that slice 2 starts from code I would accept in review.

## Decisions that block implementation

| # | Decision | Answer |
|---|---|---|
| D1 | Who merges what (the maintainer, 2026-11-30, #110) | The controller merges mechanical moves and splits, trust layer included, at the bar in #110: green gates at the head, a clean Opus review at the head, `provenance.py` PASS and property tests green. Behaviour changes in the trust layer go to the maintainer. |

Open: O1 in [design.md](design.md#open-decisions).

## Requirements

### Behaviour changes (the fixes)

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-01] | When the agent CLI's last line carries a cost or token value that is not a finite number (a 400-digit int, NaN, a string), the usage reader shall drop that value and never raise. | o10 gains a `total_cost_usd` of `10**400`: red on `7b6c341` (internal-error escalation), green after; usage shows no cost and the task carries on. Property 1. |
| [REQ-V110-02] | When uninstall finds an agent file, skill, Cursor rule or pre-commit hook whose bytes differ from its MANIFEST blob, it shall keep the file and list it under `Kept (edited)`. Unedited files are removed as today. | Selftest section 6: an edited agent, skill, hook and `.mdc` survive uninstall and are listed; unedited ones are gone. Red first. |
| [REQ-V110-03] | `spec_lint --cites` shall accept `` `path#symbol` ``, resolved by a definition of the symbol in the file (FAIL when missing or defined more than once), and shall WARN on a `path:line` into a non-Markdown file or into another feature's spec, in features that are not Done or Dropped (#159 items 1 and 2). | New selftest section: symbol found, missing, ambiguous; the WARN fires and does not change the exit code; the `--cites` count on acme-shop is unchanged. After the task, `--cites` on `.specs` lists no `path:line` into a file this feature edits. |
| [REQ-V110-04] | When the Foreman cannot load `kit/scripts/scan_text.py`, it shall halt as a decision before any reviewer reads a report; PR text and escalation text shall be withheld. The board page keeps failing open. | o11: scanner path broken → `Halt(kind="decision")`, no reviewer dispatched, nothing pushed. Red first. The board's existing fail-open case stays green. |
| [REQ-V110-05] | File names printed in review aids (`sort_diff`'s `### Where to look`, `tiers`' `- set by:`, `ready`'s verification lines) and escalation text shall be cleaned by one character class in `scan_text.py`: C0, C1, bidi controls, zero-width and tag characters. | Selftest section 28: a file named `a<U+202E>txt.exe` and one with U+200B show no raw control in any of the three outputs. Red first. Property 7. |
| [REQ-V110-06] | A fix round shall send only the last gate output, through `escalation.evidence`, under a byte cap and read with `errors="replace"`; the planner's diff shall be byte-capped too. | o4: a 20 MB gate output and a file with invalid UTF-8 give a prompt under the cap and no internal error. |
| [REQ-V110-07] | Building the board shall read at most `MAX_RUNS` journals, and the board shall be rendered only on events that close a step (`dispatched`, `gate`, `review`, `pr`, the end events) or when `board.html` is older than 2 s. | o8: with 60 journals, `collect` builds 50 runs; a run of 40 events renders the board at most once per closing event. |
| [REQ-V110-08] | Every git call in the kit scripts and in the orchestrator's spec lint shall run with a timeout and the scrubbed environment, and a timeout shall exit 2 naming the command. The orchestrator's child processes shall start through one `run_group` and one `child_env`. | Selftest: a FIFO planted as `.gitignore` with a short test timeout gives exit 2, not a hang. G6: `preflight` no longer kills the group after a clean exit and its rc is always an int. |
| [REQ-V110-09] | `spec_sync_check.py` in block mode shall exit 1 on an unreadable or invalid `spec-kit.json`, and shall refuse a bare `--range` with exit 2 and a usage line. | Sync-check selftest section gains both cases, red first. |
| [REQ-V110-10] | Dead code shall go: the tiers git env block, `drift_rows`' unused `max_age`, `run_task`'s unused `repo`, the stale SECURITY.md branches and `TODO(gates.sh)` docstring in `tests/readme_check.py`. A `runners.*.report` key shall be accepted and ignored, and leave `config.example.json`. | G1 to G4 and G6 green; an old config with `"report": "file"` still loads (o1). |

### No other behaviour changes

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-11] | The moves and splits (`task.py`, `specter_run.py`, `spec_lint.py`, `tiers.py`, both selftests, the shared helpers) shall change no observable behaviour. A consolidation of copies counts as a move only when a differential test shows the copies agree on every input the old callers accepted; otherwise it is a behaviour change and lands as one. | The characterisation tests each task lists pass unchanged before and after it; the property tests ([REQ-V110-17]) pass with a fixed seed and random seeds on both sides; the selftests echo the same list of section ids before and after. |
| [REQ-V110-12] | Both selftests shall run every section file in its own subshell, record every failing check and go on, print a `N failed of M` summary, print `SKIP <id>: <why>` for every skipped check and count the skips, and exit 1 if any check failed. `SELFTEST_ONLY` selects files or section ids. | A permanent meta-check runs the runner over two planted failing files in a temp dir: both failures print, the summary counts 2, rc 1. |

### New checks, so the drift cannot come back

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-13] | A stdlib `kit/scripts/hygiene.py`, configured by the `hygiene` key in `spec-kit.json`, shall enforce size budgets as a ratchet: lines per file kind, lines per Python function (by `ast`) and the count of over-long lines per file. A file over its budget is pinned at its current size and may only shrink; a new file gets the default. Specter's G1 runs it. | Selftest section for hygiene: over budget FAILs, a pinned file that shrinks passes, one that grows FAILs, a new file over the default FAILs. |
| [REQ-V110-14] | `hygiene.py` shall flag `NAME=value… func` at the start of a command, where `func` is a function defined in a shell file, and report a match inside `$( )` or `( )` as advisory. It suggests `( export NAME=value; func )`. | Selftest: a hit FAILs, a subshell hit is advisory, a plain command with the same shape is no hit. On `7b6c341` it finds the one advisory case the audit names. |
| [REQ-V110-15] | G1 shall check the syntax of every tracked shell file (`git ls-files` for `*.sh`, `.githooks/`, `kit/hooks/`), and the Docker G1 shall `py_compile` `kit/scripts/*.py` under Python 3.8. | A planted syntax error in `kit/hooks/pre-commit` and in an `orchestrator/fakes/*.sh` each turn G1 red; a 3.9-only construct in a kit script turns the Docker G1 red. |
| [REQ-V110-16] | Every row of AGENTS.md's Gates table shall be `sh tests/gates.sh --only Gn`, so `tests/gates.sh` is the one source of the commands; a G4 check shall enforce it. | The G4 check FAILs on a row with any other command and passes on the new table. |
| [REQ-V110-17] | A stdlib `tests/prop.py` shall run seeded property tests: `check(name, gen, prop, n)` draws from `random.Random(seed)`, the seed comes from `PROP_SEED` or a random draw, and a failure prints `PROP_SEED=<seed>`, the case number and `repr(case)`. The ten properties in design.md land with the tasks that list them. | Each property is green with `PROP_SEED` fixed and with random seeds. Planting the `7b6c341` `read_stdout` makes property 1 fail and print a seed that reproduces it. |
| [REQ-V110-18] | Every copy that must ship alone (`gatebox.rows`, `specter_run`'s task and Status grammar, the shell phrase list in `scan-agent-text.sh`, `report_table`'s `num`/`ts`) shall have a differential test against its source. | Properties 3, 4 and 5 and the `report_table` test fail when one side's grammar changes and the other does not. |

### Done

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V110-19] | The pass is done when a fresh whole-repo audit, by a reviewer that did not write this code, finds no Must-fix or Should-fix issue in the code, and every pinned size budget is lowered to the new sizes. | The new audit report in `docs/reviews/`, and the lowered pins in `.specs/spec-kit.json`. |

## Behaviour deltas

Every observable change is in [REQ-V110-01] to [REQ-V110-10] and [REQ-V110-12]. Nothing else changes. The
maintainer signs them off by approving this spec; each behaviour task names its deltas again in its PR.

## Out of scope

- The Markdown review of #110 (README, AGENTS.md, PHILOSOPHY.md, GO.md, kit docs, prompts). It comes after the code
  pass, as its own spec, so the docs describe the final shape.
- The Java code, `board_view.py`'s HTML, CSS and JS beyond structure, `orchestrator/container/Dockerfile`, `tests/live/`.
- #159 item 3, the citation check on the post-change tree in the pre-flight. It stays on #159.
- Parallel selftest runs (`-j`). The per-file layout makes them possible later.
- The audit's six left-out items (lines over 140 characters, the board's hardcoded column name, repeated `registry()`
  parses, `--specs` with no value, a bad `spec-kit.json` traceback in `spec_lint`), except where a task already touches
  the line.
- Any new dependency. Everything stays stdlib, Python 3.8+.

## Open decisions

O1 (who merges the uninstall fix) is in [design.md](design.md#open-decisions).
