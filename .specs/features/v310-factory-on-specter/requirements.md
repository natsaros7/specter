# v310 Factory on specter: the factory runs on specter itself, and the deleted mirror leaves no trace — Requirements

Status: Proposed 2026-12-20 (Q1 to Q5 decided by the planner on the maintainer's delegation, #686 and #727; see design.md Decisions)
Tracker: #727 (the factory runs on specter itself; no mirror reference left in the repo). Part of v1 (#686), before its
item 4 resumes: v300 (#401) tasks 2 and 3 run after this story, on the recipe it renames.
Story branch `story/factory-on-specter/integration`, cut from `main` at `ae6bc26` or later.
Size M: one symlink, one guard string, one line in `tests/gates.sh`, one recipe trimmed and moved, one check; the rest is
rewording in 83 files.

## In short

| | Today (`ae6bc26`) | After v310 |
|---|---|---|
| Where the factory runs | a scratch copy of specter with the kit installed by a script and pushed to a second GitHub repo (now deleted) | specter itself: a plain clone is the sandbox, `platform.repo` is specter, the factory App is installed on it |
| The kit at the base | `.specs/kit/` exists only in that scratch copy (specter keeps the kit in `kit/`) | `.specs/kit` is a committed relative link to `../kit`; a task that repoints it trips the guard |
| Gates in the gate box | rows rewritten without `--docker` in the copy | `tests/gates.sh --docker` runs bare when it is already inside a container |
| Recipe and driver | `tests/live/<old name>/` (README, `line.py`, `sandbox.sh`), sections for building the copy and porting each story | `tests/live/factory/` (README, `line.py`); task PRs merge into `orch/<feature>/integration` on specter; no port |
| History | 83 files name the deleted repo, link to it or use its name as a word | the same facts, "a scratch copy of specter", no link; two spec folders renamed |
| Drift | nothing stops the word coming back | `tests/docs_check.py` (G4) fails on it |

## Why

Read at `ae6bc26` (main, 2026-12-20).

- **The mirror is gone.** The maintainer deleted the scratch copy's GitHub repo on 2026-12-20 and decided (#727): every
  reference goes; history is reworded, not deleted, with no link and no repo name; the two spec folders named after it
  are renamed and their citations fixed. `git grep -il` on the mirror's short name matches 83 files, 309 lines.
- **Why there was a copy at all.** The factory reads the kit at the base worktree, under `.specs/kit/`
  (`orchestrator/core.py#preconditions` runs `.specs/kit/scripts/spec_lint.py`; `orchestrator/gatebox.py#argv`,
  `orchestrator/review.py`, `orchestrator/dispatch.py` and `orchestrator/workspace.py` read scripts and role cards there).
  Specter keeps its kit in `kit/` and is not installed in itself, so the old `sandbox.sh` cloned specter, installed the kit
  into the clone, stripped `--docker` from its Gates rows (inside the gate container there is no Docker: `tests/gates.sh`
  exits 2 with "no Docker") and committed that as the copy's `main`. Every story built there was then ported to specter
  as one PR (old recipe section 5, step 3).
- **A link is enough.** In a scratch clone at `ae6bc26` with `ln -s ../kit .specs/kit` committed, `spec_lint.py --specs
  .specs` (0 FAIL), `--cites` (0 FAIL of 865) and `hygiene.py` (202 files, as without it: `os.walk` does not follow the
  link) are unchanged, and `specter_run.py plan v300-run-report` gets past the kit check to the Status check: the base
  worktree of HEAD carries the link. The installer already refuses specter as a target (`kit/scripts/install.py#main`:
  "Target is the kit itself").
- **The link is a new trust path.** `kit/scripts/tiers.py#GUARDED` holds `.specs/kit/*`, which a diff that only repoints
  `.specs/kit` itself does not match; once a task branch merges, the next task's base would read the kit through it.
- **Live references to the old harness.** `orchestrator/workspace.py#GUARD_EXTRA` guards the driver by its old path; the
  organizer card and playbook (`kit/roles/organizer.md`, `kit/playbooks/organize.md`, installed in projects), the glossary,
  `docs/guardrails.md`, `docs/lifecycle.md` (steps B02, B13, check K70) and the generated `docs/overview/task-flow.html`
  name it; `orchestrator/tests/sections/taskloop.sh` (o32i) imports it; `tests/gates_head_test.py` lists it in its scope
  cases; `tests/selftest.sh` runs the copy's section 36.

## User story

As the maintainer, I want the factory to run on specter itself with one short recipe, and the repo to keep its history
without naming or linking a repo that no longer exists, so that the next runs build specter's own stories and a reader
never follows a dead reference.

## Requirements

Terms: **the old name** is the deleted mirror's short name (the word `git grep -i` looks for in #727's Done when).
**History** is `docs/evals/`, `docs/retro/`, `docs/superpowers/`, `CHANGELOG.md`, `tests/pr_bodies/` and every Done or
In-progress spec under `.specs/features/` other than v300 and v310. **Live** is everything else.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V310-01] | **Specter is installed in itself.** `.specs/kit` SHALL be a committed relative symlink to `../kit`. `kit/scripts/tiers.py#GUARDED` SHALL also hold `.specs/kit` (so a diff that repoints or replaces the link is guarded, in every project). `tests/gates.sh --docker` SHALL run as a bare run when `/.dockerenv` exists (already inside a container). The installer's refusal of specter as a target stays. | G3 section 36 (file renamed `tests/sections/selfhost.sh`): in a git copy of the tree, `.specs/kit` is a link whose target is `../kit`; `specter_run.py plan v090-orchestrator` prints `preconditions: ok`; `hygiene.py` exits 0 with the same file count as with the link removed; inside the container (when `/.dockerenv` exists) `sh tests/gates.sh --docker --only G1` exits 0. `tests/sections/tiers_label.sh` (13b3): a diff touching only `.specs/kit` is guarded. |
| [REQ-V310-02] | **One recipe and driver run the factory on specter.** `tests/live/factory/README.md` and `tests/live/factory/line.py` SHALL replace the old harness (`git mv`); `sandbox.sh` and its selftest section go. The recipe SHALL say: the sandbox is a plain clone of specter at `origin/main` (or the feature's `orch/<feature>/integration`); `platform.repo` is `natsaros7/specter` and the token comes from the factory App through `orchestrator/app-token.sh`; before the first run, check the App's installation and the four rulesets on specter; task PRs merge into `orch/<feature>/integration` at the bar; the story PR to `main` is the maintainer's. The copy-building, remote, `merge -s ours`, admin push, mirror-branch clearing and porting steps SHALL go. Every live reference SHALL name the new path. | `git grep -n -e "merge -s ours" -e "HEAD:main" tests/live/factory/README.md` prints nothing; `python3 docs/design/docs_diagrams.py check`, `python3 kit/scripts/spec_lint.py --specs .specs --cites`, `python3 tests/org_check.py --root . --config orchestrator/config.example.json` and `python3 tests/docs_check.py` exit 0; `sh tests/gates.sh --docker --only G6` exits 0 (o32i imports the moved driver); `sh tests/gates.sh --docker --only G3` exits 0. |
| [REQ-V310-03] | **History is reworded, not deleted.** The folders SHALL be renamed `v130-r3-run1` and `v241-box-image-step` (`git mv`), and every citation, link, branch name and feature name that names them SHALL follow. In history and in live comments, test strings and fixtures, the mirror SHALL become "a scratch copy of specter" (then "the scratch copy"); no link to it and no repo name remain; a mirror issue or PR number goes and its role stays ("the escalation issue", "the task PR"); a line citation into the moved recipe or driver becomes the new path with its section or symbol. Numbers, outcomes, dates and specter's own issue and PR numbers SHALL NOT change. | `git grep -i` on the old name prints nothing; `git diff -M --name-status origin/main` shows the two folders as renames (R); `spec_lint --specs .specs` and `--cites` exit 0; the reviewer reads `git diff --word-diff` of the history files and finds only mirror words changed; `sh tests/gates.sh --docker` exits 0. |
| [REQ-V310-04] | **It stays clean.** `tests/docs_check.py` SHALL fail, naming `path:line`, when any file of the tree outside `.git/` and `.claude/` holds the old name in any case; its own source SHALL not spell it whole. | `python3 tests/docs_check.py` exits 0; with the word planted in a scratch copy's `docs/x.md` it prints the planted file with line 1 and exits 1 (PR transcript); G4 exits 0. |

## Out of scope

- **The first factory run on specter.** It needs the App installation and the rulesets the maintainer is adding now; it
  is its own run, reported with v300's tool (#542 follows).
- **The factory's branch names.** Task PRs go into `orch/<feature>/integration`, the name the orchestrator writes
  (`orchestrator/prepare.py`); the session's hand-built stories keep `story/<slug>/integration`. Renaming either is an
  orchestrator change no one asked for.
- **Rewriting what history says.** Only the mirror's name, links and item numbers change; findings, numbers and verdicts
  stay as recorded.
- **The `tests/live/github/` sandbox** (`sandbox.sh` there builds the platform sandbox repo, a different thing). Only its
  paragraph about the old harness changes.
- **Running the factory on Windows clones of specter.** A clone with `core.symlinks=false` gets `.specs/kit` as a text
  file; the factory's preconditions fail there with a clear line.

## Open decisions

None. Q1 to Q5 in design.md were decided on the maintainer's delegation (#686, #727).
