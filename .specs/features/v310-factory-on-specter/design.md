# v310 Factory on specter — Design

Three moves. **Install specter in itself** with one committed link, `.specs/kit -> ../kit`, guard the link and its
target, let the gate box accept a `--docker` flag (and `tests/gates.sh --docker` run bare inside a container), and pass
`--specs .specs` where the factory calls the kit without it: the factory then reads its kit at specter's own base and its gate
box runs specter's own rows, with no copy. **Rename and trim the harness**: the recipe and driver move to
`tests/live/factory/`, every step that built, pushed or ported a copy goes. **Reword the history** and add a G4 check so
the old name does not come back.

Trust: task 1 touches `kit/scripts/tiers.py`, `tests/*`, `orchestrator/gatebox.py`, `orchestrator/workspace.py`,
`orchestrator/assemble.py` and adds `.specs/kit` (trust row and guarded);
task 2 touches `tests/live/*`, `orchestrator/*` (guarded) and `kit/roles/`, `kit/playbooks/` (kit row); task 3 touches
Done specs' `requirements.md` and `tasks.md` (guarded by `orchestrator/workspace.py#GUARD_EXTRA`), `tests/*` and
`orchestrator/*` comments. All three: **built by hand on deep, reviewed deep** (autonomy.md Tiers). Reserved-list items
for the maintainer's story-PR merge: the `.specs/kit` link, the `GUARDED` entry, the `tests/gates.sh` line, the
`gatebox.refusal` change, the link-target guard in `Workspace.guarded`, the assemble `--specs`, G4's new check.

## Depends on (by name, not re-specified)

| From | What this story uses | Used by |
|---|---|---|
| `orchestrator/core.py#preconditions` | The kit check at HEAD (`.specs/kit/scripts/spec_lint.py`) the link satisfies | task 1 |
| `orchestrator/gatebox.py#argv` | Runs `.specs/kit/scripts/gates.py` of the base inside the gate container | task 1 |
| `kit/scripts/tiers.py#GUARDED` | The guarded globs; gains `.specs/kit` | task 1 |
| `kit/scripts/install.py#main` | Refuses specter as a target ("Target is the kit itself"), unchanged | task 1 |
| `orchestrator/workspace.py#GUARD_EXTRA` | Guards the driver by path; the path changes | task 2 |
| `orchestrator/prepare.py` | The integration branch name, `orch/<feature>/integration`, unchanged | task 2 |
| `orchestrator/app-token.sh` | The factory App's installation token, given `platform.repo`'s name | task 2 |
| `kit/scripts/merge_bar.py#merge` | Merges a task PR into its integration branch at the bar; refuses the default branch | task 2 |
| `docs/design/docs_diagrams.py` | Regenerates `docs/overview/task-flow.html` from `docs/lifecycle.md` | task 2 |
| v300 (#401) | Its task 3 edits the recipe's section 6 at the new path; its R3 fixture names the renamed feature | this spec's commit |

## Approach

| Piece | Where | REQs |
|---|---|---|
| Installed in itself | `.specs/kit` link; `tiers.py` `GUARDED`; `tests/gates.sh` (one line); section 36 as `tests/sections/selfhost.sh` | [REQ-V310-01] |
| Recipe and driver | `git mv` to `tests/live/factory/`; the recipe trimmed (table below); live references | [REQ-V310-02] |
| History | two folder renames; rewording rules below | [REQ-V310-03] |
| The check | `tests/docs_check.py` | [REQ-V310-04] |

### Installed in itself ([REQ-V310-01], Q1 a)

- `ln -s ../kit .specs/kit`, committed (mode 120000). The base worktree the factory makes from specter's `main` or
  integration branch carries it (git worktrees keep links). The gate container mounts that base worktree read-only and
  runs its `.specs/kit/scripts/gates.py` (`orchestrator/gatebox.py#argv`); the tree it gates comes from
  `orchestrator/gatebox.py#export` (fetch and checkout), which keeps links too.
- `GUARDED` gains `".specs/kit"` beside `".specs/kit/*"`: a diff whose only path is the link (repointed or replaced by a
  file) is guarded in every project, where today it is not. The factory itself already halts on a symlink change
  (`orchestrator/build.py`); this entry serves the tier label and hand-made PRs.
- `orchestrator/gatebox.py#refusal`, container mode: refuse a row when any word of its `_segments` that does not start
  with `-` matches `\bdocker\b`, so `--docker` passes and `docker run`, `sudo docker`, `/usr/bin/docker` and
  `sh -c "docker run"` are still refused (chosen in task 1 over "command word is `docker`", which would let the last
  three through; G6 `SelfHostTest` names it). An unparseable command (`_segments` raises ValueError) is refused with "cannot parse", as in
  host mode. Specter's rows (`sh tests/gates.sh --docker --only
  G1`) then pass `orchestrator/prepare.py#check_gates`; a `docker` command is still refused. Host mode is unchanged and
  still refuses specter's rows (unguarded `tests/gates.sh`): the recipe runs the factory in container runtime.
- `orchestrator/workspace.py#Workspace` (`guarded`), inline and from `self.base_wt` only (`orchestrator/operations.py` calls
  `Workspace.guarded` with a `SimpleNamespace` holding `base_wt`, `sandbox`, `base` and `journal`, so a new helper method
  would raise there): when `base_wt/.specs/kit` is a symlink, its resolved target, relative
  to the base and inside it, plus `/*` (here `kit/*`) joins `GUARD_EXTRA` for that call; a target outside the base halts
  (`kind="decision"`, cause environment). About 4 lines. A task that edits `kit/` then hands off as `guarded-task`, as
  the trust row says.
- `orchestrator/assemble.py#pr`: the base `ready.py` call gains `"--specs", ".specs"`, the only `self.kit(...)` call
  without it. Through the link a kit script's default `--specs` (`Path(__file__).resolve().parents[2]`) is the repo root;
  every other call already passes it. Changing the 12 defaults to `absolute()` would touch installed files for no other
  user.
- `tests/gates.sh`: after the argument loop, `[ "$docker" = 1 ] && [ -f /.dockerenv ] && docker=0` with a comment (the
  gate box and the `--docker` copy are already containers; there is no Docker inside; Podman writes `/run/.containerenv`
  instead and is not covered). With the refusal change, this replaces the old copy's row rewrite.
- Section 36 keeps its id and moves to `tests/sections/selfhost.sh` (`tests/selftest.sh` FILES): the tree copy and
  `plan v090-orchestrator` stay; `sandbox.sh`, the path-leak and the remote checks go (no copy is built); the link, the
  hygiene count and the in-container G1 run are new.
- G6 cases (`orchestrator/tests/`): specter's own Gates table gets no refusal with `container=True`, `docker run x` is
  refused and an unparseable row is refused; `check_gates` passes on a link clone; an edit to `kit/scripts/x.py` under a
  linked kit is guarded, through `Workspace.guarded` and through `operations.card_guarded` (the `SimpleNamespace` caller); the
  assemble station's `ready.py` argv holds `--specs .specs`.

### The recipe on specter ([REQ-V310-02], Q2 a, Q3 a)

`git mv` of the old folder's `README.md` and `line.py` to `tests/live/factory/`; `sandbox.sh` and `tests/sections/` old
section file deleted. Placeholders: `<repo>` becomes `natsaros7/specter`, `<src>` a plain clone. Each old step:

| Old step | What it did | Now |
|---|---|---|
| §1 title "Build the mirror" | — | "Prepare the sandbox and the clone" |
| §1.1 run from specter's `main` | the driver runs that checkout | kept |
| §1.2 box image on the run's profile | build `specter-box:0.2` if missing | kept |
| §1.3 build the copy with `sandbox.sh` | clone, install the kit, strip `--docker`, commit | `git clone git@github.com:natsaros7/specter.git <src>` (the link and the in-container rule do the rest) |
| §1.4 point `<src>` at the mirror | `remote add origin` | gone (the clone's origin is specter) |
| §1.5 `merge -s ours` over the last run's `main` | let the push fast-forward | gone |
| §1.6 clear the last run's integration branches | after their port | gone: an `orch/<f>/integration` on specter is live work; it goes when its story PR merges |
| §1.7 admin push `HEAD:main` | publish the copy | gone |
| §1.8 sandbox equals `origin/main`, clean | the driver refuses otherwise | kept |
| §1.9 keep the last run's tree | kept worktrees point into it | kept |
| new §1 step | — | check the App is installed on specter (`gh api repos/natsaros7/specter/installation` with the App's JWT, or the App's page) and the four rulesets exist (`gh api repos/natsaros7/specter/rulesets --jq length` prints 4); the run's config names `platform.repo`, `token_cmd` (`orchestrator/app-token.sh`), `"runtime": "container"` and `"container_allowed": "<YYYY-MM-DD> <who>"`, and the box token is in the environment (`orchestrator/config.py#load_config` dies without them; the orchestrator README's Container runtime section); create the `specter:*` labels once (`gh label create` for each name `orchestrator/prepare.py` checks; it halts on a missing one); make the driver's `--clone`, a second clean clone at `origin/main` (`line.py`'s `check_clone` refuses the sandbox and its worktrees); a manual `.specs/kit/scripts/*` run on specter passes `--specs .specs` |
| §2 plan checks | `plan` in `<src>` | kept; the "specter checkout has no `.specs/kit`" note goes |
| §3 holds | list and clear `specter:escalated` | kept, on specter |
| §4 run a task, stop rule | the driver, `merge_bar.py` into the integration branch | kept, `--repo natsaros7/specter`; one line: a card or task touching `kit/` is guarded on specter (the link-target guard, `operations.card_guarded`), so its hand-off is expected, not a surprise hold |
| §5 intro (D1: "the story then reaches specter as one port") | why task PRs merge on the copy | reworded: task PRs merge into `orch/<feature>/integration` on specter; the story PR to `main` is the maintainer's |
| §5 re-gate, review time | after a delivered PR | kept |
| §5.3 port each story into specter | one PR per story | gone: the factory's `orch/<feature>/integration` is on specter; its story PR to `main` is the maintainer's merge |
| §5 close mirror PRs, and "Close a ported mirror task PR rather than leave it open" | the copy's final and ported PRs | gone (nothing is ported; the #157/#407 rule about an open `orch/` PR of a ticked prerequisite stays, reworded for specter) |
| §6 after the run | cost, board, report | kept; v300 task 3 edits it |

Live references to the new path: `orchestrator/workspace.py#GUARD_EXTRA`, `orchestrator/organize.py` (docstring),
`orchestrator/README.md` (two lines), `line.py`'s docstring (its shortcut now says "while the factory has no schedule"),
`kit/roles/organizer.md`, `kit/playbooks/organize.md` (both keep "not installed"), `docs/glossary.md`,
`docs/guardrails.md`, `docs/lifecycle.md` (B02, B13, K70), `docs/overview/task-flow.html` (regenerated),
`orchestrator/tests/sections/taskloop.sh` (o32i), `tests/gates_head_test.py` (its 4 hits: the two scope lists, and the comment over `FALLBACK_DIRS` and its two `.claude/`
cases, reworded only: `FALLBACK_DIRS` and both cases stay, since an untracked `.claude/settings.json` in a checkout reaches
the dirty-tree `--docker` copy and must stay an intended fallback, not an unclaimed path), `tests/live/github/README.md`
(its paragraph about the old `sandbox.sh` goes).

### History ([REQ-V310-03], Q4 a)

- `git mv .specs/features/v130-<old>-run1 .specs/features/v130-r3-run1` and `git mv .specs/features/v241-<old>-box-image-step
  .specs/features/v241-box-image-step`; titles "Run 1 (R3 run 1 workload)" and "Run recipe: build the box image on the
  run's Docker profile"; every link, citation, branch name (`orch/v130-r3-run1/...`) and feature name follows.
- Wording: "the mirror", "the <old> repo", "<old> sandbox" → "a scratch copy of specter" on first mention in a section,
  "the scratch copy" after; the old name as a verb ("this feature <old>s the model") → "runs the model on itself".
- A mirror issue or PR (`<old>#42`, a link to it) → its role ("the task PR", "the escalation issue on the scratch copy");
  a specter number stays.
- A scratch-copy number written bare (`#8`, "issues #1, #6, #7" in a section about a scratch-copy run) is reworded the
  same way in every section the task touches, not only on lines with the name: left alone it reads as specter's own #8.
- A citation into the moved recipe or driver → the new path with its section (`tests/live/factory/README.md` §1) or
  symbol (`drive` in the moved `line.py`). The pinned form would keep the old path, which holds the old name.
- Test strings and fixtures (`tests/merge_bar_test.py`, `tests/pr_bodies/382-merged.md`, `orchestrator/tests/*`): the same
  rule; each test passes unchanged in meaning.

### The check ([REQ-V310-04], Q5 a)

`tests/docs_check.py` gains a pass over the tree's files: `git ls-files --cached --others --exclude-standard` (the list
`spec_lint.cites` uses), an `rglob` only where there is no `.git` (the `--docker` copy), minus `.claude/`; so an ignored
`__pycache__` or `target/` is never read. Each file is read as text with
`errors="replace"`, matching `re.compile("dog" + "food", re.I)`; each hit prints `path:line: names the deleted mirror` and
fails. About 8 lines; G4 already runs the script.

## Decisions

### Q1 How does specter give the factory a kit at its base?
- a: A committed link `.specs/kit -> ../kit`, the link and its target guarded, the gate box's docker refusal narrowed to a real `docker` command, `--specs .specs` on the one kit call without it — no copy; about 10 orchestrator lines; the base's kit stays trusted because a worker cannot edit `kit/`; a Windows clone without symlinks cannot run the factory.
- b: A config key telling the orchestrator to read `kit/` (about 12 call sites) — no link; a guarded change through every station.
- c: Keep a local copy with the kit installed and push from it — its install commit would ride into every task branch on specter.
- d: Commit a real `.specs/kit/` copy — twice the kit, drifting between releases.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686, #727)

### Q2 Which integration branch do the factory's task PRs go into?
- a: `orch/<feature>/integration` on specter, the name the orchestrator writes; its story PR to `main` is the maintainer's — no code change; a factory story and a session story differ by prefix.
- b: `story/<slug>/integration`, as the session's hand-built stories — an orchestrator change across prepare, organize, spec_station, story_pr and operations.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q3 What does the factory still need locally?
- a: A plain clone of specter as `--sandbox` (worktrees and kept trees live beside it), a second clean clone as the driver's `--clone`, the driver run from the session's checkout on `main` — the same split as before, minus the copy.
- b: The session's own checkout as the sandbox — one tree less; the factory's worktrees and resets would share it with the session's work.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q4 How is a citation into the moved recipe or driver kept?
- a: The new path with a section or symbol — readable, checked where it is a symbol; loses the exact old line.
- b: The pinned form at the base sha — exact; keeps the old path, so `git grep` still finds the name.
- recommended: a
- decided: a 2026-12-20 planner (#727: no mention of the name)

### Q5 Does a check keep the name out?
- a: Yes, 8 lines in `tests/docs_check.py` (G4) — cheap; catches the word as jargon too ("we <old> it").
- b: No check — the word is common jargon; it comes back with the next agent-written page.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

## Choices made here

| Choice | Why |
|---|---|
| Folder `tests/live/factory/` | It holds the factory's live recipe and driver; `tests/live/github/` already names its platform |
| `v130-r3-run1`, `v241-box-image-step` | The workload and the step, as the folders' own text names them; v190 is already `r3-run3` |
| Section 36 keeps its id | `tests/sections.order` changes only its file, not the order |
| v300's amendments in this spec's commit | v300 tasks 2 and 3 resume after v310 and must read the new path and feature name |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Link, guard, rename, reword, check** | The factory runs on specter; no dead reference; G4 holds it | A link in the tree (Windows clones); 83 files reworded by hand; three reserved-list items | `preconditions:` and the guard name the link; revert per task PR | — |
| Do nothing | No work | Runs need a repo that is gone; dead links in 83 files | — | #727 |
| Delete history that names it | Fewer files | Loses the evidence of every R3 run | — | The maintainer: reword, don't delete |
| Orchestrator reads `kit/` | No link | Guarded change across the stations | — | Q1 b |

**Fit:** v1 (#686): the first real-repo run (#542) and v300's measurement both need a place for the factory to run.
Verdict: must (the maintainer, 2026-12-20).

**Reversibility and future look:** two-way doors. Removing the link returns specter to "not installed in itself"; the
rename is a `git mv` back. A schedule story can move `line.py` beside the tick later (its shortcut comment says so).

## Tests

- G3 section 36 (`tests/sections/selfhost.sh`): the link, `plan` preconditions, hygiene count, G1 inside the container.
- G3 `tests/sections/tiers_label.sh` section 13b3: a diff of only `.specs/kit` is guarded.
- G6 o32i: the driver imported from `tests/live/factory`.
- G6 (task 1): no refusal for specter's table with `container=True`, `docker run x` and an unparseable row refused;
  `check_gates` on a link clone; a `kit/scripts/x.py` edit under a linked kit guarded, also through `card_guarded`; the assemble `ready.py` argv holds `--specs .specs`.
- G4: `docs_diagrams.py check`, `spec_lint --cites` (lifecycle's citations at the new path), `org_check.py`,
  `docs_check.py` (links and the new name check).

## Rollout / rollback

Projects get one more guarded glob (`.specs/kit`) on upgrade; nothing else installs. Specter gains the link; the
factory's next runs use `tests/live/factory/README.md`. Rollback: revert the task PR.

## Spec and doc impact

v300's requirements, design and tasks point at `tests/live/factory/README.md` and name the feature `v130-r3-run1` (this
spec's commit). `CHANGELOG.md` (task 3: the story, and `GUARDED` under "Kit, installed on upgrade"). No `domains/` file.

## Tasks

Order: 1, 2, 3. The full task text is in tasks.md.

### Task 1
- **Touches:** new `.specs/kit` (link), `kit/scripts/tiers.py` (`GUARDED`), `tests/gates.sh` (one line), `tests/sections/selfhost.sh`
  (section 36, moved from the old section file), `tests/selftest.sh` (FILES), `tests/sections/tiers_label.sh` (one case in 13b3),
  `orchestrator/gatebox.py` (`refusal`), `orchestrator/workspace.py` (`Workspace.guarded`), `orchestrator/assemble.py`
  (`pr`: the `ready.py` call), `orchestrator/tests/` (the four G6 cases; the file each lands in is the builder's).

### Task 2
- **Touches:** `tests/live/factory/README.md` and `tests/live/factory/line.py` (moved), the old `sandbox.sh` (deleted),
  `orchestrator/workspace.py` (`GUARD_EXTRA`), `orchestrator/organize.py` (docstring), `orchestrator/README.md`,
  `orchestrator/tests/sections/taskloop.sh` (o32i), `kit/roles/organizer.md`, `kit/playbooks/organize.md`,
  `docs/glossary.md`, `docs/guardrails.md`, `docs/lifecycle.md`, `docs/overview/task-flow.html`, `tests/gates_head_test.py`,
  `tests/live/github/README.md`.

### Task 3
- **Touches:** `.specs/features/v130-r3-run1/` and `.specs/features/v241-box-image-step/` (renamed), every history file
  `git grep -il` lists after task 2 (`docs/evals/`, `docs/retro/`, `docs/superpowers/`, `CHANGELOG.md`,
  `tests/pr_bodies/382-merged.md`, Done specs under `.specs/features/`), `tests/merge_bar_test.py`,
  `orchestrator/tests/operations_test.py`, `orchestrator/tests/review_test.py`, `orchestrator/passlist.py`,
  `orchestrator/publish.py`, `orchestrator/assemble.py` (comments), `tests/docs_check.py`.
