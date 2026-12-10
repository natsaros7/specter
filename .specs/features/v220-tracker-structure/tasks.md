# v220 Tracker structure — Tasks

Deploy impact: kit. Projects get six issue templates, `issue_format.py` and new `track.py` commands on upgrade; nothing
checks their issues until they set `tracker.goal` in `spec-kit.json`. `merge_bar.py --skip-track` now runs the structure
check (it exits 0 when no tracker is configured). On specter, task 6 turns the check on.

## ▶ Resume here (2026-12-09)

- **Goal.** #492: every issue in one shape with a parent, a milestone, one type label and a pick-up prompt; filed by one
  command; checked at every landing, checkpoint and retro; bot issues exempt, untriaged issues listed.
- **How.** Story branch `story/tracker-structure/integration`; task branches `story/tracker-structure/task-<n>`. Tasks 1
  to 4 are planned trust-layer changes (design.md "Trust layer"): built by hand on deep, inspected deep. Task 6 is the
  controller's, after 1 to 5 land on `main`.
- **Gates.** Every task: `python3 tests/track_test.py` first, then `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc
  captured, output under `$TMPDIR`).

- [ ] 1 `issue_format.py` (parser, kind rule, bot and untriaged rules, findings, config defaults and validation, Next up derivation, label sets) and the six templates from design.md, test first in `tests/track_test.py` (no `gh`) — #493. **Trust layer.**
  Touches: `kit/scripts/issue_format.py`, `kit/templates/issues/*.md`, `tests/track_test.py`.
  Goal: the parser and rules exist as pure functions, and the templates pass their own check once filled
  Read: design.md Configuration, The section parser, The kind rule, The structure findings, Templates
  Do: write the cases red (REQ-V220-01 to 08, 10, the derivation of 15), then issue_format.py and the six files; no gh call
  Gate: `python3 tests/track_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-01] [REQ-V220-02] [REQ-V220-03] [REQ-V220-04] [REQ-V220-05] [REQ-V220-06] [REQ-V220-07] [REQ-V220-08] [REQ-V220-10] [REQ-V220-15]
- [ ] 2 The check in `track.py --audit`: the house import guard, `--specs`, `--goal`, `--no-board` (no `target()`, no gh call without config), the extra fields on the issue pages, `#N structure:` and `#N untriaged:` lines and the summary, and `--next-up` — #494. **Trust layer.**
  Touches: `kit/scripts/track.py`, `tests/track_test.py`.
  Goal: `track.py --audit` reports every structure finding deterministically, with or without a board
  Read: design.md The import guard, The structure findings, Queries and writes, Exit codes; v172 design.md Tests
  Do: extend the fake gh (title, body, authorAssociation, milestone, parent with repository, goal tree), cases red, then wire issue_format in
  Gate: `python3 tests/track_test.py` exits 0 (v172 cases unchanged), then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-05] [REQ-V220-07] [REQ-V220-08] [REQ-V220-09] [REQ-V220-11] [REQ-V220-12] [REQ-V220-15] [REQ-V220-18]
- [ ] 3 Filing and fixing through `track.py`: `file --kind` (body check, type label, milestone, parent link, board), `--batch` with `kind` and `milestone`, `edit N` (exit 2 on a bot issue), `order P N1 N2 ...` (N1 moved first), all with `--dry-run` — #495. **Trust layer.**
  Touches: `kit/scripts/track.py`, `tests/track_test.py`.
  Goal: one call files or rewrites an issue in the uniform shape, linked, milestoned, labelled and boarded
  Read: design.md CLI, Queries and writes, Exit codes; `track.py` `file_issues`
  Do: cases red (a bad body or a bot issue writes nothing; the order the fake holds after `order`), then the subcommands
  Gate: `python3 tests/track_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-07] [REQ-V220-13] [REQ-V220-14] [REQ-V220-18]
- [ ] 4 `merge_bar.py --skip-track` runs `track.py --audit --no-board`, `--specs` reaches track.py in the merge and the `--audit` mode, and `merge_bar_test.py` asserts no `__pycache__` under the kit's scripts folder — #496. **Trust layer.**
  Touches: `kit/scripts/merge_bar.py`, `tests/merge_bar_test.py`.
  Goal: a project without a board still gets the structure check at every landing, and the kit folder stays free of bytecode
  Read: design.md The import guard, Queries and writes (the merge_bar paragraph), Exit codes; `merge_bar.py` `track_findings`, `audit`, `audited`
  Do: cases red (a finding under `--skip-track` gives exit 3 after a merge; `--specs` in both modes; no `__pycache__`), then the change
  Gate: `python3 tests/merge_bar_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-11] [REQ-V220-12] [REQ-V220-18]
- [ ] 5 Playbooks, cards and docs: `new-feature.md` 4b and `goal.md` step 6 file with `track.py file --kind` (one task issue per `tasks.md` line); `track.py --audit` in `next-task.md` (plan-issue checkpoint), `retro.md` (every retro counts the findings) and `operations-manager.md` (owns the findings); `track.py order` and `--next-up` in `organize.md`; `gates-and-tools.md`; `kit/docs/pipeline.md`; the `- action:` line in `kit/docs/upgrading.md`; `CHANGELOG.md` — #497.
  Touches: those files only.
  Goal: an agent on any repo knows when to file, check and fix, from the docs it already reads
  Read: design.md Configuration (the action line); REQ-V220-16; the named files
  Do: extend each named file in place; add no new playbook or doc
  Gate: `sh tests/gates.sh --only G4` exits 0, then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-16] [REQ-V220-10]
- [ ] 6 Migration (the controller, after 1 to 5 are on `main`): audit with `--goal 343`, rewrite the non-conforming issues with `track.py edit` (bot issues left alone), file stories for the orphan clusters, order them with `track.py order`, rewrite #343 to the goal template, commit `"tracker": {"goal": 343}`, add the audit step to #76, #488 and the ledger — #498.
  Touches: GitHub issues of `natsaros7/specter` (through `track.py` only), `.specs/spec-kit.json`, `docs/retro/ledger.md`.
  Goal: specter's tracker passes the check, and every landing keeps it passing
  Read: the output of `track.py --audit --goal 343`; #343's roadmap; design.md Rollout
  Do: create the follow-up label; fix in batches by story (GitHub keeps each body's edit history); re-run the audit; set the config last
  Gate: `python3 kit/scripts/track.py --audit --repo natsaros7/specter` exits 0 (live, output linked on #492), then `sh tests/gates.sh --docker` exits 0 — [REQ-V220-17]
