# v255 Recalibrate: Tasks

Deploy impact: kit, installer and orchestrator. Projects get on upgrade: the guard check on one diff format; the
spec-sync block on non-ASCII names and a `--range` usage line; the bar's exit 3 for this landing's leftovers only;
handover's evidence on the PR's own remote; `gates.py` refusing an empty or repeated gate label and writing a green
marker under `<git common dir>/specter/green/` only after a full default green `--head` run; an installer that writes the same files whoever runs it
(SKILL.md with the public repository URL, project sub-agents always, `kit.bak-*/` ignored, an upgrade's own closing
line), upgrades by build-then-swap, keeps edited kit files on uninstall and leaves broken AGENTS.md markers alone; a new
`_lib.py`; `org_check.py` removed (it only ever checked specter). Specter's factory gets locks, the tolerant decoder,
the `--plan` rerun hint, precheck exit 2 and the organizer's SIGTERM cleanup. One new optional `spec-kit.json` key,
`gates_partial_env` (default empty: a project that sets nothing gets a marker only from runs with default flags); no
new dependency.

## ▶ Resume here (2026-12-14)

- **Goal.** #620: the audit's 20 numbered findings closed before v260 resumes; #208 and #491 close with it.
- **How.** Story branch `story/recalibrate/integration`, cut from `main`; task branches `story/recalibrate/task-<n>`.
  Every task is trust tier, and 3, 4 and 7 touch `orchestrator/*` (guarded): all built by hand by the controller's
  builders, none by the factory. Build tier: deep for 2 and 3, standard for the rest; review: deep for all. Shell
  (`*.sh`, `.githooks/pre-push`, fakes) and `.specs/spec-kit.json` pin lines are the controller's: each builder writes
  the exact blocks into its PR, the controller pastes them. `AGENTS.md` lines are proposed in the PR and collected in
  task 8 for the maintainer.
- **Waves.** 1, 2, 3, 4 and 6 in parallel (disjoint Python and Markdown files; the five shared files take
  blocks in parts far apart, design.md Tests); then 5 and 7; then 8. The ready rule makes a task with no `after:` wait
  for every lower open task: that rule is the factory's, and these tasks are started by the controller.
- **Decisions.** Q1 b, decided by the maintainer on 2026-12-14 (#620). The tasks build it.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/recalibrate/integration`, rc captured, output under `$TMPDIR`; the PR handed over with
  `kit/scripts/handover.py`.

- [x] 1 **Kit safety.** The guard diff pinned, the bar's audit scoped to this landing, spec-sync on every file name, evidence on the right remote — [REQ-V255-01] [REQ-V255-02] [REQ-V255-03] [REQ-V255-04]
  Touches: `kit/scripts/guards.py` (`changed`), `kit/scripts/merge_bar.py` (`audit`, `audited`, `main`, docstring),
  `kit/scripts/spec_sync_check.py`, `kit/scripts/handover.py` (`evidence`, its call in `handover`, `EVIDENCE`),
  `kit/playbooks/next-task.md`, `kit/playbooks/parallel.md` (the exit-3 sentence), `tests/merge_bar_test.py`,
  `tests/handover_test.py`.
  Shell, the controller: `tests/sections/quality.sh` 34d (the `diff.mnemonicPrefix`, `diff.noprefix`, `café.py` and
  `sp ace.py` case), `tests/sections/install.sh` section 3 (block mode through the real hook, `SPEC_SYNC_SKIP`,
  `--range`).
  Goal: no gate goes green having checked nothing, and no landing stalls on someone else's leftover
  Read: design.md Task 1; the report's findings 1, 9, 14 and the kit area report's finding 7;
  `kit/scripts/guards.py#changed`; `kit/scripts/merge_bar.py#audit`; `kit/scripts/merge_bar.py#audited`;
  `kit/scripts/handover.py#evidence`
  Do: red first: the cases of REQ-V255-01 to -04 fail on `main` (transcripts in the PR), except REQ-V255-02 case (b),
  a track that exits 2 after a merge, which passes on `main` and must stay at exit 3 (the origin classification keeps
  it). Then the fixes, each a few lines. Standard build; deep review
  Verify: `python3 tests/merge_bar_test.py` and `python3 tests/handover_test.py` exit 0; `sh tests/gates.sh --docker
  --only G3` exits 0 with the controller's lines in; then the full gates through `gates.py --head`
- [x] 2 **The installer.** One marker pair or none, upgrade by build-then-swap, uninstall through the MANIFEST check, the same output whoever installs — [REQ-V255-05] [REQ-V255-06] [REQ-V255-07] [REQ-V255-08]
  Touches: `kit/scripts/install.py` (`put_block`, `drop_block`, `install`, `install_skill`, `uninstall`),
  `tests/prop.py` (property 2: the `stray` skip removed; the two-blocks draw kept).
  Shell, the controller: `tests/sections/upgrade.sh` 15 (the read-only folder, then a second upgrade with it writable
  that removes the leftover; a planted `kit.bak-new/`) and 15c (two upgrades after a deleted end marker; two blocks; a
  `kit.bak-old-*` with no `kit`, renamed back; a second clone path; the upgrade closing line; `kit.bak-*/` in
  `.specs/.gitignore`), `tests/sections/uninstall.sh` 6 (an edited playbook kept, a `__pycache__` removed) and 7 (a
  user-level planner: the project copy written). The `install.py` pin line in `.specs/spec-kit.json`.
  Goal: no install step loses a user's text or blocks their commits, and every teammate's install writes the same bytes
  Read: design.md Task 2; the report's findings 2, 3, 4, 17 and the shipping area report's findings 1, 2, 4, 5, 6, 15;
  `kit/scripts/install.py#put_block`; `kit/scripts/install.py#uninstall`; `kit/scripts/install.py#install`
  Do: red first: property 2 without the skip, and each new 15, 15c, 6 and 7 case, fail on `main`; then the changes.
  `install.py` may only shrink (pinned at 675): delete what the change makes dead. Deep build; deep review
  Verify: `python3 tests/prop.py` exits 0 with property 2 at 300 cases; `sh tests/gates.sh --docker --only G3` exits 0;
  one hand run each of upgrade and uninstall in a `mktemp -d` project (transcripts in the PR); then the full gates
  through `gates.py --head`
- [x] 3 **Orchestrator fixes.** A lock per sandbox and task, a tolerant decoder, the rerun hint with `--plan`, precheck exit 2, the organizer's SIGTERM cleanup — [REQ-V255-09] [REQ-V255-10] [REQ-V255-11] [REQ-V255-12] [REQ-V255-13]
  Touches: `orchestrator/workspace.py` (`lock`, `Workspace.git`), `orchestrator/task.py` (`run_task`),
  `orchestrator/specter_run.py` (`_git`'s default, same line count), `orchestrator/review.py` (the scan-allow read),
  `orchestrator/story_pr.py` (`close`'s diff call), `orchestrator/escalation.py` (`brief`, `post_text`, `RUN`),
  `orchestrator/escalate.py` (`escalate`, `Escalate.post_body`), `orchestrator/prepare.py` (`precheck`),
  `orchestrator/organize.py` (`main`), `orchestrator/task_loop.py` (`child`, `TaskLoop.move`). The lock key is the
  sha256 of the resolved `git rev-parse --git-common-dir`, so two worktrees of one clone share one lock.
  Shell, the controller: new `orchestrator/fakes/latin1.sh`; `orchestrator/tests/sections/reconcile.sh` o17 (the
  lock cases, a second worktree of the same clone, and the unwritable lock folder), `review.sh` o5 (Latin-1),
  `taskloop.sh` o32 (precheck exit 2) and o33 (Latin-1 in the story diff), `escalate.sh` o9 (`--plan` in
  `escalation.md` and in the body the fake gh posted), `organize.sh` o30 (SIGTERM). Every case waits on a marker
  file, never a sleep.
  Goal: no paid run is lost to a rerun overlap, a Latin-1 file, a pasted rerun command or a hidden precheck reason
  Read: design.md Task 3; the report's findings 5 to 8 and the orchestrator area report's finding 13;
  `orchestrator/task.py#run_task`; `orchestrator/workspace.py#gitstate`; `orchestrator/escalation.py#brief`;
  `orchestrator/prepare.py#precheck`; `orchestrator/task_loop.py#child`
  Do: red first: the new o5, o9, o17, o30, o32 and o33 cases fail on `main`; then the fixes. The PR lists every
  `_git(` and `.git(` caller and says which keep strict decoding. Guarded paths, built by hand. Deep build; deep review
  Verify: `sh tests/gates.sh --docker --only G6` exits 0 with the controller's lines in; then the full gates through
  `gates.py --head`
- [x] 4 **Gate speed and test hygiene.** BASE_VERSION from the merge base, G6 in 4 shards with section times, a green marker the hook honours, a seed from the tree, G3 on Python 3.8, gate labels checked, dead tests gone — [REQ-V255-14] [REQ-V255-15] [REQ-V255-16] [REQ-V255-17] [REQ-V255-18] [REQ-V255-19]
  Touches: `kit/scripts/gates.py` (`gate_rows`; `main`: the marker, written only after a full default run, named
  by tree, merge base and Gates table blob; the `gates_partial_env` read, like `gates_parallel`; docstring),
  `kit/docs/upgrading.md` (the `gates_partial_env` key, next to `gates_parallel`), `tests/gates_head_test.py`
  (marker and label cases; the stop-during-checkout case polls its marker), any kit script or G3 Python test that
  breaks on Python 3.8.
  Shell, the controller: `tests/gates.sh` (line 18 BASE_VERSION; `PROP_SEED` and `-e PROP_SEED`; the image per gate),
  `orchestrator/selftest.sh` (shards, `sect_end`), `orchestrator/tests/lib.sh` (the section timer),
  `.githooks/pre-push` (the marker check; `PROP_SEED` unset), `orchestrator/tests/sections/config.sh` o3 (poll the pid
  file), `tests/sections/quality.sh` (section 35 out, new 34g), `tests/sections/install.sh` (section 1 out),
  `tests/sections/track.sh` (lines 3 to 53 out), `tests/sections.order`, `tests/selftest.sh` (header comment). Two
  lines in files other tasks own, pasted by the controller in place of an `after:` edge so wave 1 stays parallel:
  `tests/prop.py` property 3's label draw, two lines (`row` takes the index, the comprehension passes it, the label is
  `"lbl%d" % i`; task 2 owns the file for property 2, far from this line),
  and the `.specs/spec-kit.json` row `"gates_partial_env": ["SELFTEST_ONLY", "ORCH_SELFTEST_ONLY", "GUARDS",
  "BASE_VERSION", "PROP_SEED"]` (the v240 precedent: the row is in the task's PR, the controller resolves meets).
  Proposed for `AGENTS.md`: one sentence that the pre-push hook skips a tree `gates.py --head` already passed in full.
  Goal: a builder waits about 5 minutes for a gate run, gates a tree once, and a release no longer fails task PRs
  Read: design.md Task 4; the report's findings 10, 11, 12, 18, 19 and the tests area report's findings 1, 3, 4, 6 to 10;
  `kit/scripts/gates.py#main`; `kit/scripts/gates.py#gate_rows`; `tests/gates.sh`; `.githooks/pre-push`
  Do: red first: the 34g cases (#491, the hook, the seed) and the `gates_head_test.py` marker cases (a full green run
  writes it, also with `--specs .specs`; a red run, a `GUARDS=` run and a `--file` run of another table write none) and label cases fail on
  `main`, and `PROP_SEED=1 python3 tests/prop.py` fails with the label check in and today's property 3; the two hollow
  cases shown passing with their path slowed; the G3 lane's first line reads 3.12. Then the
  changes. A Python 3.8 break in a file another wave-1 task owns (for example `tests/merge_bar_test.py`, task 1) is
  sent to that task's builder, not fixed here. G6's lines are on guarded paths, built by hand. Standard build; deep
  review
  Verify: `python3 tests/gates_head_test.py` and, with the pasted line, `PROP_SEED=1 python3 tests/prop.py` exit 0;
  `sh tests/gates.sh --docker --only G3` exits 0 on Python 3.8;
  `sh tests/gates.sh --docker --only G6` exits 0 with four shard lines and a time per section, wall time in the PR,
  plus the planted-red-shard transcript; one push of a gated head skips the hook (transcript); then the full gates
  through `gates.py --head`
- [x] 5 **Kit plumbing in one module.** `kit/scripts/_lib.py` with `Fail`, `REPO`, `run`, `git`, `gh_json`, `pr_facts`; five scripts drop their copies · after: 1 — [REQ-V255-20]
  Touches: new `kit/scripts/_lib.py`, `kit/scripts/provenance.py`, `kit/scripts/track.py`, `kit/scripts/handover.py`,
  `kit/scripts/merge_bar.py`, `kit/scripts/pr_body.py`, new `tests/lib_test.py`, and any `.specs/` `path#symbol`
  citation of a moved symbol.
  Shell, the controller: `tests/sections/track.sh` section 33b, one line running `tests/lib_test.py`.
  Goal: a fix to the subprocess, gh or PR-read plumbing lands once
  Read: design.md Task 5; the report's finding 16; the kit area report's section (a) and findings 8 and 9;
  `kit/scripts/merge_bar.py#audited` (the bar's facts and `api_json` sit above it)
  Do: red first: `tests/lib_test.py` fails (no module). Then the moves; the existing kit Python tests pass unchanged
  before and after (the safety net, in its own commit). Standard build; deep review
  Verify: `python3 tests/lib_test.py`, `tests/merge_bar_test.py`, `tests/handover_test.py`, `tests/track_test.py` exit 0;
  `git diff --stat` shows the kit's net line count down; then the full gates through `gates.py --head`
- [x] 6 **The kit boundary.** `org_check.py` moves to `tests/`; kit cards say which files are in the specter repo and not installed — [REQ-V255-21]
  Touches: `git mv kit/scripts/org_check.py tests/org_check.py` (its `--root` default; the paragraph rule),
  `kit/roles/organizer.md`, `kit/roles/planner.md`, `kit/playbooks/organize.md`, `kit/playbooks/final-pr.md`,
  `kit/playbooks/goal.md`, `kit/docs/review-loop.md`, `docs/reference.md` (the org_check line out),
  `docs/guardrails.md`, the `.specs/features/` mentions of the old path.
  Shell, the controller: `tests/gates.sh` (the G4 row, both calls), `tests/sections/org.sh` section 37 (the new path;
  the paragraph case).
  Proposed for `AGENTS.md`: the G4 row names `tests/org_check.py`.
  Goal: the kit depends on nothing it does not ship, and users' agents stop hunting for files they do not have
  Read: design.md Task 6; the report's finding 20 and the shipping area report's sections 3 and 4 and findings 7 and 8
  Do: red first: the section 37 paragraph case fails (no such rule), and the rule run on today's `kit/` lists the
  paragraphs. Then the move and the wording. The maintainer runs `/writing-for-agents` on the cards. Standard build;
  deep review
  Verify: `sh tests/gates.sh --docker --only G4` exits 0; `git grep -n "kit/scripts/org_check" -- ':!CHANGELOG.md'
  ':!docs/retro' ':!docs/superpowers' ':!tests/pr_bodies' ':!AGENTS.md' ':!.specs/features/v255-recalibrate'` prints
  nothing. `AGENTS.md` (line 47 at `994b8b5`) (the G4 row) is the maintainer's edit: the PR lists it and task 8 collects it. This spec
  names the old path on purpose. Then the full gates through `gates.py --head`
- [x] 7 **Orchestrator structure.** Unit tests for the pure rules first, then one sibling-kit loader, `core.py` out of `specter_run.py`, one `child_env`, `Platform.is_our_bot` under `Resume.human`, config validated once, the README made true · after: 2, 3, 4 — [REQ-V255-22] [REQ-V255-23] [REQ-V255-24]
  Touches: new `orchestrator/tests/gates_test.py`, `resume_test.py`, `review_test.py`, `route_test.py`,
  `platform_test.py`, `kit_test.py`; new `orchestrator/kitload.py` and `orchestrator/core.py`;
  `orchestrator/specter_run.py`, `scan.py`, `gatebox.py`, `review.py` (its review-table parse stays: it fails closed
  and the kit's `ready.py` reading is laxer), `record.py`, `story_pr.py` (`close`), `platform_gh.py` (`is_our_bot`,
  `_find`; the re-mint `# guard:` tag), `organize.py` (`ours`, `approval`), `resume.py` (`Resume.ours`;
  `Resume.human` calls `is_our_bot` and keeps its `type == "Bot"` test and both `# guard:` lines), `workspace.py`, `publish.py`, `build.py`,
  `egress.py`, `board_queue.py`, `board_model.py`, `board.py`, `srclint.py` (two rules), `task.py` (docstring), every
  importer of a moved name, `orchestrator/README.md`, `kit/scripts/spec_graph.py` (one comment), `tests/prop.py`
  (imports), and every `.specs/` `path#symbol` citation of a moved symbol (v260's included).
  Shell, the controller: one `python3 -B` line at the head of o5, o7, o13, o17, o20 and o22; o7, o17 and o20 cut to
  one pass and one halt run per station plus the process-level cases, every case a `# guard:` line selects (18 today)
  kept or its guard re-pointed to a selection that still fails without the guarded line; o1 (the board's `--config`, a bad `story_usd`);
  the lint section if srclint's call changes. The `specter_run.py` pin line in `.specs/spec-kit.json`.
  Goal: a parser change costs seconds to test, and a plumbing rule changes in one place
  Read: design.md Task 7; the report's findings 13, 15, 16 and "Not to do now"; the orchestrator area report's
  sections (a) to (c) and findings 5 to 9; `orchestrator/platform_gh.py#token`; `orchestrator/ratchet.py#check`;
  `orchestrator/route.py#parse_call`; `orchestrator/resume.py#decide`
  Do: red first: the unit files fail where they name a not-yet-moved object (`kit_test.py`), the two srclint rules
  flag 12 and 6 sites, the o1 case exits 2; the rest of the unit cases are the characterisation net, committed green on
  the unchanged code first. Then the moves. The PR has a table: each deleted shell case next to its unit case; each of
  the 12 env sites with its old and new keys. Rewriting the mixins into explicit handoffs is out of scope. Guarded
  paths, built by hand. Standard build; deep review
  Verify: each new unit file exits 0 in under 1 s; `sh tests/gates.sh --docker --only G6` exits 0 and G6's wall time is
  in the PR; every guard, run in Docker (64 today, too many for the host's scanners): `GUARDS="$(python3 kit/scripts/guards.py
  --specs .specs --list --all)" sh tests/gates.sh --docker --only G6` exits 0 with its `guards: N run, 0 FAIL` line
  quoted in the PR (every guard still bites after the cuts); `python3 kit/scripts/spec_lint.py --specs .specs --cites` exits 0;
  then the full gates through `gates.py --head`
- [x] 8 **The story PR to `main`, summary first.** The tasks' transcripts as Evidence, the proposed `AGENTS.md` lines flagged as the maintainer's edit, the CHANGELOG entry, the follow-up issue for what was left out; the maintainer merges it · after: 1, 2, 3, 4, 5, 6, 7 — [REQ-V255-25]
  Touches: `CHANGELOG.md` (Unreleased), this feature's Status line.
  Goal: the maintainer reads one PR and merges a recalibrated factory
  Read: `kit/playbooks/final-pr.md`; requirements.md "Not in this story"
  Do: the story PR body from `python3 kit/scripts/pr_body.py skeleton`; the "Not in this story" items filed as one
  follow-up issue on #620; the `AGENTS.md` lines from tasks 4 and 6 (with `AGENTS.md` (line 47 at `994b8b5`), the G4 row) quoted for the
  maintainer, and every hygiene pin a task raised listed for the maintainer
  Verify: `python3 kit/scripts/gates.py --specs .specs --head <integration tip> --base origin/main` exits 0; the PR body
  passes `python3 kit/scripts/pr_body.py check`
