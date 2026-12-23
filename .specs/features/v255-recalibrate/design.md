# v255 Recalibrate: Design

Eight tasks, one per area of the audit, cut so that a reviewer can approve or reject each alone. Tasks 1 to 4 and 6
touch disjoint Python and Markdown files and are built in parallel; task 5 (the kit's shared module) waits for task 1,
task 7 (the orchestrator's structure) waits for tasks 2, 3 and 4; task 8 is the story PR. Most fixes are a few lines
each; the report gives the line counts, and this design fixes only what the report leaves open.

**Who builds what.** No task goes through the factory: each touches the trust tier (`kit/scripts/*`, `tests/*`,
`.githooks/*`; reviewer deep, human at the story PR, `.specs/steering/autonomy.md`); tasks 3, 4 and 7 touch
`orchestrator/*`, and tasks 5 to 8 may touch `.specs/features/*/requirements.md` or `tasks.md`, both guarded by
`orchestrator/workspace.py` (GUARD_EXTRA). The controller's builders build every task by hand. **Shell is the controller's**: a builder writes each shell change (`*.sh`, `.githooks/pre-push`, the fakes) into
its PR as an exact block and the controller pastes it, as in v260. `.specs/spec-kit.json` (guarded by
`kit/scripts/tiers.py` GUARDED) follows v240's precedent: a task whose change moves a hygiene pin (pins are exact) or
adds a key writes its rows into its PR, and the controller lands them and resolves rows of two tasks that meet. A pin
that only tightens is that; a pin that would rise (a ratchet loosened) is the maintainer's, listed in the story PR
beside the `AGENTS.md` lines. `AGENTS.md` is the maintainer's: tasks 4 and 6 propose its lines in their PRs and task 8
collects them, with `AGENTS.md` (line 47 at `994b8b5`) (the G4 row naming `kit/scripts/org_check.py`) among them.

**Model tiers.** Build: deep for task 2 (the installer writes into users' repos) and task 3 (paid runs, locks, the
diff decoder); standard for the rest. Review: deep for every task (all are trust tier).

## Depends on (by name, not re-specified)

| From | What this story uses | Used by |
|---|---|---|
| `kit/scripts/install.py` `drop` (inside `uninstall`), `keep`, `ensure_line`, `drop_line` (unchanged) | The MANIFEST compare, the backup, the `.gitignore` line pair | task 2 |
| `orchestrator/task_loop.py#child` exit-2 branch (unchanged) | A child's exit 2 becomes a hold at the board rung with its last stderr line | task 3 |
| `orchestrator/workspace.py#guarded` and `GUARD_EXTRA` (unchanged) | Which paths a factory task may not touch | every task (who builds) |
| v250's `gates.py --head` (unchanged except [REQ-V255-16]) | Every task head gated at its exact sha; the green marker is written by it | every task, task 4 |
| `orchestrator/tests/board_sky_test.py` and its line in o8 (retired in v380; `control_room_test.py` keeps the pattern) | The pattern for a `unittest` file run by one line at a section's head | task 7 |
| `kit/scripts/spec_graph.py#parse` and `kit/scripts/spec_lint.py#task_blocks` | The kit's task-line and `after:` rule the orchestrator loads instead of its copy | task 7 |

## Approach ([REQ-V255-01] to [REQ-V255-25])

| Piece | Where | Task | REQs |
|---|---|---|---|
| Guard diff format, audit scope, spec-sync `-z`, evidence remote | `guards.py`, `merge_bar.py`, `spec_sync_check.py`, `handover.py`, two playbook sentences | 1 | [REQ-V255-01] [REQ-V255-02] [REQ-V255-03] [REQ-V255-04] |
| Markers, atomic upgrade, uninstall, install output | `kit/scripts/install.py` | 2 | [REQ-V255-05] [REQ-V255-06] [REQ-V255-07] [REQ-V255-08] |
| Locks, decoder, rerun hint, precheck exit, SIGTERM | `task.py`, `workspace.py`, `specter_run.py`, `review.py`, `story_pr.py`, `escalation.py`, `escalate.py`, `prepare.py`, `organize.py`, `task_loop.py` | 3 | [REQ-V255-09] [REQ-V255-10] [REQ-V255-11] [REQ-V255-12] [REQ-V255-13] |
| Merge-base version, G6 shards and timer, green marker, seed, Python 3.8, labels, dead tests | `tests/gates.sh`, `orchestrator/selftest.sh`, `orchestrator/tests/lib.sh`, `.githooks/pre-push`, `kit/scripts/gates.py`, tests | 4 | [REQ-V255-14] [REQ-V255-15] [REQ-V255-16] [REQ-V255-17] [REQ-V255-18] [REQ-V255-19] |
| Kit `_lib.py` | new `kit/scripts/_lib.py` and its five users | 5 | [REQ-V255-20] |
| `org_check.py` out of the kit; card wording | `git mv` to `tests/`, its callers, 6 kit files | 6 | [REQ-V255-21] |
| Unit tests, sibling-kit loader, `core.py`, `child_env`, `is_our_bot`, config once | `orchestrator/` | 7 | [REQ-V255-22] [REQ-V255-23] [REQ-V255-24] |
| Story PR | the integration branch to `main` | 8 | [REQ-V255-25] |

### Task 1: kit safety

- **Guards.** The one `git diff` call in `kit/scripts/guards.py#changed` gains `-c core.quotePath=false` and
  `--src-prefix=a/ --dst-prefix=b/`; the `+++ b/` parse stays and strips one trailing `\t` (git appends it to a path
  that holds a space). A name with `"` or a control character stays quoted: out of scope, named in a `shortcut:`
  comment. `tiers.py` and `sort_diff.py` already read diffs with `-z` and need nothing.
- **The bar.** Findings are classified where they are made, never by matching their text: `audit` returns them in
  three groups, this landing's (the worktree check run with the merged branch and head), could-not-run (a
  `track_findings` result of `track: could not run`, a `Fail` or gh output error in the audit), and the rest
  (`track: mismatches`, other worktrees and branches, `__pycache__`). After a merge, exit 3 when the first two groups
  are not empty, or cleanup failed (as today); the rest print as `merge_bar: audit (not this landing): ...`.
  `--audit` alone is unchanged (exit 1 on any finding). The merged-head check iterates `wts[1:]`; the `__pycache__`
  scan keeps `wts`. The module docstring's exit-3 sentence and `kit/playbooks/next-task.md` and
  `kit/playbooks/parallel.md` change to: exit 3 names this landing's leftovers, clear them; `audit (not this
  landing)` lines go to their owner and do not stop the line. `docs/reference.md` is task 6's file; its one-line
  summary of exit 3 stays true.
- **Spec-sync.** Both git calls take `-z` and split on `"\0"`; `--range` with no value prints the usage and returns 2.
- **Evidence.** `evidence(pr, files, remote, full)`: the fetch, the remote-tracking ref (`refs/remotes/<remote>/evidence`)
  and the push use `remote`; each link uses `full`. `handover` already checked that `remote` is `full`.

### Task 2: the installer

- **Markers.** One helper counts `BEGIN` and `END` in the text: (0, 0) and (1, 1 with begin first) proceed as today;
  any other shape prints the "markers are broken" line and returns without writing. `put_block` returns False then,
  so the caller prints nothing more; `drop_block` returns False, so uninstall does not list the block as removed.
- **Atomic upgrade.** In order: (1) best effort, remove a leftover `.specs/kit.bak-new/` and every
  `.specs/kit.bak-old-*/`, a warning per one that stays; if there is no `kit` but a `kit.bak-old-*`, rename the newest whole one
  (`ours()` accepts it; a partly deleted one is only removed) back first, before the install mode is read (so the run is an upgrade, not a fresh install). (2) Backups (`keep`) as today. (3) Copy every part into `kit.bak-new/` (the same `copytree` with
  `ignore_patterns("install.py", "__pycache__")`), write VERSION and a kit-only MANIFEST into it; an error here removes
  it and exits 1. (4) `os.rename(kit, kit.bak-old-<pid>-<n>)` (the first free `n`), `os.rename(kit.bak-new, kit)`: a leftover,
  even one with a reused pid, never blocks the rename. (5) Remove `kit.bak-old-<pid>-<n>`; a failure is one warning naming it and the run
  goes on. (6) The retired-card restore, the hook, and the full MANIFEST (kit plus owned files) as today. A fresh
  install takes steps 3 and 4 with nothing to move. The `kit.bak-` prefix is already skipped by `spec_lint` and, with
  `kit.bak-*/` in `.specs/.gitignore`, by git. A user's own file at the kit root goes with the old kit: `keep()`
  backed it up in step 2. `--dry-run` prints the same planned lines.
- **Uninstall.** `__pycache__` folders under the kit are removed first (generated; they would block the empty-folder
  pass). Then `drop()` for each `kit_files(kit)`, then VERSION and MANIFEST, then `os.rmdir` bottom-up on the folders
  left (only empty ones go). With no MANIFEST, `drop()` moves every kit file (about 100) to `.specter-uninstalled/`
  where today they are deleted: on purpose, since edits cannot be told apart. `shutil.rmtree(kit, ignore_errors=True)` is deleted. An `OSError` on a delete is a
  `Kept (could not remove)` line and exit 1. The `(your backup)` list in `uninstall` skips `kit.bak-new` and
  `kit.bak-old-*`: those are removed with step (1)'s helper, never shown as the user's.
- **Who runs it.** `install_skill` takes the URL for a project install and `kit_home` for `--user`. The URL is README's
  clone URL without `.git`; the SKILL.md row that names `{{KIT_HOME}}/GO.md` reads `<url>/blob/main/GO.md` for a
  project install, so the link resolves. The agent skip
  branch is deleted; one line when a user-level agent of that name exists. The upgrade branch of the closing message
  comes first. `ensure_line(c, specs / ".gitignore", "kit.bak-*/")` next to the `report.html` line; the matching
  `drop_line` in uninstall.
- **Size.** `install.py` is pinned at 675 lines and a pinned file may only shrink. The change must fit by deleting what
  it makes dead (the skip branch, the in-place part loop, the `rmtree` path); the pin follows the new size. If it does
  not fit, the PR says by how many lines and proposes the raised pin, and the maintainer decides at the story PR (a
  raised pin loosens a ratchet). `uninstall` must stay under the 80-line function budget.

### Task 3: orchestrator fixes

- **Locks.** One function `lock(name)` in `orchestrator/workspace.py` (next to `_cleanup`): open
  `STATE/locks/<name>` with `O_CREAT`, `flock(LOCK_EX | LOCK_NB)`, return the open fd (kept for the process life), or
  None when held. Any other `OSError` refuses too (fail closed), naming it. Names: `sandbox-<hash>`, the first 16 hex of the
  sha256 of the sandbox's resolved `git rev-parse --git-common-dir` (two worktrees of one clone share the hashed
  `worktrees/` folder, so they share the lock); in platform mode also `task-<owner>_<name>-<feature>-<n>`; the organizer
  takes `organize-<same hash>`, not the sandbox lock, because its task children take that one. `TaskLoop.move` takes
  the sandbox lock around its fetch and checkout and closes it before `child` starts: a manual run live on the sandbox
  makes the organizer hold at the operations rung instead of moving that run's HEAD. A run that slips in between the
  release and the child's start makes the child exit 2, a hold at the board rung, as today. `specter_run.py` is pinned at
  448 lines, so the helper does not go there.
- **Decoder.** The two defaults change to `errors="replace"`. The builder greps every `_git(` and `.git(` caller and
  names in the PR any that needs strict; the known one is the scan-allow read, which passes `errors=None`.
- **Story diff.** `StoryPR.close`'s diff call gets the same pinned flags as [REQ-V255-01] (same line as the decoder
  fix): a non-ASCII file's `shortcut:` lines are read.
- **Rerun hint.** `brief(..., plan=None)`; `RUN` gains ` --plan {plan}` when set. Two callers build the text and both
  pass the platform's issue: `orchestrator/escalate.py#escalate` (the file, through `safe_brief`) and
  `Escalate.post_body` (the GitHub post through `escalation.post_text`, used by `Escalate.post_escalation` and by the
  seat's release comment in `route.py`). `safe_brief` and `post_text` pass it through.
- **Precheck.** The `preconditions: FAIL` print and `return 1` become one `bad(...)` call. The `plan` command's own exit
  1 is a different contract and stays.
- **SIGTERM.** `sr._term_to_exit()` is the first line of `organize.main`. In `task_loop.child`, a `BaseException`
  around `communicate()` sends the child TERM, calls `communicate(timeout=30)` (it reads the pipe, so a child writing
  on its way out never blocks), then KILL, and re-raises.

### Task 4: gate speed and test hygiene

- **#491.** Line 18 of `tests/gates.sh` reads VERSION at `git merge-base HEAD origin/main`; no merge base gives an
  empty `BASE_VERSION`, as a missing `origin/main` does today. `shortcut:` a shallow clone has no merge base, so a
  release there skips the overview check; deepen the fetch if gates ever run in CI.
- **Shards in `orchestrator/selftest.sh`, not `tests/gates.sh`.** The section list and the order check live there, and
  the G6 row in `tests/gates.sh` stays as it is (task 6 edits the G4 row next to it). When `GATES_PAR=1` and
  `ORCH_SELFTEST_ONLY` is empty, the script runs its order checks, starts 4 background children of itself with
  `ORCH_SELFTEST_ONLY` set (ids k, k+4, k+8, ...), waits, prints each output whole with `G6 shard <k>/4 rc=<rc>`, and
  exits with the worst rc. Each child runs its own secret sweep. A guard run sets `ORCH_SELFTEST_ONLY`, so it never
  shards. The G6 container keeps `--memory 2g`; a shard that exits 137 raises it, and the PR says so.
- **Timer.** `orchestrator/tests/lib.sh`'s `sect` prints the previous section's seconds as `tests/lib.sh` does; the
  script calls `sect_end` after the loop.
- **Seed.** `tests/gates.sh` sets `PROP_SEED` from `HEAD^{tree}` on the host (beside `BASE_VERSION`) and passes `-e
  PROP_SEED` into the container. The tree, not the commit: the marker below is keyed by the tree, so the verdict is a
  function of the key.
- **Green marker.** Written only by a full default run: `--file` not given (`--specs` may be: specter always passes `--specs .specs`, and the table blob in the name ties the marker to the table that ran), `gate_table` returned 0
  (every row ran and passed), none of the `gates_partial_env` variables (the invoking checkout's list and the head's together, so a head cannot narrow its own) set in gates.py's environment, and the head's copy unchanged by the rows. That key is
  new in `spec-kit.json`, read like `gates_parallel` (a list of names, default `[]`, `ValueError` on another shape) and
  documented in `kit/docs/upgrading.md` at the release, as `gates_parallel` was; specter's own config lists the five
  variables its gates read (`SELFTEST_ONLY ORCH_SELFTEST_ONLY GUARDS BASE_VERSION PROP_SEED`), so a builder shell with
  `GUARDS=` exported never writes one. The key's third part, the Gates table file's blob id at the head, is also in the
  tree; it is there so the hook can match it with one `git rev-parse HEAD:.specs/steering/spec-rules.md`. Under the git
  common dir, so every worktree of the clone shares it and it goes with the clone. The hook needs no base argument: the
  base half is the merge base, always an ancestor of the commit gated, so the hook checks that it is an ancestor of
  HEAD; anything it cannot compute runs the gates. `shortcut:` GUARDS and BASE_VERSION are computed against
  `origin/main` while the base half is the merge base with the PR's base, so a push after `origin/main` moved can skip
  a run whose guard list would differ; the bar's provenance check at the head still applies.
- **Python 3.8.** In the `--docker` block the image is `python:3.8` when `--only G3`, else `python:3.12`. That image is Debian 12,
  whose git 2.39 has no `check-attr --source`: `tiers.py#attrs` falls back to a temporary index (`read-tree`, then
  `check-attr --cached`), which also keeps a none change from falling to spot on such a git outside the lane. A full
  `--docker` run (the pre-push path) stays one `python:3.12` container, with a `shortcut:` comment: `gates.py --head`
  runs one row per gate and is the run of record.
- **Labels.** Two checks in `gate_rows`: an empty label, a label in a set of seen ones. `tests/prop.py` property 3
  labels every drawn row `lbl`, so its compare floor fails with the check in (reproduced: 72 of 300 cases). Its `gen3`
  draws `"lbl%d" % i` instead: two lines in property 3 (`row` takes the index, the comprehension passes it), while
  task 2 edits property 2 of the same file. Those lines are the controller's paste, as shell is, so the builders' Touches stay disjoint and the two edits sit about 30 lines apart.
- **Dead and duplicate.** Sections 1 and 35 and their `tests/sections.order` lines go; the new section 34g takes 35's
  place. The selftest's header comment drops "example specs lint clean". `tests/sections/track.sh` lines 3 to 53 and
  the `PATH`/`GH_*` restore go; the `track_test.py` line stays.

### Task 5: kit `_lib.py`

`kit/scripts/_lib.py` starts with `sys.dont_write_bytecode = True` and holds six names:
`Fail`, `REPO`, `run(cmd, ok=(0,), stdin=None, env=None, timeout=120)`, `git(*args, ...)`, `gh_json(path)` and
`pr_facts(repo, pr)` (the bar's `facts`: every field there, a 40-hex sha). It absorbs provenance's `Fail`, `REPO`,
`run` and `git`; track's `REPO`, `Fail` and the body of `gh` (`gh` keeps only its dry-run print); handover's `git`
(`Stop` stays: it carries the exit code); the bar's `api_json` and `facts`; `pr_body.read`; `handover.pr_info`. Left
alone on purpose: the one-line `-C root` lambdas, `install.git` (returns a CompletedProcess on purpose), `gates.git`,
`tiers.profile_at`/`git`/`gitz`. Importers use the same `sys.path.insert(parent)` line the kit scripts use, which
`python3 -I` needs.

### Task 6: the kit boundary

`git mv kit/scripts/org_check.py tests/org_check.py`; its `--root` default points at the repo root from `tests/`.
Callers: `tests/gates.sh` (the G4 row, twice), `tests/sections/org.sh`, `docs/guardrails.md`; the
`docs/reference.md` line goes (a kit-command reference; it was never a user command); `AGENTS.md`'s G4 row is
proposed in the PR. Mentions of the old path in `.specs/features/` become `tests/org_check.py` (none is a resolvable
citation today; the edit keeps a grep honest). History stays: `CHANGELOG.md` entries, `docs/retro/`,
`docs/superpowers/`, and the byte-exact PR-body fixtures in `tests/pr_bodies/`. The new rule in `tests/org_check.py`
reads `kit/roles/*.md`, `kit/playbooks/*.md` and `kit/docs/*.md` by paragraph: a paragraph naming `orchestrator/` or
`tests/live/` must say "not installed". On upgrade, projects lose `.specs/kit/scripts/org_check.py` through the
MANIFEST compare.

### Task 7: orchestrator structure

Characterised first (spec-rules section 3): the unit tests land in their own commit on the unchanged code, then the
moves, which must pass them unchanged.

1. **Unit tests** ([REQ-V255-22]): `orchestrator/tests/gates_test.py` (ratchet, gatebox), `resume_test.py`,
   `review_test.py`, `route_test.py`, `platform_test.py`; each run by one `python3 -B` line at its section's head, as
   o8 runs `board_sky_test.py`. o20's 38 runs, o17's 47 and o7's refusal runs drop to one pass and one halt each,
   plus every case that needs a real process (kill, verify, push). A case that a `# guard:` line selects (18 today:
   o22 x5, o17 `O17_CASE=e` x4, `=j`, `=q`, o20 x3, o5 x3, o13 x1) is kept, or its guard is re-pointed to a selection
   that runs the unit case replacing it (the section's id alone runs the unit line at its head). `guards.py` re-runs a
   guard only when its own line changed, so a cut case would leave its guard hollow and no gate would say so.
2. **Loader** ([REQ-V255-23]): new `orchestrator/kitload.py` with `kit(name)`, the generalised `scan.load` (the sibling
   kit, by path, `sys.dont_write_bytecode`); `scan.py` uses it. Deleted copies: the task-line, `after:` and Status
   patterns and the item walker in `specter_run.py`, the Gates table parser in `gatebox.py`, and the fill markers in
   `record.py` and `story_pr.py`. Only parsers the kit already exposes with the same or stricter rules move. The review
   table parse stays in `review.py`: it halts `review-shape` on a repeated header, an unknown severity, a short row or
   a verdict row outside the table, while the kit's reading inline in `ready.py` turns a blocker with an empty cell into
   an advisory. Importing the laxer rule would loosen the factory's fail-closed review on the trust path. A
   `ValueError` from `gates.gate_rows` (a repeated or empty label, [REQ-V255-18]) becomes gatebox's refusal. `kit/scripts/spec_graph.py`'s comment that the
   kit cannot import the orchestrator's pattern becomes the reverse. The sibling kit is the specter clone's own
   `kit/`, never the sandbox's `.specs/kit/`: trusted code, as the copies were.
3. **Moves** ([REQ-V255-24]): `core.py` takes STATE, Journal, `run_role`, `_box_kill`, `_git`, SAFE, NOCONF,
   ENV_ALLOW, `child_env`, `die` and `load_config`; `specter_run.py` keeps the CLI, and its `sys.modules` hack and the
   in-function self-import go. `child_env(*extra, git=False)` adds NOCONF and the hooks and fsmonitor overrides when
   `git=True`; the PR lists each of the 12 sites with its old and new key set. Two bot rules, not one:
   `Platform.is_our_bot(user)` takes either shape (REST `type`/`login`, `gh` `is_bot`/`app/` login) and missing
   fields, and is True only for our bot; it serves `platform_gh.py` `_find`, `organize.py` `ours` and `approval`,
   `story_pr.py` `close` and `Resume.ours`. `Resume.human` keeps "not our bot and not any Bot-type actor": it calls
   `is_our_bot` and keeps its own `type == "Bot"` test, with both `# guard:` lines. One predicate for both would let a
   maintainer-listed Bot account of another login clear an escalation, or a human named like the bot pass as it. `load_config` validates `queue` and
   `organize.story_usd`; `board.write` takes the config (or None for the journal's own renders).
4. **Docs**: one README sentence and `task.py`'s docstring say what is true.

Every `path#symbol` citation in `.specs/` of a symbol this task moves follows it, including v260's citations of
`orchestrator/specter_run.py` (G4 fails otherwise). `specter_run.py`'s hygiene pin drops, or goes, once it is under
its 400-line budget.

## Review focus

Inputs the requirements imply that the named cases do not cover; each line names the test its task adds.

1. **Two complete marker blocks in AGENTS.md** (a merge that kept both): left alone with the broken line, never merged
   into one. Task 2, `tests/prop.py` property 2 draws it; 15c asserts the line.
2. **An upgrade killed between the two renames** (a `kit.bak-old-*` present, no `kit`): the next run restores, then upgrades.
   Task 2, 15c: plant that state and re-run.
3. **A lock folder that cannot be created or locked** (read-only `STATE`, a network home without `flock`): exit 2
   naming the error, never a run without the lock. Task 3, o17: `STATE/locks` as a file.
4. **A marker for HEAD's tree from an unrelated history** (a force-pushed branch rebuilt to the same tree on another
   base): the ancestor check runs the gates. Task 4, 34g.
5. **A `diff.noprefix` user running the hook path of the guards** (G6 lists guards on the host): the same guards as a
   default config. Task 1, 34d runs `guards.py --list` with the setting.

## What each step costs and saves

Working rule 25: every check says what it removes. Times are the report's measurements unless marked estimate.

| Step | Adds | Saves |
|---|---|---|
| Pinned diff format (1) | nothing at run time | a green guard gate that ran 0 guards on any machine with one of two git settings |
| Audit scope (1) | about 6 lines | every landing after an unrelated leftover stalling at exit 3 (#618 today) |
| Marker rule, atomic upgrade, uninstall (2) | one rename pair per upgrade | user text, a blocked `git commit`, a tuned playbook |
| Locks (3) | two `flock` calls per run | a false tripwire hunt; a duplicate paid run (a full task run, several USD) |
| Decoder default (3) | nothing | an escalation after the build and gates are paid, on every rerun |
| G6 shards (4) | 3 more processes in the gate container | about 9 of the 13 G6 minutes per gate run, per builder (estimate) |
| Green marker (4) | one file per green head | a 15 to 25 min re-run per push, or a habit of skipping the hook |
| Python 3.8 lane (4) | one image pull, once | users finding the next 3.8 break first (two shipped: `20bb24d`, `ed4ef01`) |
| Unit tests (7) | about 5 small files | 5 to 12 min per parser change; o17 and o20 alone about 80 s per G6 run |
| Moves (5, 7) | one review each | the second, hidden edit each kit grammar or env rule change needs today |

## Decisions

### Q1 How much of the audit does this story build?
The report (#620) has 10 must-fix and 10 should-fix findings, 19 smaller ones, and a "not to do now" list.
- a: Findings 1 to 4 only (data loss, false green) — the smallest story; the paid-run faults and the 15-minute gate stay.
- b: The 20 numbered findings in six tasks, the "not to do now" list and the 19 smaller ones left out (three of them excepted, in files the tasks already change: Choices made here) — every builder after it gets a 5-minute gate and no known paid-run fault.
- c: b plus the 19 smaller findings — v260 waits longer for findings that cost little today.
- recommended: b
- decided: b 2026-12-14 maintainer (#620, "ok go on")

## Choices made here

| Choice | Why |
|---|---|
| Three of the 19 smaller findings are in: the evidence remote ([REQ-V255-04]), the organizer's SIGTERM ([REQ-V255-13]), gate labels ([REQ-V255-18]) | The controller's brief asked for them: each sits in a file its task already changes (`handover.py`, `organize.py`, `gates.py`), so each costs a few lines and no extra review; the other 16 wait for the follow-up issue |
| Task 5 split into 5 (kit) and 7 (orchestrator) | One reviewer cannot judge a kit library and a 13-module orchestrator refactor in one diff; numbered 7 because task numbers are integers for the ready rule |
| Task 7 after 2, 3 and 4, not only 3 | It edits `config.sh` (task 4), `tests/prop.py`'s imports (task 2) and every orchestrator file task 3 touches |
| `tests/prop.py` property 3's two lines are a controller paste | Task 2 owns property 2 of the same file; the line keeps task 4's head green under the label check without an `after:` edge between two wave-1 tasks |
| The empty or repeated gate label in task 4, not task 1 | `gates.py` and `tests/gates_head_test.py` are task 4's files (the green marker); in task 1 they would overlap |
| G6 shards inside `orchestrator/selftest.sh` | The section list is there; the G6 row in `tests/gates.sh` stays untouched beside task 6's G4 edit |
| Marker keyed by tree plus merge base, under the git common dir | Shared by worktrees, gone with the clone, no write to the home folder; the hook needs no base argument |
| `PROP_SEED` from the tree, not the commit | The verdict must be a function of the marker's key |
| Organizer lock distinct from the sandbox lock | The organizer's own task children take the sandbox lock; one lock for both would refuse every child |
| Lock helper in `workspace.py` | `specter_run.py` is pinned at 448 lines and task 7 moves its library out anyway |
| Uninstall exits 1 on a failed delete | "Removed" printed for a file still there is the bug; a silent 0 repeats it |
| The story PR as task 8 | The story branch needs one, and the ready rule finds it as the highest task naming the story PR |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Eight tasks on one story branch, wave 1 in parallel** | Each fix reviewed alone; the line keeps moving | Shell and pin pastes serialised through the controller | Each task reverts alone; gate output per head | chosen |
| One PR per finding (20 PRs) | Smallest diffs | 20 bar runs and reviews; many touch the same file | Many small reverts | Review and gate cost per PR outweighs the gain |
| Fix only the must-fix ten now | Faster to v260 | Every builder keeps paying about 15 min per gate run and a re-run per push | Nothing new to watch | The speed findings pay for themselves within a story |

**Fit:** before v260 resumes, so its tasks run on the faster gates and the fixed bar. Verdict: must for 1 to 4, prio
for 5 to 8.

**Reversibility and future look:** two-way doors. Each task is one revert; the green marker can be ignored by deleting
`.git/specter/green/`. The unit tests of task 7 are the first step toward explicit station handoffs.

## Tests

- New Python: `tests/lib_test.py` (task 5); `orchestrator/tests/{gates,resume,review,route,platform,kit}_test.py`
  (task 7). Extended: `tests/merge_bar_test.py`, `tests/handover_test.py` (task 1); `tests/prop.py` (task 2);
  `tests/gates_head_test.py` (task 4).
- Shell, the controller's: G3 sections 3 and 34d (task 1), 6, 7, 15 and 15c (task 2), new 34g in place of 35 (task 4),
  37 (task 6), one line in 33b (task 5); G6 o5, o9, o17, o30, o32 and o33 and `orchestrator/fakes/latin1.sh` (task 3),
  o3 and the shard and timer lines (task 4), o1, o5, o7, o13, o17, o20 and o22 (task 7).
- Five files take controller-pasted blocks from two tasks, in parts far apart: `tests/sections/install.sh` (task 1
  section 3, task 4 deletes section 1), `tests/sections/quality.sh` (task 1 in 34d, task 4 replaces 35 with 34g),
  `tests/gates.sh` (task 4 near the top, task 6 the G4 row), `tests/sections/track.sh` (task 4 deletes lines 3 to 53,
  task 5 adds one line in 33b), `tests/prop.py` (task 2 builds property 2; task 4's two lines in property 3). The
  controller lands them one at a time.
- `tests/prop.py` runs only in G6 (Python 3.12) once section 35 goes, so the 3.8 lane never runs it, property 2 (the
  installer's markers) included. Accepted: G3's install sections exercise the same code on 3.8.

## Rollout / rollback

Projects get the kit changes on their next upgrade (task 8's CHANGELOG lists them). No config change, no new
dependency. Specter's own factory gets the orchestrator changes on merge. Rollback: revert the task PR; its shell and
pin pastes go with it.

## Spec and doc impact

`kit/playbooks/next-task.md`, `kit/playbooks/parallel.md` (task 1); `kit/roles/organizer.md`, `kit/roles/planner.md`,
`kit/playbooks/organize.md`, `kit/playbooks/final-pr.md`, `kit/playbooks/goal.md`, `kit/docs/review-loop.md`,
`docs/reference.md`, `docs/guardrails.md` (task 6; the maintainer runs `/writing-for-agents` on the cards);
`orchestrator/README.md` (task 7); `AGENTS.md` (the pre-push marker skip from task 4, the G4 row from task 6: the
maintainer's edit); `CHANGELOG.md` (task 8).
