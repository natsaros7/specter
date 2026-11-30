# #110 phase A: whole-repo quality audit

Read at `7b6c341` (main), whole files. Read-only: nothing in the repo was changed. The repo was left clean (`git status` empty).

**What this repo does:** specter is a spec-first workflow kit. `install.sh` copies `kit/` (rules, playbooks and stdlib-only
Python checkers: `spec_lint`, `tiers`, `ready`, `gates`, `sort_diff`, `scan_text`, `provenance`, `track`) into a project's
`.specs/kit/`. `orchestrator/` (specter-run, not installed) drives planner, generator and reviewer agents through one task:
worktrees, gates, review, PR text, a push into a local bare remote. A board page renders the journals.

**Load assumed:** one operator on one machine, one task at a time (slice 1), a few hundred runs of history in
`~/.specter-run`, CI or a pre-commit hook running the kit scripts on repos of normal size. The agents' output and the PR
text are hostile input.

**Gates today:** `sh tests/gates.sh --docker` from a clean `7b6c341`: G1, G2, G3, G4, G6 all `rc=0`, 100 s wall. Slowest
G3 sections are 13e, 13c3, 13c2 (4 s each in the container). The 10+ minute host run is per-process scanner cost (the
selftest itself says ~8800 process launches, 7243 of them git), not slow test logic.

**Trust layer** (merged by the maintainer) in this report means: the Foreman's containment, gate running, review parsing,
screening and push (`orchestrator/task.py`, `gatebox.py`, `specter_run.py` runner and `_git`), the kit's decision
scripts (`gates`, `tiers`, `ready`, `sort_diff`, `scan_text`, `spec_lint`, `provenance`), gate definitions and `AGENTS.md`.

---

## Must fix

1. **A huge cost number crashes the usage reader** (`orchestrator/task.py:151-154`)
   - **What this is:** `read_stdout` reads the agent CLI's last JSON line for tokens and cost. Its docstring says it never raises.
   - **Problem:** `math.isfinite(10**400)` raises `OverflowError`, which nothing catches. Reproduced:
     `{"type":"result","usage":{},"total_cost_usd":1000…(400 zeros)}` → `RAISES OverflowError int too large to convert to float`.
     `dispatch → usage → read_stdout` then escalates the whole task as "internal error". Parked in #110 since 2026-11-29.
   - **Fix:** use the `num()` that `board_model.py:33` already has (it catches `OverflowError`). Move `num` into the new
     `stream.py` (PR 1) and import it in both places. Add the case to o10.
   - **If we skip it:** a box process can kill any task by printing one line. Size S. Trust layer: no (evidence only).

2. **Uninstall deletes files the user edited, with no backup** (`kit/scripts/install.py:561-591`)
   - **What this is:** `uninstall()` removes every agent file, skill, Cursor rule and pre-commit hook that `ours()` recognises.
   - **Problem:** `ours()` only looks for a marker string, so an edited copy still counts as specter's. Reproduced in a
     scratch repo: install with `--agents=claude`, append `MY OWN RULE: never touch prod` to `.claude/agents/reviewer.md`,
     uninstall → `.claude/agents` is gone. The upgrade path backs edited files up (`keep()`); uninstall does not.
     Section 6 of the selftest only checks files that never held the marker.
   - **Fix:** compare each file with its MANIFEST blob (`recorded()` already reads it). Remove only unedited files, keep edited
     ones and list them under "Kept (edited)". Add the edited-agent case to section 6.
   - **If we skip it:** a user who tuned an installed agent or hook loses that work on uninstall. Size S. Trust layer: no.

3. **Spec citations pass when they point at the wrong code, and they block the split** (`kit/scripts/spec_lint.py:789-797`; #159)
   - **What this is:** `--cites` checks `` `path:12` `` citations in specs. G2 and G4 run it.
   - **Problem:** it only checks that the file exists and the line is not blank. Specter's `.specs/` hold 89 `path:line`
     citations, many into the files this pass will move (`spec_lint.py` 15, `gates.py` 6, `task.py`, `install.py` and
     `tests/selftest.sh` 3 each). After a move, most of them still land on some non-blank line and pass while citing
     other code. The ones past the new end of file turn G4 red in the middle of a pure move.
   - **Fix:** do #159 first: `path#symbol` citations, checked by finding `def symbol`, `class symbol` or `symbol()` in the file,
     plus a WARN on `path:line` into a code file. Convert the citations into the files to be split before PR 8.
   - **If we skip it:** every split PR either breaks G4 or leaves the specs silently wrong. Size M. Trust layer: yes (kit `spec_lint`).

4. **The Foreman's injection screen fails open** (`orchestrator/task.py:615-618`, `task.py:780`, `escalation.py:106`, `board_queue.py:124-145`)
   - **What this is:** before the reviewer reads the generator's report, `screened()` masks the lines `scan_text.py` flags.
     `gates_text()` does the same for pr.md, and `proposal()` for escalation.md.
   - **Problem:** all three get the scanner from `board_queue.scanner()`, a loader in the board's UI module. When it cannot
     load `kit/scripts/scan_text.py`, `screened()` hands over the raw report, and `flagged()` swallows every exception and
     answers "clean". The orchestrator always ships next to `kit/scripts/scan_text.py`, so a load failure means an edited or
     broken checkout, which is exactly when the screen matters. The board page should fail open. The Foreman should not.
   - **Fix:** move the loader into a 20-line `orchestrator/scan.py`. The Foreman `Halt(1, kind="decision")`s when it cannot
     load. `gates_text` and `proposal` withhold. The board keeps failing open.
   - **If we skip it:** a broken scanner removes the only screen between generator text and the reviewer, and nothing reports it.
     Size S. Trust layer: yes.

5. **File names can carry bidi and invisible characters into the PR text** (`kit/scripts/sort_diff.py:168-169`; `tiers.py:547`; `ready.py:379`)
   - **What this is:** the `### Where to look` block tells the human which files to read first. `q()` cleans the names.
   - **Problem:** `q()` drops C0 controls and surrogates only. C1 controls (U+0080-009F), bidi overrides (U+202A-202E,
     U+2066-2069) and zero-width characters pass, and git prints raw names under `-z`. A file named
     `a<U+202E>txt.exe` shows up reversed in a hot-spot line. `tiers.py`'s `- set by:` line and `ready.py`'s verification
     lines print names with no cleaning at all. Five sanitisers in the repo strip five different sets (finding 12).
   - **Fix:** one character class in `scan_text.py` (C0, C1, bidi, zero-width, tags), used by `sort_diff.q`, `tiers.label`
     and `ready`, and loaded by `escalation.clean`.
   - **If we skip it:** an agent can make a file look like another in the review aid. Size S. Trust layer: yes.

## Should fix

6. **Every gate output goes into the next prompt, whole** (`orchestrator/task.py:761-763`)
   - **What this is:** each fix round sends the generator or planner the gate outputs so far, and the planner the full diff.
   - **Problem:** `outputs` joins *every* earlier `gate-N.out` in full. In container mode each one can be up to 10 MB
     (`gatebox.OUT_MAX`). Host mode has no cap at all (`gates_host` sets no `RLIMIT_FSIZE`). A Maven run with `-X`, or a
     test that dumps a fixture, puts megabytes into each prompt, and round 2 carries three of them. `p.read_text()` is also
     a strict decode, while `gates()` reads the same file with `errors="replace"`, so stray bytes become an "internal error".
   - **Fix:** send the last output only, through `escalation.evidence()` (error lines plus the `### Gates` block), with a
     byte cap, read with `errors="replace"`. Put a byte cap on the planner's `diff` too.
   - **If we skip it:** cost blowups, or runner failures that escalate as infra. Size S. Trust layer: no.

7. **The board is rebuilt from all history on every journal line** (`orchestrator/specter_run.py:125-136`, `board_model.py:367-375`)
   - **What this is:** `Journal.write` calls `board.write` after every event, about 40 per run.
   - **Problem:** `collect()` parses every journal ever written, reads every gate output tail and scans every queue title,
     then `board_view.render` throws away all but `MAX_RUNS` (50). Journals are never pruned, so each event of the task
     loop costs more as history grows (500 runs × ~40 lines = 20k JSON lines parsed per event, synchronously).
   - **Fix:** in `collect`, slice the reverse-sorted journal list to `MAX_RUNS` before `build_run`. Render only on events
     that close a step (`dispatched`, `gate`, `review`, `pr`, the end events), or when `board.html` is older than 2 s.
   - **If we skip it:** the loop slows linearly with history. Size S. Trust layer: no.

8. **`task.py` does six jobs in 884 lines** (`orchestrator/task.py`)
   - **What this is:** the task loop. It grew from 484 to 884 lines this sprint.
   - **Problem:** one `TaskRun` class holds agent-stdout parsing, worktree containment, gate running, review parsing, PR
     text and push, and the loop. Several of these are pure functions that need no class. Fix rounds keep adding to whatever
     sits nearest. Tests reach it only through end-to-end fakes, or by importing `task` and calling private helpers.
   - **Fix:** split it along the seams below (PRs 9a-9c). Change no behaviour.

   | New module | Moves there (from task.py) | Why this seam |
   |---|---|---|
   | `stream.py` (pure, ~170) | `_open_regular`, `read_report`, `_stream`, `_text`, `read_stdout`, `piped`, `_clip`, `REPORT_MAX`…`NAMES_MAX`, `USAGE`, plus `num`/`ts` from board_model | Hostile-input parsers with no state: unit and property tests |
   | `review.py` (pure, ~120) | `parse_review`, `HEADER`, `gates_text`, the masking body of `screened` as `screen(report, allowed, scan)`, `MASK*`, `KNOWN` | Verdict and PR-text parsing; the Foreman keeps only the journal writes |
   | `verify.py` (~200) | a `Workspace` (sandbox, base_wt, task_wt, adm, work, inv) with `_manifest`, `gitstate`, `snapshot`, `taskgit`, `verify`, `nested_repos`, `changed`, `guarded`, `trust_check`, `TIERS_CHILD`, `GUARD_EXTRA` | The containment contract in one place: what may not change under a worker |
   | `gatebox.py` (+~110) | `gates`, `gate_container`, `gates_host`, `env_fault`, `ENV_FAULTS`, `preflight`, `gates_env`, `check_gates` | gatebox is already "gate policy and the gate container"; host runs belong beside it |
   | `publish.py` (~110) | `pr`, `check_remote`, `push`, `REMOTE_MARK`, `IDENT`, `run_setup` | What leaves the run: PR text and the one pushed ref |
   | `task.py` (~300) | `Halt`, `TaskRun` (setup, dispatch, box, usage, keep, commit, review orchestration, `to_green`), `run_task`, `_cleanup`, `_keep` | The loop only |

   - **If we skip it:** each fix round grows it further, and agents copy its density. Size M (three PRs). Trust layer: yes.

9. **`specter_run.py` mixes CLI, config, journal, process runner, git and spec parsing, and its private names are imported elsewhere** (`orchestrator/specter_run.py`; `task.py:18-19`; `gatebox.py:20`)
   - **Problem:** `task.py` and `gatebox.py` import `_git`, `_killpg`, `_show`, `_prune_state` and `_box_kill`, and `main()` needs
     `sys.modules.setdefault("specter_run", …)` (line 413) to survive the circular import. Four copies of the signal-safe
     `Popen.__new__` spawn (`run_role` 205-239, `task.preflight` 430-440, `task.gates_host` 568-577, `gatebox.run` 146-160)
     differ in small ways: `preflight` kills the group even after a clean exit, and its `rc` can become a `str`. Six places
     build a child environment, and `_lint` (line 290) passes the full environment with no timeout.
   - **Fix:**

   | New module | Moves there | Why |
   |---|---|---|
   | `procs.py` | `SAFE`, `NOCONF`, `ENV_ALLOW`, `GATES_ENV_EXTRA`, `_git`→`git`, `_show`→`show`, `_killpg`, a new `run_group(cmd, timeout, **popen)` replacing the four spawns, a new `child_env(*extra)` replacing the six env dicts | One audited copy of the process and git rules |
   | `config.py` | `die`, `warn_unknown`, `_runner`, `load_config`, `MODEL`, `ENV_NAME`, `BOX_ONLY`, `BOX_TOKEN` | Pure validation, its own tests (o1, o6) |
   | `journal.py` | `STATE`, `Journal` (with the board throttle of finding 7), `stop_requested`, `_prune_state` | The record the board and escalations read |
   | `runner.py` | `box_cmd`, `_box_kill`, `run_role`, `_term_to_exit`, `BOX_M2` | Running one agent |
   | `specs.py` | `TASK`, `AFTER`, `STATUS`, `FEATURE`, `task_items`, `ready_tasks`, `touches`, `preconditions`, `_lint`, `plan` | Reading a feature's spec |
   | `specter_run.py` (~60) | `main` | CLI only; no circular import |

   - **If we skip it:** the spawn idiom drifts four ways, and each module reaches into another's private names. Size M. Trust layer: yes.

10. **Both selftests stop at the first failure and are one file each** (`tests/selftest.sh` 2175 lines, `orchestrator/selftest.sh` 1230)
    - **Problem:** `fail()` runs `exit 1` (line 12 in both), so one red check hides every other one. Three retro reports said
      a test was "not seen red" for this reason. 520 lines of `tests/selftest.sh` are over 140 characters, the longest 583.
      Sections run out of order (13e before 13c3, 11b after 13e) and are tied together by a hand-kept `DEPS` string.
      One-letter helpers are redefined with different bodies: `cl` (642, 921), `el` (720, 1005), `nr` (1077, 1224),
      `bad` (539, 1065), `rv` (1260, 1296). Section 33 reuses section 32's fake gh through a global `PATH` export.
    - **Fix:** a runner plus `tests/lib.sh` and one file per module group:
      - `tests/lib.sh`: `gitq`, `sect`, `fail` (ends the section) and `check` (records and goes on), and the fixture builders of finding 14.
      - `tests/sections/`: `install.sh` (2-9, 15, 15b, 15c), `lint.sh` (1, 1b, 4, 5e-5l, 10-13a, 26, 28b), `platform.sh` (27-27d),
        `tiers.sh` (13b-13e, 13c3, 14, 14b), `ready.sh` (11b-11e), `sort_diff.sh` (28), `scan_text.sh` (29), `eval.sh` (30, 31),
        `gh_tools.sh` (32, 33). A `DEPS` chain never crosses a file, so `DEPS` goes away.
      - `tests/selftest.sh` (~80 lines): runs each file in its own subshell (`( . lib.sh; . file )`), so environment, `PATH` and
        helpers cannot leak between files. It prints every failing file and check, then a `N failed of M` summary, and exits 1
        if any failed. `SELFTEST_ONLY` selects files or section ids. The files are independent, so a later `-j` can run them
        in parallel, the one real fix for host speed.
      - The same for `orchestrator/selftest.sh`: `orchestrator/tests/o1.sh`…`o11.sh` with the shared `repo`, `cfg4`, `cfg6`,
        fake docker and `fx` in `orchestrator/tests/lib.sh`.
    - **If we skip it:** red checks stay hidden behind the first one, and the files keep growing. Size L (mechanical). Trust layer: no.

11. **G1 misses shell files, and AGENTS.md's Gates table is not what runs** (`AGENTS.md` Gates table; `tests/gates.sh:45-48`)
    - **Problem:** G1 is a hand-written list. It misses `kit/hooks/pre-commit` (installed into every user's repo),
      `examples/acme-shop/scripts/scan-agent-text.sh` (G5 runs it) and the 36 `orchestrator/fakes/*.sh`. A syntax error there
      ships green. `tests/gates.sh` also differs from the table in AGENTS.md: its G1 adds `merge-task.sh`, G2 fails on
      "0 citations", and G4 adds the release check. The table AGENTS.md tells agents to run is not the gate.
    - **Fix:** G1 = `git ls-files -z '*.sh' .githooks kit/hooks | xargs -0 -n1 sh -n`. The AGENTS.md rows become
      `sh tests/gates.sh --only Gn`, so `gates.sh` is the one source of the commands.
    - **If we skip it:** a broken hook reaches users, and agents run a gate that is not the real one. Size S. Trust layer: yes (gate definitions, AGENTS.md through `/writing-for-agents`).

12. **The same helper is written several times, and the copies already differ** (named copies)
    - **Markdown table rows:** `gates.split_row`/`gate_rows` (`kit/scripts/gates.py:28-59`), its mirror `gatebox.rows`
      (`orchestrator/gatebox.py:35-50`, takes *every* code span where gates.py demands exactly one),
      `spec_lint.registry` (176-199), `spec_lint.decision_rows` (400-413), `spec_lint.drift_rows` (602, its own `\|` trick),
      `task.parse_review` (785-812, splits on every `|`). `tiers.parse_*` and `ready.check_review` already reuse `split_row`.
    - **`### Gates` block readers** (one format, gates.py:132 writes it): `ready.ROW`/`check_gates` (55, 92),
      `board_model.GATE_ROW`/`parse_gate_rows` (16, 90), `task.gates_text` (782), the green-shape check in `task.gates`
      (536-539), `task.pr` (686), `escalation.evidence` (66).
    - **Control-character stripping:** `escalation.UNSAFE`/`clean` (29-35: C0, C1, bidi, zero-width), `report_table.CTRL`/`clean`
      (17, 28: adds U+2028-2029, no zero-width), `sort_diff.q` (169: C0 only), `board_queue._text` (40: none, relies on
      escaping), `scan_text.escape` (escapes instead).
    - **Capped or safe reads:** `task._open_regular`/`read_report` (91-110), `task._stream` (113-133), `task.keep` (397-418),
      `board_model.read_gate_rows` (76-87, a 64 KB tail), `board_queue.load` (111, a size check), `report_table.read` (32-36,
      `islink` then `open`), `escalation.evidence_text` (85, uncapped), `task.pr` and `to_green` (uncapped, finding 6).
    - **`ts`/`num` and `USAGE`:** `board_model.ts`/`num` (24-38), `report_table.ts`/`num` (50-64, a stated copy), the inline
      check in `task.read_stdout` that lacks the `OverflowError` guard (finding 1). `USAGE` in `task.py:55` and `board_model.py:19`.
    - **Git hardening env block:** `spec_lint.py:70-84` and `tiers.py:81-94`, verbatim. tiers imports spec_lint first, so its copy is a no-op.
    - **Task-line and Status grammar:** `specter_run.TASK`/`STATUS`/`task_items` (24-26, 301-315) against
      `spec_lint.TASK`/`STATUS`/`task_blocks` (86, 99, 214), plus `merge-task.sh:19`'s `open` regex. A stated shortcut with no test.
    - **Injection phrase list:** `scan_text.PHRASE` (33-37) and `scan-agent-text.sh` `PATTERNS` (a stated port). No test that they agree.
    - **gh wrappers and board config:** `track.gh` (48), `provenance.run` (53), `board_queue.refresh` (84). The `queue` key is
      read by `board_queue.config` (27) and `track.target` (68). `OWNER` is defined in `board_queue.py:19` and `track.py:37`,
      `REPO` in `track.py:38` and `provenance.py:46`.
    - **Fake gh:** `tests/selftest.sh:2002` (track, provenance) and `orchestrator/selftest.sh:909` (board queue). Fake docker:
      only `orchestrator/selftest.sh:552`.
    - **Worktree add plus admin dir:** `task.setup` (318-324), `task.review` (646-651), `specter_run._lint` (281-298).
    - **Fix:** one copy each, or, where a copy must ship alone (`report_table.py`, `gatebox.rows` against the base's kit,
      `scan-agent-text.sh`), a differential test that fails when the two disagree (finding 15).
    - **If we skip it:** every new rule has to be added in up to six places, and the copies already differ. Size M overall. Trust layer: partly.

13. **Kit scripts call git with no timeout** (`tiers.py:291,309,315,476,506,602,634`; `gates.py:65-73`; `ready.py:325`; `spec_lint.py:733`; `sort_diff.py:62`; `spec_sync_check.py:23`; `install.py:292`; `orchestrator/specter_run.py:290`)
    - **Problem:** under the orchestrator these run inside a 60-120 s child timeout. In CI and in the pre-commit hook nothing
      bounds them: a FIFO planted as `.gitignore` (the case `_git` already guards against) or a held index lock hangs the
      job. `specter_run._lint` runs spec_lint with neither a timeout nor the scrubbed environment.
    - **Fix:** one `git(root, *args, binary=False)` with `timeout=600`, placed with the hardening block in the new
      `gitrefs.py` (PR 11). All kit scripts use it.
    - **If we skip it:** a hung CI job instead of an exit 2. Size S. Trust layer: yes.

14. **Test fixtures are built eight ways** (`tests/selftest.sh`)
    - **Problem:** the same Gates-plus-Review PR text is written by eight `printf` helpers: `fr` 707, `eq` 722, `bq` 817, `fk` 828,
      `xrd` 853, `crd` 923, `sg` 1314, `blk` 1219. The autonomy profile is written by six: `tprof` 534, `cset` 644, `fset` 688,
      `bset` 772, `xprof` 843, `ev` 1009. A format change to the Review block means eight edits, and a missed one keeps an old
      shape alive in the tests.
    - **Fix:** `pr_text` (gates rows, commit, review lines, extra) and `profile` (tiers, guardrails, evidence) in `tests/lib.sh`.
    - **If we skip it:** format changes miss fixtures, and those tests keep checking the old format. Size S, after PR 6. Trust layer: no.

15. **Mirrored code has no test that it still mirrors; host and container runs test different things** (`orchestrator/gatebox.py:35`; `specter_run.py:22-26`; `tests/selftest.sh:972,1385`; `orchestrator/selftest.sh:782`)
    - **Problem:** `board_model.ROUNDS` has a drift test (o6). `gatebox.rows`, `task_items`, `STATUS` and the shell phrase
      list have none. A kit grammar change passes every gate while the orchestrator still reads the old grammar. Some checks
      run only on one kind of host: the Docker G3 (Linux, root, no Docker inside) silently skips the case-folding check
      (972), the empty-mount check (1385) and the unreadable-directory halt (782, where root changes the expected outcome).
      The host run skips nothing, so the host and Docker G6 runs disagree.
    - **Fix:** differential property tests (next section). Each skipped check prints `SKIP <id>: <why>`, and the runner
      counts the skips in its summary.
    - **If we skip it:** a skipped check reads as a pass. Size S. Trust layer: partly.

16. **`spec_lint.py` and `tiers.py` each hold more than one tool** (`kit/scripts/spec_lint.py` 899, `tiers.py` 793)
    - **Problem:** `lint_all` (622-716) runs config, member lookup, the REQ index, a merged-work git scan, drift and the
      steering budget in one 95-line function. `tiers.evidence` is 155 lines (568-722). `ready`, `sort_diff` and
      `provenance` import both whole modules to reach `fold`, `branch_ref`, `merged_ref`, `profile_at` and `git`.
    - **Fix:** `gitrefs.py` (hardening env once, the timed `git`/`gitz`, `fold`, `branch_ref`, `merged_ref`, `merged_commits`,
      `profile_at`: ~150), `cites.py` (`CITE`, `parse_ranges`, `cites`, `repos`: ~110), `platform.py` (`registry`, `members`,
      `platform_tasks`, `lint_members`: ~200). spec_lint drops to ~450. `evidence.py` takes `evidence`, `earned` and `findings`
      (~200) out of tiers. spec_lint's table readers use `gates.split_row`. The installer copies `kit/scripts/` whole, so new
      files ship with no installer change; `tiers.GUARDED` already covers `.specs/kit/*`.
    - **If we skip it:** the two largest kit files keep growing. Size L (two PRs). Trust layer: yes.

17. **Dead code** (grep-checked across kit/, orchestrator/, tests/ and examples/)
    - `tiers.py:81-94`: the git env block, a no-op after `import spec_lint` (finding 12). 14 lines.
    - `spec_lint.drift_rows(specs, max_age)` (592): `max_age` is never used inside.
    - `task.run_task(cfg, repo, …)` (832): `repo` is documented as unused. Its caller passes `Path.cwd()` for nothing.
    - `runners.*.report` (`specter_run.py:51-52, 56`): its only legal value is `"file"`, and nothing reads it. Accept it silently and drop it from `config.example.json`.
    - `tests/readme_check.py:28-29, 67-76`: the "task 21" SECURITY.md branches. SECURITY.md exists, so `skip=("SECURITY.md",)` and the WARN path can never run. The stale `TODO(gates.sh)` docstring goes too.
    - `spec_lint.py:368-370`: three blank lines.
    - Size S. Trust layer: yes for the tiers and spec_lint lines.

## Nice to have

18. **`spec_sync_check` in block mode lets a broken config through** (`kit/scripts/spec_sync_check.py:42-44, 20-21`)
    - A corrupt `spec-kit.json` prints "check skipped" and exits 0, even when the user chose `block`. `--range` with no value
      is an `IndexError` traceback. Fix: exit 1 on an unreadable config, and refuse a bare `--range`. Size S.

19. **`install.py` keeps run state in module globals** (`kit/scripts/install.py:59, 115-116, 604`)
    - `ROOT`, `UP`, `OWNED` and `ARGS` are set by `install()`/`uninstall()`, and `OWNED` is never reset. One CLI call per
      process makes it harmless today. A test that imports `install` and calls it twice would write the first target's
      files into the second MANIFEST. Fix with a small context object when PR 3 touches the file. Size S.

20. **The Python 3.8 floor is claimed but never run** (every kit docstring)
    - Only `python:3.12` runs the gates. No 3.9+ syntax is in kit/ today (grep for `removeprefix`, `|` unions,
      `strict=` and `match`). Add one `python:3.8-slim` `py_compile` of `kit/scripts/*.py` to the Docker G1. Size S.

Smaller ones left out: 6 (lines over 140 characters across 15 Python files, the hardcoded "Waiting on <maintainer>" column in
`board_queue.ORDER`, `registry()` parsed three times in `lint_all`, `members()` calling `registry()` twice, `--specs`
with no value raising `IndexError` in `spec_lint.main`, and `json.loads` of a bad `spec-kit.json` raising a traceback in
`spec_lint.load_config`).

---

## Property-based tests (stdlib, seeded)

A ~40-line `tests/prop.py`. `check(name, gen, prop, n=300)` draws from `random.Random(seed)`. The seed comes from
`PROP_SEED` or `random.randrange(2**32)`, and a failure prints `PROP_SEED=<seed>`, the case number and `repr(case)`. The
generators build strings from a small alphabet that leans toward the tokens each parser cares about: `|`, backticks,
`\r`, `\n`, U+202E, U+200B, NFKC fullwidth forms, huge ints, `NaN`, nested lists. Ranked by how many real bugs each
would catch:

| # | Property | Target | Would have caught |
|---|---|---|---|
| 1 | `read_stdout` never raises and returns its schema, for any list of JSON lines (random types, huge ints, NaN, deep nesting) | `orchestrator/task.py:143` → `stream.py` | Finding 1 |
| 2 | `drop_block(put_block(x)) == x` and `drop_line(ensure_line(x)) == x`, byte for byte (CRLF, no final newline, empty, markers in text) | `install.py:205-288` | Data loss in user files |
| 3 | Differential: `gatebox.rows(t) == [c for _, c in gates.gate_rows(t)]` for every `t` that `gate_rows` accepts | gatebox / gates | Mirror drift (finding 15) |
| 4 | Differential: `specter_run.task_items` and `spec_lint.task_blocks` give the same tasks; the two `STATUS` regexes agree | specs.py / spec_lint | Grammar drift |
| 5 | `scan_text`: after `screen()`, `scan(out, [])` finds nothing (masking never leaks); `redact` is idempotent; NFKC-equal inputs get equal verdicts; `scan_text.PHRASE` and the shell `PATTERNS` flag the same random phrase strings | scan_text, review.py, scan-agent-text.sh | Screen bypasses (#154, R1) |
| 6 | `parse_review` raises only `Halt` and never loses a verdict row (rows anywhere = rows in the table, or Halt) | review.py | review-115/120-style crashes |
| 7 | `escalation.clean(x, cap)` holds no `UNSAFE` character, is idempotent and is at most `cap` long; `Halt.reason` likewise | escalation | Terminal and markdown injection |
| 8 | `report_table` never crashes on random journal lines, and the exact total equals `math.fsum` of the rows | examples/acme-shop/eval/report_table.py | The #110 plan item |
| 9 | `spec_lint.CITE` plus `parse_ranges`: for generated `` `p:a-b,c` `` every range comes back, and a never-matching shape stays unmatched | spec_lint / cites.py | #159 work |
| 10 | `provenance`/`ready` SHA fields: random hex and junk never crash, and only 7-40 hex digits are accepted | ready.check_gates, check_review | Junk SHAs |

1-4 go into PR 5, before any code moves, so they pin behaviour across the splits.

## Checks to add, so the drift cannot come back

A kit tool, since lessons ship for any repo: `kit/scripts/hygiene.py`, stdlib, run by specter's G1. Config lives in
`spec-kit.json` `hygiene`.

1. **File-size budget as a ratchet.** Each file over its budget is pinned at its current size and may only shrink. A new
   file gets the default.

   | Kind | Budget (lines) | Pinned today, then lowered by the splits |
   |---|---|---|
   | `orchestrator/*.py` | 400 | task.py 884 → 300, board_view.py 424, specter_run.py 420 → 60 |
   | `kit/scripts/*.py` (docstring counted) | 500 | spec_lint.py 899 → 450, tiers.py 793 → 600 then 500, install.py 645 |
   | Test section files `*/tests/*.sh`, `tests/sections/*.sh` | 400 | the two monoliths until PR 6 and PR 7 |
   | Other shell scripts | 150 | none over today |
   | One Python function (ast) | 80 | `tiers.evidence` 155, `lint_all` 95 |
   | One line | 160 | ratchet on the count per file (tests/selftest.sh: 520 lines over 140) |

2. **The `VAR=x func` lint.** For every `*.sh`, collect the names defined as `name() {`, then flag
   `NAME=value… name` at the start of a command. A match inside `$( … )` or `( … )` is reported as advisory, since a
   subshell contains the leak. Today it finds one, `orchestrator/selftest.sh:592`
   (`CLAUDE_CODE_OAUTH_TOKEN=$TOK run …`, inside `$( )`, harmless). The fix it suggests:
   `( export VAR=x; func )`. The PR 6 runner's per-file subshells contain any leak to one file.
3. **Symbol citations** (#159, PR 0): `path#symbol` resolves, and `path:line` into a code file is a WARN in features that
   are not Done or Dropped.
4. **One source for the gates:** a G4 check that every AGENTS.md Gates row is `sh tests/gates.sh --only Gn` and that
   G1 covers `git ls-files '*.sh'` (finding 11).
5. **Mirror tests** (properties 3-5) make every `shortcut: mirrored` comment a checked contract.

---

## Refactor plan, in order

Every PR keeps G1-G4 and G6 at `rc=0` (G5 too when it touches `examples/acme-shop/` outside `.specs/`), and the gates are
re-run by the dispatcher. "Characterise first" means the listed tests land green on the old code before anything moves.
A move PR changes no behaviour. Bug PRs change only the behaviour their finding names.

| PR | What it moves or changes | Characterise first (tests that pin behaviour) | Gates | Size | Trust |
|---|---|---|---|---|---|
| 0 | #159 symbol citations in `spec_lint` (`path#symbol`, WARN on `path:line` into code); convert the specs' citations into task.py, specter_run.py, spec_lint.py, tiers.py, install.py and selftest.sh | new G3 section: symbol found, missing, ambiguous; `--cites` count unchanged on acme | G2, G3, G4 | M | yes |
| 1 | Findings 1, 6, 7: `num` guard in `read_stdout`; last gate output only, capped, `errors="replace"`; board slice and throttle | o10 huge-int case (red first); o4 big-output prompt bound; o8 render count with 60 journals | G6 | S | no |
| 2 | Findings 4, 5: `orchestrator/scan.py`, Foreman fails closed; one character class in scan_text, used by sort_diff, tiers and ready | o11 scanner missing → Halt decision (red first); G3 sect 28 bidi file name (red first) | G3, G6 | S | yes |
| 3 | Finding 2: uninstall keeps edited files (MANIFEST compare); globals → context (19) | G3 sect 6: edited agent, skill, hook and .mdc survive and are listed (red first) | G3 | S | no |
| 4 | Finding 11, checks 1, 2, 4: G1 over every tracked shell file; AGENTS.md rows point at gates.sh; `kit/scripts/hygiene.py` with today's sizes pinned | G3 section for hygiene.py (budget over, ratchet, `VAR=x func` hit and miss) | G1, G3, G4 | S | yes |
| 5 | `tests/prop.py` and properties 1-4, 7 (no code change) | the properties themselves, green on current code with a fixed seed and then random seeds | G3, G6 | M | no |
| 6a | `tests/lib.sh` and runner; sections moved verbatim into `tests/sections/*.sh`; report-all-failures | before and after: identical list of echoed section ids; a planted failure in two files shows both | G1, G3 | L (mechanical) | no |
| 6b | Fixture builders `pr_text` and `profile` (finding 14); renamed one-letter helpers | 6a green; diff is fixture code only | G3 | S | no |
| 7 | The same for `orchestrator/selftest.sh` → `orchestrator/tests/o1..o11.sh` and lib; one fake gh shared with 6a's lib | identical section ids; planted double failure | G1, G6 | L (mechanical) | no |
| 8 | `specter_run.py` → procs, config, journal, runner, specs and a thin CLI; one `run_group`, one `child_env`; no circular import; public names | o1-o3, o6 green unchanged; o9's static Halt check runs over the new files; property 4 | G6 | M | yes |
| 9a | `task.py` → `stream.py`, `review.py` (pure) | properties 1, 5, 6; o10, o11 unchanged | G6 | M | yes |
| 9b | Gate running into `gatebox.py` (`gates`, `gates_host`, `gate_container`, `env_fault`, `preflight`) | o4, o6, o7 unchanged; property 3 | G6 | M | yes |
| 9c | `verify.py` Workspace and `publish.py`; task.py is the loop only (~300) | o4, o5, o7 tripwire cases unchanged; budget lowered to 400 | G6 | M | yes |
| 10 | One `### Gates` block parser (`gates.parse_block`) for ready, board_model, task; one capped-read helper; `num`/`ts` shared (report_table keeps its copy plus a differential test) | ready sections 11b-11e, o8 gate rows, property 1 | G3, G6 | M | yes |
| 11 | `spec_lint` → `gitrefs.py` (hardening env once, timed git, finding 13), `cites.py`, `platform.py`; tiers' env block deleted; table readers use `split_row` | G2, G3 sections 1-13a, 27*, 5*; property 9 | G2, G3, G4 | L | yes |
| 12 | `tiers.py` → `evidence.py` | G3 13c3, 13e, 14 unchanged | G3 | M | yes |
| 13 | Dead code (17) and Nice to have (18, 20) | G3 readme section; sync-check section gains the block-mode case (red first) | G1-G4 | S | yes (tiers, spec_lint lines) |
| 14 | Fresh audit (the issue's "done when"); lower every pinned budget to the new sizes | n/a | all | S | n/a |

Order constraints: PR 0 before any PR that moves cited code (8-12). PR 5 before 8-10, since its properties pin the code
those PRs move. 6a and 7 can run in parallel with 1-4. 9a, 9b and 9c are sequential (each moves code out of the same file).

**Total:** 17 PRs (7 S, 7 M, 3 L). Roughly 5,000 lines moved verbatim, 1,200-1,600 lines changed, and net about
-400 to -600 lines (duplicates, fixtures, dead code).

**Verdict:** fix 1 (one-line crash), 2 (user data loss) and 4 (the screen fails open) first; land 3 (#159) before any split.

**Lean:** -400 to -600 lines, -0 dependencies (none to remove: stdlib only).

**Not checked:** the Java code, the Markdown docs and prompts (later phases); `board_view.py` HTML, CSS and JS beyond
structure; `kit/scripts/spec_report.py` past its git call; `orchestrator/container/Dockerfile`; `tests/live/`. The host
gate run was not timed (only Docker: 100 s, all green). Python 3.8 was not run. A no-caller scan of every `def` in kit/scripts,
orchestrator and eval found no function without a caller, so the dead code is parameters, branches and config only.
