# v330 Seamless upgrades — Tasks

Deploy impact: kit and specter. Projects get, on their next upgrade, a `.specs/kit/VERSION` that names the source
commit, the `pipeline.md` and `org_check.py` stubs, `.specs/kit/CONTRACT` and a `__pycache__/` line in `.specs/.gitignore`.
Specter's `VERSION` reads `0.15.0-dev`, G3 gains section 15r, and the factory stops at preflight on a kit contract
outside its window. No new config key, no new gate row, no new dependency.

## ▶ Resume here (2026-12-20)

- **Goal.** #738 under v1 (#686): `install.sh <repo>` moves a project from the last release, or from any commit of main,
  to HEAD with no manual step and its gates green, and the factory refuses a kit it can't drive and says how to fix it.
- **How.** Story branch `story/seamless-upgrades/integration` from `main` at `5ceae4d` or later; task branches
  `story/seamless-upgrades/task-<n>`. Every task touches the installer, `kit/scripts/*`, `tests/gates.sh` or
  `orchestrator/*`: built by hand on deep, reviewed deep (autonomy.md Tiers). Serial: 1, 2, 3, 4. 0.15.0 is cut after
  the story PR merges.
- **Decisions.** Q4 decided 2026-12-20 by the maintainer (#738: stubs for good, one list, a check); Q1 to Q3, Q5 and Q6
  by the planner on his delegation (#686).
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/seamless-upgrades/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [ ] 1 **The dev label and the source commit.** VERSION 0.15.0-dev, `+<commit>`, notes, release checks — [REQ-V330-01]
  Goal: a project's `.specs/kit/VERSION` says which commit it came from, an upgrade between two commits of main says
  so and shows the open block, and specter's own release checks accept a dev label
  Read: design.md The dev label, Q1, Q2; `kit/scripts/install.py#install`, `kit/scripts/install.py#vtuple`,
  `kit/scripts/install.py#notes`, `kit/scripts/install.py#recorded`; `tests/sections/upgrade.sh` (sections 15 and 15b);
  `tests/gates.sh` (the G4 row); `tests/readme_check.py` (C5); `docs/design/docs_diagrams.py#roadmap`
  Do: red first: the four label cases (in section 15b, labelled 15h) fail on today's tree. Then `vtuple` and `notes`,
  the `+<commit>` when `kit_home / ".git"` exists, the upgrade branch folded to pay for them (design.md: `install.py`
  at or under 732 lines, the line count before and after in the PR); section 15's 15d and 15j cases read the installed label;
  `VERSION` `0.15.0-dev`; the G4 row's dev skip and C5's; `python3 docs/design/docs_diagrams.py` for the roadmap; the
  release steps in `project-profile.md`, `SECURITY.md`, `docs/reference.md`; CHANGELOG under "Kit, installed on
  upgrade". In the PR: the fixture upgrade's first lines before (`kit 0.14.0 is current`) and after
  (`upgrade 0.14.0 -> 0.15.0-dev+<commit>`). Trust and guarded: built by hand on deep; deep review
  Verify: `SELFTEST_ONLY="15 15b 15c" sh tests/selftest.sh` exits 0; `sh tests/gates.sh --docker --only G1`,
  `--only G3` and `--only G4` exit 0; then the full gates through `gates.py --head`
- [ ] 2 **No manual step: stubs and the rule.** pipeline.md and org_check.py stubs, 15b check, .gitignore · after: 1 — [REQ-V330-02]
  Goal: a 0.14.0 project's links and gate rows into the kit keep working after the upgrade, and a release block can't
  ask for a manual step again
  Read: design.md No manual step, Q3, Q4; `kit/docs/upgrading.md`; `git show v0.14.0:kit/docs/pipeline.md` and
  `git show v0.14.0:kit/scripts/org_check.py`; `kit/scripts/install.py#upgrade_report`; `tests/sections/upgrade.sh` (15b)
  Do: red first: 15b with a planted `- action:` in the 0.15.0 block passes on today's tree (it must fail), and sections 2
  and 6 find no `__pycache__/` line. Then the upgrading.md header, its `## Stubs` section with the two `- stub:` lines,
  the 0.15.0 block, the two stubs with their `specter-stub` marker (the script names `tests/org_check.py` as not
  installed; the 0.15.0 block and the stub name v255's "The kit ships only what users can use" as amended), 15b's five
  checks, each proved by a planted red on a copy (a missing stub, an unlisted marked file, a missing target, a missing
  heading, an action line), the transcript in the PR, `__pycache__/` in the `ensure_line` call and the uninstall list, the
  closing line. CHANGELOG. Kit and installer: built by hand on deep; deep review
  Verify: `SELFTEST_ONLY="2 6 7 15b" sh tests/selftest.sh` exits 0 (2 and 6 hold the `.gitignore` rows); `python3 tests/org_check.py --root . --config orchestrator/config.example.json` exits 0;
  `sh tests/gates.sh --docker --only G3` and `--only G4` exit 0; then the full gates through `gates.py --head`
- [ ] 3 **Upgrade test from the last release.** Section 15r, the release tree streamed into the container · after: 2 — [REQ-V330-03]
  Goal: G3 installs the last tag into a fixture, edits it as a user would, upgrades it to HEAD and gates it, with no
  manual step and in under 10 s
  Read: design.md The real-release test, Q5; `tests/gates.sh` (the `--docker` clean and dirty paths);
  `orchestrator/gatebox.py#export`; `tests/sections/upgrade.sh` (15, 15c); `tests/lib.sh` (`sect`)
  Do: red first: 15r on a tree with tasks 1 and 2 reverted fails on the "is current" line and the broken
  `pipeline.md` link. Then the `--docker` stream (`git archive --prefix=.release/`, `tar -xif -`, the move to
  `/tmp/release`, `SPECTER_RELEASE_TREE`), 15r with its SKIP line and Q4's file check (no release kit file missing, each listed doc
  stub keeps its release `##` headings), `tests/sections.order`, `G3_WEIGHT`. Planted reds after the upgrade: one deleted
  kit file, one heading dropped from the stub, each FAILs naming it. In the PR: 15r's seconds in
  the G3 container, the G3 total before and after, and the url-shortener transcript of [REQ-V330-03] (a scratch clone;
  the checkout in `~/Developer` stays read-only). Guarded (`tests/gates.sh`): built by hand on deep; deep review
  Verify: `SELFTEST_ONLY=15r sh tests/selftest.sh` exits 0 on the host; `sh tests/gates.sh --docker --only G3` exits 0
  and prints no `SKIP 15r`; then the full gates through `gates.py --head`
- [ ] 4 **The kit contract at preflight.** kit/CONTRACT, the orchestrator's window, the surface list; story PR · after: 1 — [REQ-V330-04]
  Goal: the factory runs on a kit of the current or the previous contract, stops at preflight on any other with the
  command that fixes it, and the list of what it calls in the kit can't drift
  Read: design.md The kit contract (the surface table, which merge bar the driver runs), Q6;
  `orchestrator/gatebox.py#takes_scope`; `orchestrator/core.py#preconditions` and `orchestrator/core.py#_lint`;
  `orchestrator/kitload.py#kit`; `orchestrator/workspace.py#kit`; `tests/live/factory/line.py#main`;
  `kit/scripts/install.py#KIT_PARTS`
  Do: red first: the G6 cases of [REQ-V330-04] fail on today's tree, and the surface case names line.py's
  `kit/scripts/merge_bar.py`. Then `kit/CONTRACT`, `KIT_PARTS`, `CONTRACTS`, `contract`, `contract_fail` and
  `KIT_SURFACE` in `kitload.py` with the bump rule as its comment, `takes_scope`, the check in `_lint` (net 0 lines,
  `core.py` at or under 400), line.py's merge command and its o32i case, one line in the 0.15.0 block of `upgrading.md`, CHANGELOG. Then open the story PR to `main`, summary
  first, with the reserved-list items. Guarded (`orchestrator/*`) and installer: built by hand on deep; deep review. The
  maintainer merges the story PR
  Verify: `ORCH_SELFTEST_ONLY=o32 sh orchestrator/selftest.sh` exits 0; `sh tests/gates.sh --docker --only G6` and
  `--only G3` exit 0; `SELFTEST_ONLY=15r sh tests/selftest.sh` exits
  0 (the upgraded kit holds `CONTRACT`); then the full gates at the story tip through `gates.py --head`
