# v310 Factory on specter — Tasks

Deploy impact: kit and specter. Projects get one more guarded glob (`.specs/kit`) on upgrade. Specter gains a committed
`.specs/kit -> ../kit` link, `tests/gates.sh --docker` runs bare inside a container, and the factory's recipe and
driver live in `tests/live/factory/`. No installer change, no config key, no new gate row.

## ▶ Resume here (2026-12-20)

- **Goal.** #727 under v1 (#686): the factory runs on specter itself from one short recipe; `git grep -i` on the old
  mirror's name prints nothing; a G4 check keeps it so.
- **How.** Story branch `story/factory-on-specter/integration` from `main` (`ae6bc26` or later); task branches
  `story/factory-on-specter/task-<n>`. Every task touches the trust row or guarded paths: built by hand on deep, reviewed
  deep (autonomy.md Tiers). Serial: 1, 2, 3. v300 tasks 2 and 3 resume after the story PR merges.
- **Before the first live run (not a task here).** The maintainer installs the factory App on specter and copies the
  four rulesets; the recipe's §1 checks both.
- **Decisions.** Q1 to Q5 in design.md, decided 2026-12-20 by the planner on the maintainer's delegation (#686, #727).
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/factory-on-specter/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [ ] 1 **Specter installed in itself.** The `.specs/kit` link, guards on it and `kit/`, the box's docker rule, `--specs` — [REQ-V310-01]
  Goal: `specter_run.py plan` and `check_gates` pass on a plain clone of specter, the gate box can run specter's own rows,
  the assemble station's `ready.py` reads `.specs`, and a task that repoints the link or edits `kit/` trips the guard
  Read: design.md Installed in itself, Q1; `orchestrator/core.py#preconditions`; `orchestrator/gatebox.py#argv`;
  `kit/scripts/tiers.py#GUARDED`; `orchestrator/gatebox.py#refusal`; `orchestrator/prepare.py#check_gates`;
  `orchestrator/workspace.py#Workspace` (`guarded`); `orchestrator/assemble.py#pr`; section 36 in `tests/sections/` (the
  old section file); `tests/sections/tiers_label.sh`
  Do: red first: the new section 36 cases (the link, `plan` preconditions, the in-container G1 run) and the tiers case
  fail on today's tree, and so do the four G6 cases of design.md Tests. Then the link (`ln -s ../kit .specs/kit`, mode 120000 in `git ls-files -s`), `GUARDED`, the
  `tests/gates.sh` line with its comment, `gatebox.refusal` (a `docker` command word only, through `_segments`), the
  link-target guard in `Workspace.guarded`, `--specs .specs` on the assemble `ready.py` call, section 36 moved to `tests/sections/selfhost.sh` without the copy-building
  cases, `tests/selftest.sh` FILES. In the PR: `hygiene.py` and `spec_lint --cites` counts with and without the link
  (equal), the reserved-list items (link, `GUARDED`, gates.sh, `refusal`, the link-target guard, the assemble `--specs`). Trust and guarded: built by hand on deep; deep review
  Verify: `SELFTEST_ONLY="36 13b3" sh tests/selftest.sh` exits 0 (13b3: the guards cases); `sh tests/gates.sh
  --docker --only G1`, `--only G3` and `--only G6` exit 0 (G3 runs in the container, so section 36's in-container case runs); then the
  full gates through `gates.py --head`
- [ ] 2 **One recipe on specter.** Recipe and driver moved to tests/live/factory, mirror steps gone · after: 1 — [REQ-V310-02]
  Goal: the maintainer runs the factory on specter from `tests/live/factory/README.md` with a plain clone, and every live
  file names the new path
  Read: design.md The recipe on specter (the step table), Q2, Q3; the old recipe and `line.py`;
  `orchestrator/workspace.py#GUARD_EXTRA`; `docs/lifecycle.md` B02, B13, K70; `orchestrator/app-token.sh`
  Do: `git mv` the README and `line.py`; delete `sandbox.sh`; trim the recipe by the step table (rename, don't rewrite:
  only the rows marked gone or new change), placeholders `<repo>` = `natsaros7/specter`; then every live reference of
  design.md's list; regenerate `docs/overview/task-flow.html` with `python3 docs/design/docs_diagrams.py`. Guarded
  (`orchestrator/*`, `tests/live/*`) and kit: built by hand on deep; deep review
  Verify: `git grep -n -e "merge -s ours" -e "HEAD:main" tests/live/factory/README.md` prints nothing; `python3
  docs/design/docs_diagrams.py check`, `python3 kit/scripts/spec_lint.py --specs .specs --cites`, `python3 tests/org_check.py
  --root . --config orchestrator/config.example.json` and `python3 tests/docs_check.py` exit 0; `sh tests/gates.sh --docker
  --only G6` exits 0; then the full gates through `gates.py --head`
- [ ] 3 **History reworded; the name check; story PR.** Two folders renamed, 80 files reworded, G4 check · after: 2 — [REQ-V310-03] [REQ-V310-04]
  Goal: `git grep -i` on the old name prints nothing, every fact in the history still reads the same, and G4 fails if the
  name comes back
  Read: design.md History, The check, Q4, Q5; `git grep -il` output after task 2
  Do: red first: the name check in `tests/docs_check.py` (git's file list, `rglob` without `.git`, minus `.claude/`) fails
  on the tree, listing every remaining hit. Rewording covers every spec but v300 and v310 (v250 and v270 too), and bare
  scratch-copy numbers in each section it touches. Then the two
  `git mv`s and every reference to them; reword file by file by design.md's rules (no fact, number or specter id
  changes); CHANGELOG (the story; `GUARDED` under "Kit, installed on upgrade"). In the PR: `git diff -M --name-status`
  showing the two renames, the planted-word transcript (exit 1, the planted file and line named), and a note on each file where a mirror
  number was dropped. Then open the story PR to `main`, summary first, with the reserved-list items. Guarded (Done specs'
  `requirements.md` and `tasks.md`, `orchestrator/*`) and trust: built by hand on deep; deep review. The maintainer merges
  the story PR
  Verify: `git grep -il` on the old name prints nothing; `python3 tests/docs_check.py` exits 0; `python3
  kit/scripts/spec_lint.py --specs .specs` and `--cites` exit 0; `sh tests/gates.sh --docker` exits 0 at the story tip
  through `gates.py --head`
