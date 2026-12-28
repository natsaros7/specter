# v270 Inspection manager — Tasks

Deploy impact: kit and orchestrator. Projects get `kit/scripts/inspection.py` (`brief`, `gates-line`, `follow-up`) and the
Inspector card's "On deep: adversarial" section on upgrade. Specter's factory gets review depth by label, scoped
re-reviews and one follow-up issue per story; task runs stop filing per-task follow-up issues. The example configs'
`runners.inspector` moves to Sonnet (Q1 c). No installer change.

## ▶ Resume here (2026-12-17)

- **Goal.** #597 seat 2: the inspection manager picks each review's depth from the label, scopes re-reviews to the fix
  diff, sorts advisories from notes and files one follow-up issue per story, by the kit tool in a session and in the
  factory.
- **How.** Story branch `story/inspection-manager/integration`, cut from `main` once v260 (#648) is there; task branches
  `story/inspection-manager/task-<n>`. Tasks 1 and 2 are `kit/scripts/*` (the trust row): built by hand on deep, reviewed
  deep and adversarially. Tasks 3 and 4 touch `orchestrator/*`, which is guarded: built by hand on deep, reviewed deep
  and adversarially (3) or deep (4). Shell is the controller's: each builder writes the exact lines into its PR, the
  controller pastes them. Waves: 1; then 2 and 3 in parallel (disjoint files); then 4; then 5 and 6.
- **Decisions.** Q1 c, Q2 b and Q3 a, decided 2026-12-17 by the controller on the maintainer's delegation (#76); the
  tasks build them.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/inspection-manager/integration`, rc captured, output under `$TMPDIR`; the PR handed over with
  `handover.py`. From task 2 on, every review is briefed with task 1's `inspection.py brief` (REQ-V270-10).

- [x] 1 **Brief, gates line, three parts.** `inspection.py brief` and `gates-line`, the advisories reader, the card's adversarial section — [REQ-V270-01] [REQ-V270-02] [REQ-V270-03] [REQ-V270-04]
  Touches: new `kit/scripts/inspection.py` (`brief`, `gates-line`, `advisories`, `main`), new `tests/inspection_test.py`,
  `kit/roles/inspector.md` (On deep: adversarial; the three parts), `kit/docs/review-loop.md` (the prompt's three-parts
  sentence), `docs/reference.md` (two lines).
  Shell, the controller: `tests/sections/track.sh`, section 33d running `python3 "$KIT/tests/inspection_test.py"`, and
  its line in `tests/sections.order` after 33c.
  Goal: a session gets the depth, the brief and the scoped re-review brief from one command, and the gates line without a hand edit
  Read: design.md The kit tool, The card and the prompt, Q2; `kit/scripts/tiers.py` (its `--range` label code);
  `kit/scripts/pr_body.py#blocker`; `kit/scripts/pr_body.py#fill_body`; PR #649's review and #642's Review block (the shapes to read)
  Do: red first: `inspection_test.py` fails (no module); then the modes. Python 3.8, under 500 lines, no new dependency.
  Trust layer: built by hand on deep; deep adversarial review
  Verify: `python3 tests/inspection_test.py` exits 0 with one line per case; `python3 kit/scripts/inspection.py brief
  --specs .specs --range <base>...<head> --feature v270-inspection-manager --out $TMPDIR/b` on this task's own range
  prints `depth: deep, adversarial` (transcript in the PR); `sh tests/gates.sh --docker --only G3` exits 0 with the
  controller's lines in; then the full gates through `gates.py --head`
  Built 2026-12-27 (#650): `kit/scripts/inspection.py` (`brief`, `gates-line`, `advisories`), `tests/inspection_test.py`
  (17 cases), G3 section 33e. Deviations: the section is 33e, because 33d went to `main_bar.py` first. `tiers.classify`
  gains a `top` key (the files at the label's tier), so the why line comes from the code that set the depth instead of
  a second copy of its loop. The card's "On deep: adversarial" section was already in (#767); this task added the
  bullet to refute each Evidence claim, and the three parts to the card's output and to the review-loop prompt.
  Round 2 (deep review): brief.md now ends with the Review block the design names (`--who`); the old review's open
  blockers are the lines `pr_body.review_rules` reports, and a BLOCKED review with none exits 1; recorded advisories are
  fenced too; `gates-line` takes only a verdict gates.py writes, reads a changed tree as red, and keeps the file's line
  endings, mode and symlink; `advisories` skips a `- none` item; `review.patch` adds `--text --no-color` (REQ-V270-01
  amended). `orchestrator/review.py`'s patch has the same `-diff` gap: filed, not changed here. Round 3: the Review
  block puts a bare `none` under the blocker and Advisories headings (the bar reads an empty blocker heading as an open
  blocker), and the `--since` refusal covers any review not CLEAN; REQ-V270-01 to 03 amended to match the code.
- [x] 2 **Story follow-up body.** `inspection.py follow-up`: merged task PRs' advisories and the Out of scope, one body · after: 1 — [REQ-V270-05]
  Touches: `kit/scripts/inspection.py` (`follow_up`, `main`), `tests/inspection_test.py` (its fake gh), `docs/reference.md`
  (one line). No shell: section 33d runs the file.
  Goal: the story's follow-up issue is assembled from the PRs, in any repo, under an App token too (REST only)
  Read: design.md `follow-up`, Q3; `tests/track_test.py` (the fake gh pattern); #647 (the target shape); `kit/scripts/track.py` (`file`)
  Do: red first: the follow-up cases fail (unknown mode); then the mode. Trust layer: built by hand on deep; deep adversarial review
  Verify: `python3 tests/inspection_test.py` exits 0; `python3 kit/scripts/inspection.py follow-up --repo natsaros7/specter
  --integration story/operations-manager/integration --feature v260-operations-manager --requirements
  .specs/features/v260-operations-manager/requirements.md` run once by hand, compared with #647 in the PR (what it found,
  what #647 has that no review wrote under Advisories); then the full gates through `gates.py --head`
  Built 2026-12-27 (#650): `kit/scripts/inspection.py` (`follow_up`, `pulls`, `out_of_scope`, `cut`; `advisories` takes
  rows), `tests/inspection_test.py` (4 cases, a fake gh that prints one array per page), `docs/reference.md`. The Verify
  run on v260 found its 8 merged PRs and the 5 Out of scope bullets, and no advisory: every v260 review kept its open
  items in Notes ("Carried from ..., still open"), so all 12 review and environment items of #647 came from Notes or the
  live proof, none from an `### Advisories` part. Deviation: `--json` prints JSON with `count` 0 when there is nothing
  to file (the factory step reads the count), and the plain form prints `follow-up: none`.
  Deep review round 1 (BLOCKED): an item starting with `<!--` or `<textarea` opened an HTML block that hid the rest of
  the issue; now escaped (`unblock`). Also: an empty gh reply exits 2, a prose Out of scope gives a pointer item, a
  fence's `#` line ends nothing, a `None` bullet is no item; 8 cases, 31 mutants red. Round 2 (BLOCKED): a `<` after a
  list or quote marker still opened one, and an unclosed `<details>` mid-line would fold the rest; every `<` outside a
  code span is now `&lt;`, titles too, and the Out of scope is read through `ready.walk` (fences as CommonMark has
  them, comments skipped, a pointer when the walk stops first); checked with pandoc; 17 more mutants.
- [x] 3 **Factory review depth and scope.** The label picks the runner; a fix round reviews the fix diff and the open blockers · after: 1 — [REQ-V270-06] [REQ-V270-07]
  Touches: `orchestrator/review.py` (`tier`, `review`), `orchestrator/dispatch.py` (`dispatch`, `dispatch_once`, `usage`:
  a runner override), `orchestrator/prompts/inspector.md` (`{depth}`, `{scope}`), `orchestrator/assemble.py` (`pr`: the
  model that ran), `orchestrator/config.example.json` and `orchestrator/config.container.example.json`
  (`runners.inspector` on Sonnet), `orchestrator/README.md`, new `orchestrator/tests/review_depth_test.py` (review_test.py is at its size budget).
  Shell, the controller: `orchestrator/tests/sections/review.sh`, the o5 case that expected the `decision` halt now
  expects the planner runner's dispatch and its `- reviewer:` line; one o5 case for a non-deep planner still halting.
  Goal: a factory review runs at the label's depth with no halt, and a fix round pays for a review of the fix
  Read: design.md The factory review, Q1, Q2; `orchestrator/review.py#tier`; `orchestrator/review.py#review`;
  `orchestrator/dispatch.py#dispatch_once`; `orchestrator/task.py#to_green`; the o5 section
  Do: red first: the new `review_test.py` cases fail; then the runner choice and the scope. Every new guard line carries
  its `# guard: ORCH_SELFTEST_ONLY=o5` tag. Name in the PR each `parse_review` and tripwire check the change leaves
  untouched. Trust layer: built by hand on deep; deep adversarial review
  Verify: `python3 -B orchestrator/tests/review_depth_test.py` exits 0; `python3 tests/org_check.py --root . --config
  orchestrator/config.example.json` exits 0; `sh tests/gates.sh --docker --only G6` exits 0 with the controller's lines
  in; then the full gates through `gates.py --head`
- [x] 4 **Story follow-up in the factory.** One issue per story at `close`; task runs file none; the seat on paper · after: 2, 3 — [REQ-V270-08] [REQ-V270-09]
  Touches: new `orchestrator/follow_up.py` (`Inspection.follow_up`), `orchestrator/organize.py` (the mixin in
  `Organizer`'s bases), `orchestrator/story_pr.py` (`close`: one call, the section 6 line), `orchestrator/publish.py`
  (`follow_up` removed, `opened`, `finish`), `orchestrator/resume.py` (`recover` docstring), `orchestrator/assemble.py`
  (`summary`), new `orchestrator/tests/inspection_test.py`, `orchestrator/README.md`, `kit/roles/README.md`,
  `kit/roles/inspection-manager.md`, `kit/docs/review-loop.md` (steps 3 and 4), `kit/playbooks/final-pr.md`,
  `kit/docs/org-chart.html`, `docs/design/docs_diagrams.py` and the org chart it renders, `CHANGELOG.md`.
  Shell, the controller: `orchestrator/tests/sections/publish.sh`, one line at o15's head running
  `python3 -B "$O/tests/inspection_test.py"`; every case that asserts the per-task follow-up issue now checks that a task
  run creates none and posts no follow-up link comment on its PR (`publish.sh` o15 lines 87-88): o15 (main, `big`, `flag`),
  o16c, o16f, o16g (find them with `grep -n follow sections/publish.sh`); `orchestrator/tests/sections/reconcile.sh`, o17b
  the same for the adopted PR (its issue count and the PR's link comment). Their follow-up coverage moves: the
  advisory screen to `inspection_test.py` (REQ-V270-08), the line-end cut to `tests/inspection_test.py` (REQ-V270-05,
  task 2); o15 `big` keeps its PR-body cut.
  Goal: the maintainer reads one follow-up issue per story, linked from the story PR, and no per-task issues
  Read: design.md The story follow-up in the factory, Q3; `orchestrator/story_pr.py#close`; `orchestrator/publish.py`'s `follow_up` (removed here);
  `orchestrator/platform_gh.py` (`find_issue`, `create_issue`, `find_comment`, `post_comment`, and `api`'s guard); v260's
  `Operations.track` (the child it copies)
  Do: red first: `inspection_test.py` fails (no module); then the step, the removal and the docs. The maintainer runs
  `/writing-for-agents` on the cards. Built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/inspection_test.py` exits 0; the REQ-V270-09 greps; `sh tests/gates.sh --docker
  --only G4` and `--only G6` exit 0; then the full gates through `gates.py --head`
  Built 2026-12-27 (#650): `orchestrator/follow_up.py` (`Inspection.follow_up`), `organize.py` (the mixin), `story_pr.py`
  (`close`: the call after `tip_gates`, the line in section 6), `publish.py` (`follow_up` removed), `task.py`, `resume.py`,
  `assemble.py`, `kitload.py` (`KIT_SURFACE` gains `scripts/inspection.py`: the failure line names the project's copy),
  `orchestrator/tests/inspection_test.py` (6 cases, the real kit script against a fake gh), o15 (its head, main, `big`,
  `flag`), o16c, o16f, o16g and o17b, the cards and docs, the org chart regenerated. Deviation: the module is
  `follow_up.py`, not `inspection.py`, because kitload puts kit/scripts first on sys.path, where the kit's `inspection.py`
  would shadow it. o15 `flag` now checks that the PR body carries nothing unscreened; the screen of the story's issue is
  `inspection_test.py`'s.
  Folded in #883: `review.py#Review.patch` writes the review and fix patches with `--text --no-color`, so a `-diff`
  attribute in the change never hides its code (`review_depth_test.py` PatchTest, against a real git).
  Deep review round 1 (BLOCKED): o16g read the line-end cut from the per-task issue this task removes; it now reads
  it from the PR body (`record.screened`, the same cut). Also: tests for a tip without requirements.md, the child's
  timeout (its line no longer carries the argv's local paths) and `-I` (a user-site hook never loads); the hand line
  says to file the output with `track.py file`; #898 holds two older diffs without `--text`.
  Card pass 2026-12-28: the maintainer ran `/writing-for-agents`. The seat line and the roster's paragraph now point at
  the card's Out list, the one place that names the tool's modes, and the seat drops its history notes; it lands with
  task 5's PR.
- [x] 5 **Proof on this story's PRs.** Briefs, scoped re-reviews, gates lines and the follow-up issue by the tool; hand steps counted · after: 4 — [REQ-V270-10]
  Touches: new `docs/evals/<date>-v270-inspection-proof.md`; the story's follow-up issue (filed with `track.py file`);
  `kit/scripts/inspection.py` and `tests/inspection_test.py` (`follow-up --pr`: this story's task PRs went to `main`, with
  no integration branch to read; added 2026-12-28).
  Goal: the five hand steps of #650 go to 0 on a real story, shown with the commands and their output
  Read: the task PRs of this story; #647 and #649 (the hand baseline); `docs/evals/2026-12-11-v210-organizer-live.md` (the eval layout)
  Do: per task PR, record the depth line, the rounds and per re-review the fix-diff and full-diff line counts; run
  `inspection.py follow-up` on the integration branch and file it; list each step still done by hand, with who and why
  Verify: the eval's table; the follow-up issue's link; no hand-written follow-up issue for this story
  Built 2026-12-28 (#650): `docs/evals/2026-12-28-v270-inspection-proof.md`; the follow-up issue #902, assembled by
  `follow-up --pr 762,881,887,896` and filed by `track.py file`; `inspection.py` (`follow-up --pr`, 5 mutants red),
  `tests/inspection_test.py` (1 case), `docs/reference.md`, `kit/playbooks/final-pr.md`. The five hand steps are tool
  steps on #887 and #896; #762 (task 3) merged before the tool existed, so REQ-V270-10 is not met for it; five named
  hand steps remain (the eval's table). Found on the way: an advisory written both as a
  row and under `### Advisories` is listed twice (#903).
- [x] 6 **The story PR to `main`, summary first.** The proof as Evidence; Q1 to Q3 as decided; the maintainer merges it · after: 1, 2, 3, 4, 5 — [REQ-V270-11]
  Built 2026-12-28 (#650): no story PR. Specter's task PRs go to `main` one by one, each through the bar, so the
  story branch was never cut and the story is the sum of #762, #881, #887, #896 and #905. The proof sits in task 5's
  eval and the follow-up issue #902. REQ-V270-11 held at every merge: `git diff --stat <merge>^1 <merge>` over the bar,
  trust-check and gate-container files (and `orchestrator/route.py`) is empty for all five, and each merged with its
  gates green at its head. This PR closes #650.
