# v330 Seamless upgrades: a project takes a new kit with no manual step, and the factory refuses a kit it can't drive — Requirements

Status: Proposed 2026-12-20 (Q4 decided by the maintainer on 2026-12-20, #738; Q1 to Q3, Q5 and Q6 by the planner on his delegation, #686; see design.md Decisions)
Tracker: #738 (seamless kit upgrades), milestone v1 (#686). Builds on PR #739 (merged as `0f1cadd`; #736, the pre-commit hook on checkouts
without the kit) and lands before 0.15.0, which the maintainer cuts.
Story branch `story/seamless-upgrades/integration`, cut from `main` at `5ceae4d` or later (#739 and the v310 story PR #741 are merged).
Size M: a version label and how the installer reads it, two stubs, one rule with its check, one G3 section, one contract
file with its preflight check.

## In short

| | Today (`0f1cadd`) | After v330 |
|---|---|---|
| `VERSION` on main | `0.14.0`, 247 commits after the `v0.14.0` tag | `0.15.0-dev`; the release commit says `0.15.0`, the next commit `0.16.0-dev` |
| `.specs/kit/VERSION` in a project | the label only, so a main install and the tag look the same | the label plus `+<commit>` when installed from a git checkout (`0.15.0-dev+ae6bc26c0f1e`) |
| Upgrading a `v0.14.0` project with main's installer | "kit 0.14.0 is current: nothing to change" while 36 kit files change; no `upgrading.md` block shown | `upgrade 0.14.0 -> 0.15.0-dev+<commit>`, the file report and the 0.15.0 block |
| Manual steps | the 0.15.0 block asks the project to repoint links to the removed `pipeline.md` | from 0.15.0 on no block has a `- action:` line (G3 fails on one); a removed kit file stays as a stub |
| A project that linked `pipeline.md` | its own `spec_lint` FAILs after the upgrade | it passes: the stub is there |
| Upgrade test | fake releases built from the current kit (section 15) | also the real last tag, installed, edited, upgraded and gated (section 15r) |
| Factory against an older kit | runs until a missing script or flag halts a task mid-run | preflight checks `.specs/kit/CONTRACT`: the current and the previous contract run, anything else stops with the command that fixes it |

## Why

Read at `0f1cadd` (main, 2026-12-20, after #739), with a scratch fixture: `git archive v0.14.0` installed into a fresh git repo, a
feature that links `.specs/kit/docs/pipeline.md`, a Gates table of three rows (a file check, the project's lint, its
cites), one edited kit playbook; committed, then upgraded with main's `install.sh` (3 s on the host for the whole run).

- **The label hides what a project has.** `VERSION` on main still reads `0.14.0` (`git rev-list --count v0.14.0..HEAD`
  prints 247). The fixture's upgrade printed `kit 0.14.0 is current: nothing to change` and then changed 36 kit files, because
  `kit/scripts/install.py#install` prints the upgrade line and the report only when the two labels differ.
  `tests/live/github/README.md` already warns that the kit may change "even when it prints that the kit is current".
  url-shortener (the maintainer's public POC) was installed from main at `ae6bc26` and reads `0.14.0` too.
- **A `-dev` label is read as "not a release".** `kit/scripts/install.py#vtuple` parses digits and dots only, and
  `kit/scripts/install.py#notes` keeps a block when `old < v <= new`. Fed `0.15.0-dev`, it prints "not a release number:
  showing every release". The old label in a project is read from `.specs/kit/VERSION`, and the tag fallback in
  `kit/scripts/install.py#recorded` looks up `v<old>`. Since 0.13 every install also writes a MANIFEST, so the tag
  fallback matters only for older kits.
- **Three checks read `VERSION` as the shipped release.** `tests/gates.sh` (the G4 row) asks the deck and roadmap to name
  a VERSION that differs from the merge base's. `tests/readme_check.py` C5 wants every version in README to equal it.
  `docs/design/docs_diagrams.py#roadmap` prints `today (<VERSION>)`. A `-dev` bump trips all three.
- **The 0.15.0 block has a manual step, and the upgrade breaks the project's own lint.** `kit/docs/upgrading.md` 0.15.0
  says "point any link of yours to it at `.specs/kit/docs/review-loop.md`". After the upgrade the fixture's lint printed
  `FAIL broken link: features/f1/requirements.md -> ../../kit/docs/pipeline.md` (`kit/scripts/spec_lint.py#broken_links`
  checks a link's path, not its anchor). `git diff --name-status v0.14.0 HEAD -- kit/` lists two removals:
  `kit/docs/pipeline.md` and `kit/scripts/org_check.py`. The second moved to `tests/org_check.py` (specter's own check).
  `docs/reference.md` at `v0.14.0` listed it as a kit command, the 0.15.0 block doesn't mention it, and in a project
  it printed `org: ok (10 roles, 13 playbooks)` and exited 0.
- **Section 15 never upgrades a real release.** It fakes each old version by copying today's kit and dropping paths
  (`kh` in `tests/sections/upgrade.sh`). A kept file that behaves differently, such as a new lint FAIL, is never run
  against a project written for the old kit.
- **The last tag is not where G3 runs.** `tests/gates.sh --docker` streams `git archive HEAD` into the container, so
  there is no `.git` and no tags inside. The gate box's export (`orchestrator/gatebox.py#export`) fetches with
  `--no-tags --depth`. Only the host side can read the tag.
- **The factory calls the project's kit and checks one capability.** The orchestrator runs from specter's checkout but
  runs the base's `.specs/kit/scripts/*`: `spec_lint.py` (`orchestrator/core.py#_lint`, `orchestrator/passlist.py#bad_cites`,
  `orchestrator/spec_station.py#write`), `gates.py` (`orchestrator/gatebox.py#argv`, `orchestrator/gaterun.py#gates_host`),
  `ready.py` and `sort_diff.py` (`orchestrator/assemble.py#pr`), `tiers.py` (`orchestrator/review.py#tier`, and the
  module through `orchestrator/workspace.py#TIERS_CHILD`), `pr_body.py` (`orchestrator/publish.py#PR_BODY_CHILD`).
  It reads the role cards (`orchestrator/dispatch.py#card`) and two playbooks (`orchestrator/spec_station.py#write`),
  and prints `track.py` and `pr_body.py fill` commands (`orchestrator/operations.py#story_end`). The only fit check is
  `orchestrator/gatebox.py#takes_scope`, a text probe for `--scope` and `--scoped`: `v0.14.0`'s `gates.py` has no
  `--scope`, so a 0.14.0 kit runs every row. An older kit with a missing script halts a task mid-run (`... missing at base`).
- **The line driver runs a merge bar a project doesn't have** (read at `5ceae4d`, after #741). `tests/live/factory/line.py#main` builds its merge command
  from `<clone>/kit/scripts/merge_bar.py`, where `--clone` is a clone of `platform.repo`. On specter that path exists. An
  installed project has `.specs/kit/scripts/merge_bar.py` instead, so on url-shortener (#542) the first bar merge fails
  mid-run. The call sits outside `orchestrator/`, where no check would look for it.
- **Budgets.** `kit/scripts/install.py` is pinned at 732 lines (a pinned file may only shrink, G1). `orchestrator/core.py`
  is at 400, the `orchestrator/*.py` budget. Both are at their limit, so every line this story adds there must be paid
  for in the same file. `orchestrator/core.py` can't import `orchestrator/gatebox.py`, which imports `core`.
- **v255 took `org_check.py` out of the kit on purpose.** Its requirement "The kit ships only what users can use" (v255-recalibrate, number 21) moved it
  to `tests/`, and the 0.15.0 block was meant to note that. A stub at the old path amends that requirement.
- **#736's last papercut.** `.specs/.gitignore` holds `report.html` and `kit.bak-*/`, so a kit script run that writes
  `.specs/kit/scripts/__pycache__/` leaves the project's tree dirty. PR #739 fixed the hook and the dry-run line, not this.

## User story

As the maintainer, I want every project that runs specter to move to a new release, or to main between releases, with
one `install.sh <repo>` and no manual step, and I want the factory to refuse a kit it cannot drive, so that a release
never breaks a project and a run never dies halfway on an old kit.

## Requirements

Terms: **a dev label** is `X.Y.Z-dev`, the label `VERSION` carries on main between the `vW` release and `vX.Y.Z`.
**The source commit** is the 12-character commit of the specter checkout `install.sh` ran from. **The last release**
is `git describe --tags --abbrev=0 --match 'v[0-9]*' HEAD^`: the newest release before HEAD, also on a release commit.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V330-01] | **Between releases the label says so and names the commit.** `VERSION` on main SHALL read the next release with `-dev`. A release commit drops `-dev` and is tagged, and the next commit sets the next dev label. The installer SHALL write `.specs/kit/VERSION` as the label plus `+<source commit>` when the source root holds a `.git`, and the label alone otherwise. `notes` SHALL count a dev label as just below its release when it is the old version, and as equal to its release when it is the new one; a `+` part SHALL be ignored. The upgrade line and report SHALL print whenever the old and new labels differ. G4's release check and C5 SHALL skip a dev `VERSION`. `install.py` SHALL stay within its pin. | G3 section 15b, new cases labelled 15h. Old `0.14.0` to new `0.15.0-dev` prints the 0.15.0 block. Old `0.15.0-dev+aaa` to new `0.15.0-dev+bbb` prints `upgrade 0.15.0-dev+aaa ->` and the file report, not "is current". Old `0.15.0-dev+aaa` to new `0.15.0` prints the 0.15.0 block. A source with `.git` writes `+` and `git rev-parse --short=12 HEAD`; the tarball source of 15c writes the label alone. `sh tests/gates.sh --docker --only G4` exits 0 with `VERSION` `0.15.0-dev` and a base of `0.14.0`. G1 exits 0 (the pin). |
| [REQ-V330-02] | **No manual step from 0.15.0 on.** A `## <version>` block of `kit/docs/upgrading.md` for 0.15.0 or later SHALL hold no `- action:` line. A file a release ships in the kit SHALL stay in later kits (Q4, the maintainer's decision): a removed or moved one becomes a stub at its old path that points at its replacement, and a stub for a doc keeps each old `##` heading. One machine-read list SHALL name every stub: `- stub: <kit path> -> <kit path>[#<heading>]` lines under `## Stubs` in `kit/docs/upgrading.md`, paths relative to the kit, so the target resolves in a project too. A stub file SHALL carry the marker `specter-stub` in its first two lines. G3 15b SHALL fail when a listed stub is missing or unmarked, when a marked kit file is not listed, when a target is missing, or when a target `#<heading>` is not a heading of its target. `org_check.py`'s target is `docs/upgrading.md#0.15.0`, the block that says where the check went; its stub also names `tests/org_check.py` (not installed). `kit/docs/pipeline.md` and `kit/scripts/org_check.py` come back as stubs. The script prints that the check is specter's own and exits 0, which amends v255's "The kit ships only what users can use" for that one path. The 0.15.0 block SHALL say so. `.specs/.gitignore` SHALL also hold `__pycache__/`, added on install and dropped on uninstall like its other two lines. The closing line SHALL ask the user to walk action lines only when the report printed some. Blocks for 0.14.0 and older stay as written. | G3 15b: a copy of `upgrading.md` with `- action: x` planted in its 0.15.0 block FAILs, naming 0.15.0; the shipped file passes. 15b, with a planted red for each: a `- stub:` line for a missing file, an unlisted marked file, a missing target, and a target heading that doesn't exist each FAIL, naming the line or file. G3 sections 2 and 6: `.specs/.gitignore` holds `__pycache__/` after an install and none of the three lines after `--uninstall`. Section 15r covers the stubs ([REQ-V330-03]). |
| [REQ-V330-03] | **The last release upgrades to HEAD with no manual step.** G3 section 15r SHALL install the last release into a git fixture and make the edits a user makes: a Gates table whose rows run the project's lint and cites, a feature that links `.specs/kit/docs/pipeline.md`, one `spec-kit.json` key set, and one kit playbook edited. It commits, asserts the fixture's gates pass, then upgrades with HEAD's `install.sh`. After the upgrade: exit 0, no `action needed` line, every file the user wrote keeps its bytes, the edited playbook is in the backup, `gates.py` exits 0, a commit passes through the hook, `git status --porcelain` is empty after the gate run, and no file of the release's kit (but `install.py`) is missing from the upgraded kit, and each listed doc stub keeps every `##` heading its release file had (Q4's check: a removed file must come back as a listed stub). The release tree comes from `SPECTER_RELEASE_TREE`, which `tests/gates.sh --docker` sets by streaming `git archive <last release>` beside HEAD when G3 runs, or from `git archive` when the checkout has the tag. With neither, the section prints `SKIP 15r: no release tag in this checkout` and passes. The section SHALL stay under 10 s in the G3 container. | Red first: `SELFTEST_ONLY=15r sh tests/selftest.sh` on the host fails on today's tree ("is current" and the broken link). Planted reds, after the upgrade: deleting a kit file the release had, or a `##` heading from the upgraded `docs/pipeline.md` stub, makes the file check FAIL, naming it. Green: it exits 0, and `sh tests/gates.sh --docker --only G3` exits 0 without a `SKIP 15r` line, its 15r seconds in the PR. The PR transcript upgrades a scratch clone of url-shortener's `docs/specter-setup` with the story tip's installer: no `action needed`, its `spec_lint` and `--cites` exit 0, and `git status` lists only kit-owned paths. |
| [REQ-V330-04] | **The factory drives only a kit contract it knows.** `kit/CONTRACT` SHALL hold one integer, `2` in this story, installed with the kit. `orchestrator/kitload.py` SHALL hold `CONTRACTS = (1, 2)` and `contract(base)`, the base kit's integer. Without the file it is `1` when the base kit's `VERSION` is 0.14.0 or later, else `0`; an unreadable file is `0`. `core.preconditions` SHALL fail below the window with `kit contract <n> at HEAD; this orchestrator drives 1 and 2: upgrade the kit: sh <specter>/install.sh <repo>`, and above it with `... is newer than this orchestrator: update specter's checkout`. `takes_scope(base)` SHALL be `contract(base) >= 2`. `KIT_SURFACE` in `kitload.py` SHALL list every base-kit path that the orchestrator or the line driver runs, reads or prints. The line driver SHALL run the project's `.specs/kit/scripts/merge_bar.py` from its clone. `orchestrator/core.py` stays within its budget. | G6: `preconditions` passes on a base with `CONTRACT` 2 and on one with no file and `VERSION` `0.14.0`, where `takes_scope` is False. It fails with the install command on `VERSION` `0.13.0` and no file, with "update specter's checkout" on `CONTRACT` 3, and fails on `CONTRACT` `x`. A case fails when `orchestrator/*.py` or `tests/live/factory/line.py` names a `.specs/kit/` file path, a `self.kit(` script or a child `import` that `KIT_SURFACE` lacks. Bare folders such as `.specs/kit/scripts` are not names. Section o32 (its o32i case) shows the driver's merge command on `.specs/kit/scripts/merge_bar.py`. A case fails when `CONTRACTS[-1]` differs from the sibling `kit/CONTRACT`. G1 exits 0 (the budget). |

## Out of scope

- **The factory upgrading projects itself** (#738 item 5): a chore card that runs `install.sh` on a project and opens
  the PR. Later, once this story makes the upgrade a no-step command.
- **Converting old blocks.** The `- action:` lines of 0.14.0 and older stay: most are judgement calls ("re-read
  review-loop step 5") with no migration, and a project that old is outside the factory's window anyway.
- **Cutting 0.15.0.** The maintainer sets `VERSION` to `0.15.0`, tags it and opens the next dev label.
- **Dirty sources.** A checkout with uncommitted kit edits installs as its commit; the MANIFEST still records every
  installed file's bytes.
- **The factory's own run config.** The operator's file, not the project's. A changed required key there stops at
  `load_config` with exit 2, at start rather than mid-run.
- **A podman gate box.** The release tree is streamed by `tests/gates.sh --docker` only; the factory's gate box gets
  the `SKIP 15r` line, and the story-level gates run the section.

## Open decisions

None. Q4 was decided by the maintainer (#738, 2026-12-20); Q1 to Q3, Q5 and Q6 on his delegation (#686).
