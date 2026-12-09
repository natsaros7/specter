# v220 Tracker structure — Tasks

Deploy impact: kit. Projects get six issue templates, `issue_format.py` and new `track.py` commands on upgrade; nothing
checks their issues until they set `tracker.goal` in `spec-kit.json`. `merge_bar.py --skip-track` now runs the structure
check (it exits 0 when no tracker is configured). On specter, task 6 turns the check on.

## ▶ Resume here (2026-12-09)

- **Goal.** #492: every issue in one shape with a parent, a milestone, one type label and a pick-up prompt; filed by one
  command; checked at every landing, checkpoint and retro.
- **How.** Story branch `story/tracker-structure/integration`; task branches `story/tracker-structure/task-<n>`. Tasks 1
  to 4 are planned trust-layer changes (design.md "Trust layer"): built by hand on deep, inspected deep. Task 6 is the
  controller's, after 1 to 5 land on `main`.
- **Gates.** Every task: `python3 tests/track_test.py` first, then `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc
  captured, output under `$TMPDIR`).

- [ ] 1 `issue_format.py` (parser, kind rule, findings, config defaults and validation, Next up derivation) and the six
  templates from design.md, test first in `tests/track_test.py` (no `gh`) — #493. **Trust layer.**
  Touches: `kit/scripts/issue_format.py`, `kit/templates/issues/*.md`, `tests/track_test.py`.
  Goal: the parser and rules exist as pure functions and the templates pass their own check once filled.
  Read: design.md "Configuration", "The section parser", "The kind rule", "The structure findings", "Templates".
  Do: write the REQ-V220-01 to 06 and 08 cases red, then `issue_format.py` and the six files; no `gh` call.
  Gate: `python3 tests/track_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-01] [REQ-V220-02] [REQ-V220-03] [REQ-V220-04] [REQ-V220-06] [REQ-V220-08]
- [ ] 2 The check in `track.py --audit`: `--specs`, `--goal`, `--no-board`, the extra fields on the issue pages, the goal
  tree query, `#N structure:` lines and summary, the stale Next up finding, `--next-up`; sub-issues off honoured — #494.
  **Trust layer.** Touches: `kit/scripts/track.py`, `tests/track_test.py`.
  Goal: `track.py --audit` reports every structure finding deterministically, with or without a board.
  Read: design.md "The structure findings", "Queries and writes", "Exit codes"; v172 design.md "Tests".
  Do: extend the fake `gh` (body, milestone, parent, goal tree), cases red, then wire `issue_format` into the audit.
  Gate: `python3 tests/track_test.py` exits 0 (v172 cases unchanged), then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-05] [REQ-V220-07] [REQ-V220-09] [REQ-V220-10] [REQ-V220-13] [REQ-V220-16]
- [ ] 3 Filing and fixing through `track.py`: `file --kind` (body check, type label, milestone, parent link, board),
  `--batch` with `kind` and `milestone`, `edit N`, `order P N1 N2 ...`, all with `--dry-run` — #495. **Trust layer.**
  Touches: `kit/scripts/track.py`, `tests/track_test.py`.
  Goal: one call files or rewrites an issue in the uniform shape, linked, milestoned, labelled and boarded.
  Read: design.md "CLI", "Queries and writes", "Exit codes"; `track.py` `file_issues`.
  Do: cases red (a bad body creates nothing; the call log of a good file, edit, order), then the subcommands.
  Gate: `python3 tests/track_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-11] [REQ-V220-12] [REQ-V220-10] [REQ-V220-16]
- [ ] 4 `merge_bar.py --skip-track` runs `track.py --audit --no-board` and passes `--specs` on; `merge_bar_test.py` cases
  — #496. **Trust layer.** Touches: `kit/scripts/merge_bar.py`, `tests/merge_bar_test.py`.
  Goal: a project without a board still gets the structure check at every landing.
  Read: design.md "Exit codes"; `merge_bar.py` `track_findings` and `audit`.
  Do: case red (a structure finding under `--skip-track` gives exit 3 after a merge), then the two-line change.
  Gate: `python3 tests/merge_bar_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-09] [REQ-V220-16]
- [ ] 5 Playbooks, cards and docs: `new-feature.md` 4b and `goal.md` step 6 file with `track.py file --kind` (one task
  issue per `tasks.md` line); the audit step in `next-task.md` (plan-issue checkpoint), `retro.md` (every retro counts
  the findings) and `organize.md` (story order, Next up); `operations-manager.md` owns the findings; `gates-and-tools.md`;
  `kit/docs/pipeline.md`; the `- action:` line in `kit/docs/upgrading.md`; `CHANGELOG.md` — #497.
  Touches: those files only.
  Goal: an agent on any repo knows when to file, check and fix, from the docs it already reads.
  Read: design.md "Configuration" (the action line), [REQ-V220-14]; the named files.
  Do: extend each named file in place; add no new playbook or doc.
  Gate: `sh tests/gates.sh --only G4` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-14] [REQ-V220-08]
- [ ] 6 Migration (the controller, after 1 to 5 are on `main`): `track.py --audit --goal 343 --repo natsaros7/specter`;
  create the `follow-up` label; rewrite every non-conforming open issue with `track.py edit`; file new stories for the
  orphan clusters (the v110 quality pass, retro follow-ups, a maintenance story for loose bugs) with `track.py file
  --kind story`; order them with `track.py order 343 ...`; write #343's Next up from `--next-up`; commit
  `"tracker": {"goal": 343}` to `.specs/spec-kit.json`; add the audit step to #76's checkpoint, to #488's weekly loop and
  as a working rule in `docs/retro/ledger.md` — #498.
  Touches: GitHub issues of `natsaros7/specter` (through `track.py` only), `.specs/spec-kit.json`, `docs/retro/ledger.md`.
  Goal: specter's tracker passes the check, and every landing keeps it passing.
  Read: the audit's output; #343's roadmap; design.md "Rollout / rollback".
  Do: fix in batches by story, re-running the audit; set the config only when it is clean.
  Gate: `python3 kit/scripts/track.py --audit --repo natsaros7/specter` exits 0 (live; output linked on #492), then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-15]
