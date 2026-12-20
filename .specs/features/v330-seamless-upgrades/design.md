# v330 Seamless upgrades — Design

Four moves. **Label the commits between releases**: main reads `X.Y.Z-dev`, the installer adds the source commit, and
`notes` reads both. **Keep old paths working**: no new manual step, a removed kit file stays as a stub, and G3 checks
both. **Test from a real release**: section 15r installs the last tag, edits it as a user would and upgrades it to HEAD.
**Version the factory's view of the kit**: `kit/CONTRACT`, a window of two in the orchestrator, checked at preflight.

Trust: task 1 touches `kit/scripts/install.py` (the installer), `tests/gates.sh`, `tests/*` and `VERSION`; task 2
touches `kit/docs/`, `kit/scripts/` (installed in projects) and the installer; task 3 touches `tests/gates.sh` and
`tests/sections/`; task 4 touches `orchestrator/*`, `tests/live/factory/line.py` (guarded by `orchestrator/workspace.py#GUARD_EXTRA`), `kit/CONTRACT`
and the installer's `KIT_PARTS`. Each is on the trust
row or a guarded path: **built by hand on deep, reviewed deep** (autonomy.md Tiers). Reserved-list items for the
maintainer's story-PR merge: the dev label and its release steps, the `+<commit>` in `.specs/kit/VERSION`, the
no-action and stub rule, the release tree streamed by `tests/gates.sh`, `kit/CONTRACT` and the preflight halt.

## Depends on (by name, not re-specified)

| From | What this story uses | Used by |
|---|---|---|
| PR #739 (#736, merged as `0f1cadd`) | The hook that skips a checkout without the kit; `ensure_line` writing several lines at once | tasks 1 to 3 |
| v310 (#727, PR #741) | `tests/gates.sh --docker` runs bare inside a container; the assemble `ready.py` call passes `--specs` | tasks 3, 4 |
| `kit/scripts/install.py#install` | Replaces the kit whole, backs up edited files, writes MANIFEST and VERSION | tasks 1, 2, 4 |
| `kit/scripts/install.py#notes` | Picks the `upgrading.md` blocks between two labels | task 1 |
| `kit/scripts/install.py#upgrade_report` | The file report, keys and action lines | tasks 1, 2 |
| `kit/scripts/install.py#KIT_PARTS` | What the installer copies; gains `CONTRACT` | task 4 |
| `kit/scripts/spec_lint.py#broken_links` | Checks a link's path, not its anchor: a stub at the path is enough | task 2 |
| `orchestrator/core.py#preconditions` | The preflight that `plan`, `prepare` and `organize` run at HEAD | task 4 |
| `orchestrator/gatebox.py#takes_scope` | The one fit probe today; becomes a contract read | task 4 |
| `tests/live/factory/line.py#main` | The line driver's merge command, today `<clone>/kit/scripts/merge_bar.py` | task 4 |
| `orchestrator/gatebox.py#export` | Shallow, no tags: the gate box has no release tree | task 3 |

## Approach

| Piece | Where | REQs |
|---|---|---|
| The dev label | `VERSION`, `kit/scripts/install.py` (`install`, `vtuple`, `notes`), `tests/gates.sh` (G4 row), `tests/readme_check.py` C5, `docs/overview/roadmap.svg`, release steps | [REQ-V330-01] |
| No manual step | `kit/docs/upgrading.md`, two stubs, `.specs/.gitignore`, G3 15b | [REQ-V330-02] |
| The real-release test | `tests/sections/upgrade.sh` (15r), `tests/sections.order`, `tests/gates.sh` (`--docker` stream) | [REQ-V330-03] |
| The kit contract | `kit/CONTRACT`, `orchestrator/kitload.py`, `orchestrator/gatebox.py`, `orchestrator/core.py`, `tests/live/factory/line.py`, G6 | [REQ-V330-04] |

### The dev label ([REQ-V330-01], Q1, Q2)

- `VERSION` becomes `0.15.0-dev`. The release steps in `.specs/steering/project-profile.md` (Branching row) become: a
  release closes its CHANGELOG section, sets `VERSION` from `X.Y.Z-dev` to `X.Y.Z`, refreshes `docs/overview/` and gets
  the tag; the next commit on main sets the next minor's dev label. `SECURITY.md` names the newest tag, not `VERSION`.
  `docs/reference.md` says what a `+<commit>` label means. `docs/overview/roadmap.svg` is regenerated
  (`today (0.15.0-dev)`).
- `kit/scripts/install.py#install`: `version` gains `"+" + <git rev-parse --short=12 HEAD in kit_home>` when
  `kit_home / ".git"` exists (a clone has a directory, a worktree a file). The `.git` test keeps a tarball unpacked
  inside some other repo from taking that repo's commit. The label lands in `.specs/kit/VERSION`, in the
  `upgrade A -> B` line, in a fresh `spec-kit.json`'s `kit_version` and in the backup folder's name (`kit.bak-<old>`,
  already matched by `kit.bak-*/`). The upgrade branch already compares the whole labels, so a new commit with the same
  label prints the upgrade line and report.
- `vtuple` reads `X.Y.Z`, `X.Y.Z-dev` and either with a `+...` part. It returns the numbers and a rank: `-1` for dev,
  `0` for a release. `notes` keeps a block `v` when `old < v`, comparing ranks, and when `v <= new`, where a dev new
  label counts as its release. So an old `0.15.0-dev+a` sees the 0.15.0 block again. That is safe: from 0.15.0 on a block
  carries no action ([REQ-V330-02]) and keys print only when missing from `spec-kit.json`. A new `0.15.0-dev` sees the
  open 0.15.0 block. Anything else still reads as "not a release number". `recorded`'s tag fallback is unchanged: since
  0.13 a MANIFEST exists.
- `install.py` stays at or under 732 lines, and the pin is never raised. The story's additions: the commit suffix (+1,
  task 1), the dev rank in `notes`'s `lo, hi` line (+1, task 1; `vtuple` stays two lines), the closing line (0, task 2),
  `__pycache__/` (0: an element in the `ensure_line` call and the `drop_line` tuple), `CONTRACT` (0: a `KIT_PARTS`
  element). They are paid for in task 1, in `install`'s upgrade branch. Its six lines become three: one
  `for line in (<upgrade line> + report if old_version != version else <is-current line>): say(c, line, True)` over two
  lines, under the `if`. That nets -1. If that line would pass 160 characters, the builder pays elsewhere in the file
  and says where in the PR.
- `tests/gates.sh` G4 row: the release check also passes when `VERSION` ends in `-dev` (`[ "${v%-dev}" != "$v" ]`).
  `tests/readme_check.py` C5 records PASS "dev label: checked at the release" for a dev `VERSION`.
- Tests that read the installed label as the source's: section 15's 15d case (`kit.bak-$NEWV`) and 15j case (`cmp VERSION`) read the label
  the install wrote (the fake `$KH` is a git repo, so its label carries `+<commit>`).

### No manual step ([REQ-V330-02], Q3, Q4)

- `kit/docs/upgrading.md`, top: "`- action:` something you do, once. From 0.15.0 on a release has none: the installer
  does it, or the old path keeps working." The 0.15.0 block loses its action and says: `.specs/kit/docs/pipeline.md`
  is now a pointer to `review-loop.md`, so links to it keep working; `scripts/org_check.py` is a stub, because the
  org check is specter's own; the `.specs/.gitignore` gains `__pycache__/`.
- `kit/docs/pipeline.md`: `<!-- specter-stub -->`, its title, one line that links `review-loop.md`, section "The stages of a change", then each
  old `##` heading (`When the human enters`, `The PR blocks`, `The queue is the host's`) with one line pointing to its
  new place. About 12 lines.
- `kit/scripts/org_check.py`: `# specter-stub` on line 2 (after the shebang), a docstring and `print("org: specter checks its own org before each release; nothing to
  check in a project")`, exit 0, as it exited in a project at 0.14.0. A specter-only path it names
  says "not installed" (`tests/org_check.py`'s rule).
- `.specs/.gitignore`: `__pycache__/` joins `report.html` and `kit.bak-*/` in the one `ensure_line` call (#739) and in
  the uninstall's `drop_line` list.
- The closing `Done.` line says "Walk the action lines above and any backup" only when the report printed `action
  needed`; otherwise "Check any .specs/kit.bak-*/ backup".
- The one list (#738, Q4): `## Stubs` in `kit/docs/upgrading.md`, before the first version block, holds one
  machine-read line per stub, a third line form beside `- action:` and `- key:`:
  `- stub: docs/pipeline.md -> docs/review-loop.md#The stages of a change` and
  `- stub: scripts/org_check.py -> docs/upgrading.md#0.15.0`. Paths are relative to the kit (`kit/` here,
  `.specs/kit/` in a project), so every target resolves where the stub is installed. A `#<heading>` is the exact text of
  a `##` or `###` line in the target. The org check's real home, `tests/org_check.py`, is outside the kit, so its stub
  points at the 0.15.0 block that says where it went, and names `tests/org_check.py` as not installed. `notes` skips the
  section, because `Stubs` is not a version, and it reads only `- action:` and `- key:` lines. `install.py` doesn't
  change: the check lives in G3.
- The stub script amends v255's "The kit ships only what users can use" (`.specs/features/v255-recalibrate/requirements.md`). v255 moved the org check to `tests/` because projects can't use it. The stub keeps
  that true (it checks nothing) and keeps a gate row or link that named the old path working.
- G3 15b, in its Python block, reading `$KIT/kit`: (1) a block whose version is 0.15.0 or later holds `^- action:`;
  (2) a `- stub:` path is missing or lacks `specter-stub` in its first two lines; (3) a kit file with that marker has no
  `- stub:` line; (4) a target path is missing; (5) a target `#<heading>` is not a heading of the target. Each FAIL names
  the line or file. The check is a function over a kit folder, so each planted red runs it on a copy with one change.
- 15r holds the other half (task 3), because only it has the release tree: every file of the release's kit (but
  `install.py`) exists in the upgraded kit, and every `##` heading of a release doc that is now a listed stub is a
  heading of the stub. A file removed from the kit without a stub fails there, and once it is back as a stub, (2) and
  (3) make it listed. Together the two halves make "every file removed since the last release is listed".

### The real-release test ([REQ-V330-03], Q5)

- `tests/gates.sh --docker`, clean-tree path, when G3 is in the run: `rel=$(git -C "$here" describe --tags --abbrev=0
  --match 'v[0-9]*' HEAD^)`; `feed` sends `git archive HEAD` and then `git archive --prefix=.release/ "$rel"`. The
  container unpacks with `tar -xif -` (GNU tar reads past the first archive's end), moves `.release` to `/tmp/release`
  before any gate runs, and exports `SPECTER_RELEASE_TREE=/tmp/release`. The dirty-tree path sends nothing extra and
  15r skips there: a hand run. The pre-push hook refuses a dirty tree and `gates.py --head` gates a clean copy, so the run
  of record has the tree.
- Section 15r (`tests/sections/upgrade.sh`, after 15c in `tests/sections.order`): the release tree from
  `SPECTER_RELEASE_TREE`, else `git -C "$KIT" archive` of the last release when `$KIT/.git` exists and the tag resolves,
  else the SKIP line. The fixture: `git init`, `.claude/`, install with `--agents=claude`. Then it writes
  `spec-rules.md` from the release's template with three rows (`test -f hello.txt`, the lint, `--cites`), a feature
  `f1` whose requirements link `../../kit/docs/pipeline.md`, `hello.txt`, `"unresolved_req": "off"`, and an edit to
  `.specs/kit/playbooks/setup.md`. It commits, and the release's `gates.py` must exit 0 first, so a later failure is the
  upgrade's. Then HEAD's `install.sh`, and the asserts of [REQ-V330-03]. Every Python call runs with
  `PYTHONDONTWRITEBYTECODE` unset, so a stray `__pycache__` shows in `git status`.
- Cost: on the host the run took 3 s (two installs, two gate runs of three rows). The section prints its seconds through
  `sect`; the PR quotes the G3 container's number, and over 10 s fails the task.

### The kit contract ([REQ-V330-04], Q6)

The surface, every base-kit path the orchestrator runs, reads or prints at `0f1cadd`:

| Kit path at the base | Caller | Flags or API |
|---|---|---|
| `scripts/spec_lint.py` | `orchestrator/core.py#_lint`, `orchestrator/passlist.py#bad_cites`, `orchestrator/spec_station.py#write` | `--specs`; `--cites --json` (its JSON); a file argument |
| `scripts/gates.py` | `orchestrator/gatebox.py#argv`, `orchestrator/gaterun.py#gates_host` | `--specs --file`, `--scope` from contract 2 |
| `scripts/ready.py` | `orchestrator/assemble.py#pr` | `--range --pr`, `--scoped` from contract 2, `--specs` (v310) |
| `scripts/sort_diff.py` | `orchestrator/assemble.py#pr` | `--specs --range` |
| `scripts/tiers.py` | `orchestrator/review.py#tier`, `orchestrator/workspace.py#TIERS_CHILD` | `--specs --range [--json]`; `guarded_globs(text, rel)`, `hit(path, globs)` |
| `scripts/pr_body.py` | `orchestrator/publish.py#PR_BODY_CHILD`, `orchestrator/operations.py#story_end` | `check(body, head)` returning a list of strings; `fill --pr --repo` (printed) |
| `scripts/track.py` | `orchestrator/operations.py#story_end` | `--status --repo` (printed) |
| `roles/<role>.md` | `orchestrator/dispatch.py#card` | the card text; retired names as fallback |
| `playbooks/goal.md`, `playbooks/new-feature.md` | `orchestrator/spec_station.py#write` | the playbook text |
| `scripts/merge_bar.py` | `tests/live/factory/line.py#main` (from this story) | `<pr> --repo` with `--config FILE` or `--skip-track`; `--audit`; exit 3 means the audit failed |
| `CONTRACT`, `VERSION` | `contract(base)` in `orchestrator/kitload.py` (from this story) | an integer; the label |

`orchestrator/kitload.py#kit` and `orchestrator/scan.py` load the sibling kit beside the orchestrator, not the base's,
and `orchestrator/operations.py#TRACK` runs the sibling `track.py`: all three are outside the contract.

**Which merge bar the driver runs.** It runs the project's `.specs/kit/scripts/merge_bar.py` from the `--clone` (a clean
clone at `origin/main`, so its kit is the trusted one). The alternative was the driver's own specter copy. The project's
copy wins because `merge_bar.py` imports `pr_body` and `_lib` beside it, and its bar must read a PR body as that project's
`ready.py` and `pr_body.py` write it. A newer copy from specter could refuse a body the project's older kit wrote, which is
the skew this story removes. `v0.14.0`'s `merge_bar.py` has the same usage, so the call is in contract 1. On specter,
`.specs/kit` links to `../kit` (v310), so the same path works there.

- `kit/CONTRACT`: `2\n`. Contract 1 is `v0.14.0`'s surface (no `--scope`), contract 2 today's. `KIT_PARTS` gains
  `"CONTRACT"` (one tuple element), so it is copied, listed in MANIFEST and removed on uninstall with the kit.
- `orchestrator/kitload.py` (core and gatebox both import it; core can't import gatebox): `CONTRACTS = (1, 2)`;
  `contract(base)` reads `<base>/.specs/kit/CONTRACT` (an int, else
  0), or without it the base's `.specs/kit/VERSION` (`1` when its leading `X.Y.Z` is 0.14.0 or later, else 0).
  `orchestrator/gatebox.py#takes_scope` returns `contract(base) >= 2`, so the text probe goes. `KIT_SURFACE`, a tuple of the paths above,
  carries the bump rule as its comment: a kit change that removes a path in it, or changes a flag, an output shape or a
  function it lists, bumps `kit/CONTRACT`; the orchestrator keeps the previous contract working, and moves its window
  only in a release whose upgrading block says so.
- `orchestrator/core.py#_lint`: after the worktree exists, a contract outside `CONTRACTS` returns the fail line before
  spec_lint runs. The install command names specter's own `install.sh` (`Path(__file__).resolve().parents[1]`) and the
  repo. `core.py` stays at 400 lines or fewer, net 0. The import becomes `from kitload import contract_fail, kit`.
  `contract_fail(base, repo)` (in `kitload.py`) returns the fail line or None. The three lines that check
  `spec_lint.py` (`script = ...`, `if not script.is_file():`, `return [...]`) become three that check both:
  `script, why = ..., contract_fail(base, repo)`, `if why or not script.is_file():`, `return [why or <the old line>]`.
- `tests/live/factory/line.py#main`: `merge` runs `a.clone.resolve() / ".specs/kit/scripts/merge_bar.py"`.
- Between task 1 and task 4, specter's own kit reads `0.15.0-dev` with no `CONTRACT`. It counts as contract 1, so its
  rounds run every gate row (no `--scope`). That is harmless, since every task here is built by hand.
- G6 cases: the five `preconditions` cases of [REQ-V330-04] on fixture repos. The surface case greps `orchestrator/*.py`
  and `tests/live/factory/line.py` for `.specs/kit/<file>`, a path ending in a file name (`\.specs/kit/[\w/{}.-]+\.(py|md)`
  or `CONTRACT`/`VERSION`, so bare folders like `.specs/kit/scripts` and `.specs/kit` are not names); for
  `self.kit("<script>"`; and for `import <name>` inside a `*_CHILD` string. It fails on a name `KIT_SURFACE` lacks; an
  f-string part such as `roles/{role}.md` is listed as written. The equality case reads the sibling `kit/CONTRACT`. Section o32's o32i case
  (`orchestrator/tests/sections/taskloop.sh`) asserts the driver's merge command.

## Decisions

### Q1 How does a project know which kit it has between releases?
- a: `VERSION` on main reads `X.Y.Z-dev`, and the installer appends `+<12-char commit>` from a git source — honest in a zip of main too; three release checks learn to skip a dev label; one release step more (open the next dev label).
- b: `VERSION` stays the last release, and the installer writes `git describe` (`0.14.0-247-g0f1cadd`) — no release step; a zip or tarball of main still reads `0.14.0`.
- c: A separate `.specs/kit/SOURCE` file with the commit — `VERSION` untouched; two files to read, and the upgrade line still says "is current" unless it reads both.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686; #738 names this fix)

### Q2 Which `upgrading.md` blocks does a dev install see?
- a: A dev old label counts as just below its release, a dev new label as its release — the open block shows on both sides; a repeat is safe, since new blocks carry no action and keys print only when missing.
- b: Track per commit, blocks keyed by the commit that added them — exact; a second index to keep in the doc.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q3 How is "no manual step" enforced?
- a: From 0.15.0 on a block holds no `- action:` line, G3 15b fails on one, and blocks for 0.14.0 and older stay as written — one regex; the fix for each change is the author's (stub, a reader that accepts the old form, or installer code).
- b: A new `- auto: <function>` line naming the installer migration, checked to exist — documents each migration; installer code for changes a stub covers.
- c: Also rewrite the old blocks — most old actions are judgement calls with no code.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q4 What happens to a kit file a release removes or moves?
- a: It stays as a stub that points at its new place, for good, and 15r fails when a file of the last release is gone — links, citations and gate rows in projects keep working; two stubs today, a few lines each; the "every reference gone" rule bends for the kit's installed files.
- b: The installer rewrites the project's links — edits user specs, which the installer has never done.
- c: A stub for one release, then removed — a project that skips a release breaks; the check would need a window.
- recommended: a
- decided: a 2026-12-20 maintainer (#738 comment: "stays as a stub for good ... One list in the kit names every stub, and a check keeps their targets real"; a deliberate exception to clean removal, for installed files only)

### Q5 Where does the real-release test get the release?
- a: The last tag from git: `tests/gates.sh --docker` streams its archive with HEAD's, a bare run uses `git archive`, and a checkout without the tag (the gate box) prints a SKIP line — no fixture to keep; the factory's own G3 skips it, the story gates run it.
- b: Commit a frozen copy of the `v0.14.0` kit under `tests/fixtures/` — runs everywhere; 86 files to refresh each release.
- c: Download the release from GitHub — needs network; G3 has none.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q6 How does the factory know the kit fits?
- a: `kit/CONTRACT`, an integer. The orchestrator drives the current and the previous one and stops at preflight on any other. A kit without the file counts as 1 when it is 0.14.0 or later. `takes_scope` reads the contract. G6 keeps the path list whole — one number to bump; a kit between v265 and this story runs every gate row until it is upgraded.
- b: A capability probe per change, as `takes_scope` does — no number; a probe per kit change, and nothing stops a kit with a missing script.
- c: Pin the orchestrator to the kit's `VERSION` — no new file; every release breaks every older kit, and dev labels never match.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

## Choices made here

| Choice | Why |
|---|---|
| Section id 15r, after 15c | 15 to 15g are the upgrade sections; r for release |
| 12-character commit | `git rev-parse --short=12`, unique in specter's history and stable as it grows |
| `kit/CONTRACT` at the kit's root | Read without importing base code; `KIT_PARTS` takes it in one element |
| The `org_check.py` stub exits 0 | It printed `org: ok` and exited 0 in a project at 0.14.0; a gate row that ran it stays green |
| A dev old label sees its block again | Keys print only when missing, and no new block has an action |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Dev label, stubs, real-release test, contract** | A project upgrades with one command at any commit; the factory stops before a run it can't finish | One release step more; stubs stay in the kit; G3 a few seconds longer | `.specs/kit/VERSION` names the commit; the preflight line names the command; revert per task PR | — |
| Do nothing | No work | url-shortener's next upgrade fails its own lint; the factory halts mid-run on an old kit | — | #738 |
| Upgrade test only | Catches breakage | Each breakage still needs a manual step, and the label still hides what a project has | — | Gaps 1, 2 and 4 stay |
| Factory upgrades projects | No human step at all | Needs every piece here first | — | Out of scope (#738 item 5) |

**Fit:** v1 (#686): the first real repo (#542) runs specter in a project that must take new releases without breaking.
Verdict: must (the maintainer, 2026-12-20: "seamless updates in specter versions").

**Reversibility and future look:** two-way doors. An older installer reads a `+<commit>` label as "not a release number"
and shows every block, which is noisy but safe. The stubs and `kit/CONTRACT` revert with their PRs. The factory
upgrading projects (#738 item 5) can call `install.sh` and read the contract later. The fitness functions are 15b
(no action, the five stub-list checks), 15r (the real upgrade; no missing file and no lost heading are Q4's half there) and G6 (the surface list and the
contract pair).

## Tests

- G3 section 15b: the four label cases of [REQ-V330-01] (labelled 15h), no `- action:` in 0.15.0 or later, the
  four `- stub:` checks; a planted red proves each of the last five.
- G3 section 15: its 15d and 15j cases read the installed label.
- G3 sections 2 and 6 (install, uninstall): `__pycache__/` in `.specs/.gitignore`, gone after `--uninstall`.
- G3 section 15r: the last release upgraded to HEAD, and Q4's file and heading check with two planted reds; its seconds
  in the PR, and in `G3_WEIGHT` (`tests/selftest.sh`).
- G4: the release check and C5 pass with `VERSION` `0.15.0-dev`; `docs_diagrams.py check` passes after the roadmap is
  regenerated.
- G6: the `preconditions` window cases, `takes_scope` on contract 1 and 2, the surface case (with line.py), the
  `CONTRACT` pair, the merge command in section o32 (o32i).

## Rollout / rollback

Projects get the dev label, the stubs, `CONTRACT` and the `.gitignore` line on their next upgrade; nothing else is
written. Specter's main reads `0.15.0-dev` from task 1 on. Rollback: revert the task PR; a project re-runs `install.sh`.

## Spec and doc impact

`kit/docs/upgrading.md` (header and the 0.15.0 block), `docs/reference.md` (the label), `SECURITY.md` (the newest tag),
`.specs/steering/project-profile.md` (release steps), `CHANGELOG.md` (each task, under "Kit, installed on upgrade" where
it is). No `domains/` file.

## Tasks

Order: 1, 2, 3, 4. The full task text is in tasks.md.

### Task 1
- **Touches:** `VERSION`, `kit/scripts/install.py` (`install`, `vtuple`, `notes`), `tests/gates.sh` (the G4 row),
  `tests/readme_check.py` (C5), `docs/overview/roadmap.svg`, `tests/sections/upgrade.sh` (sections 15 and 15b),
  `.specs/steering/project-profile.md`, `SECURITY.md`, `docs/reference.md`, `CHANGELOG.md`.

### Task 2
- **Touches:** `kit/docs/upgrading.md`, `kit/docs/pipeline.md` (new stub), `kit/scripts/org_check.py` (new stub),
  `kit/scripts/install.py` (`.gitignore` lines, closing line), `tests/sections/upgrade.sh` (15b),
  `tests/sections/install.sh` (section 2), `tests/sections/uninstall.sh` (section 6), `CHANGELOG.md`.

### Task 3
- **Touches:** `tests/gates.sh` (the `--docker` stream), `tests/sections/upgrade.sh` (15r), `tests/sections.order`,
  `tests/selftest.sh` (`G3_WEIGHT`).

### Task 4
- **Touches:** `kit/CONTRACT` (new), `kit/scripts/install.py` (`KIT_PARTS`), `orchestrator/kitload.py` (`CONTRACTS`,
  `contract`, `contract_fail`, `KIT_SURFACE`), `orchestrator/gatebox.py` (`takes_scope`), `orchestrator/core.py`
  (`_lint`, the import), `tests/live/factory/line.py` (`main`), `orchestrator/tests/sections/taskloop.sh` (section o32, its o32i case),
  `orchestrator/tests/` (the G6 cases; the file each lands in is the builder's), `kit/docs/upgrading.md` (one line in 0.15.0), `CHANGELOG.md`.
