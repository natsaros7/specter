# Retro 5: proposed issues and comments (final, after the board; not filed)

The final set after the board pass. Five new issues, and comments on existing issues where one fits. Each new issue has the
shape of #508 (Goal, Why, Done when, Parent). Labels: `retro` plus a type. Before filing, search once more for an existing
issue (`gh issue list --state all --search "<words>"`). The lens files cited below are in this folder.

Milestones: 0.14.0 holds only what cuts cost in the next two stories (v240 #539, v210 #331) or guards the v210 live proof
(#475). Everything else goes to 1.0 with its reason.

## New issues

### A. `track.py --stale`: in-progress work that has gone silent (theme 1). Milestone 0.14.0
Labels: `retro`, `enhancement`. Parent: #508.

**Goal:** the controller learns within one checkpoint that a worker has gone quiet, without waiting for a message.

**Why:**
- #508 12-10 16:18Z: three builders (v200 task 8, #502, v210 task 3) idled about 7 h each; nothing arrived, so nothing
  looked wrong. #508 12-11 09:20Z: the v200 live-proof builder stalled 3 more times; the v200 eval (Finding 2) records about
  16 h between task 1 and its re-gate.
- #502 waited 24 h from a CLEAN review (12-10 08:21Z) to its merge (12-11 08:14Z); no PR merged for 16 h 35 min
  (`operations.md`).
- Working rule 16 (retro 2) asks for a sign-of-life check at every landing. It failed as prose, so it moves to a tool.
- Raised by the build, operations and maintainer lenses and the draft.

**Done when:**
- [ ] `track.py --stale 45m` lists every open issue in progress whose linked PR, branch and run directory have had no
      activity for longer than the limit (PR `updatedAt`, last push, run-dir mtime), and a PR that is CLEAN at its head but
      unmerged for longer than the limit; it exits 1 when it lists anything.
- [ ] The landing audit (`merge_bar.py`) and the controller's checkpoint step both run it.
- [ ] A planted case: an in-progress issue with a 2 h old PR turns it red; a fresh one stays green.
- [ ] Builder briefs say: wait in the foreground on your rc file; never end a turn with a run in flight.

### B. Status on a clock: a digest at every landing and checkpoint (theme 2). Milestone 0.14.0
Labels: `retro`, `enhancement`. Parent: #343.

**Goal:** the maintainer reads where things stand without asking, and every ask to him can be done as written.

**Why:**
- 19 status questions on #76 in the window (`inputs/retro5-inputs.md` section 3); a stop at a checkpoint took 7 messages
  and 46 min on 12-09.
- The 12-11 ask list needed a second round: "run writing-for-agents - give me exact command on that ... do it please i dont
  know how to do it manually" (#76 12-11 11:33Z, `maintainer.md`).
- Retro 1's board (what the maintainer sees) and retro 4's board (the board cannot say what he was told) found the same.
  Repeated, so a tool. The controller has posted status on a clock by hand since 12-11 (working rule 4, changed).
- Raised by the maintainer and operations lenses and the draft.

**Done when:**
- [ ] One command (for example `track.py --status`) prints from the tracker alone: merged since the last digest, in flight
      with its last activity (A's data), waiting on the maintainer with the exact command and the default for each ask,
      next on the critical path (#343 P2 row), and the milestone's open/closed count.
- [ ] The controller posts its output on #76 at every landing and every 30 min while the maintainer is in session.
- [ ] Measure: fewer than 5 status questions in the next retro window (19 here).

### C. One gate entry point for agents: the exact head, detached, in the container, mergeable first (themes 3 and 4). Milestone 0.14.0
Labels: `retro`, `enhancement`. Parent: #508.

**Goal:** a gate run counts for the head it was started on, runs where it is fast and honest, and is never spent on a head
that cannot merge.

**Why:**
- Three gate runs voided by edits during the run: retro 4's #384 and #385, the run at 65cc62e
  (`~/.specter-run/v230-t8/gates-65cc62e.out`: "tree changed during gates", "- commit: 2adfdd9"), and #552 at a06c628 on
  12-11 13:00Z (`~/.specter-run/readme/gates-a06c628.out`). The controller has gated in `git worktree add --detach <tmp>
  <sha>` by hand since then (working rule 19, changed).
- #527's full gate run at 3ce71a5 went to a head that conflicted after its sibling #525 merged (#508 12-11 08:39Z).
- Host runs lie and cost: four host selftests at once with false rc=124 (#330 12-07 07:13Z); a builder's pkill on every
  `selftest.sh` (#330 12-08 11:05Z); a container-only G3 failure that passed host runs (#330 12-07 15:18Z); a host G3/G6 run
  of 69 min against about 9 min in a container (v200 eval Finding 1); a story review's host o17 stopped after 20 min
  (`~/.specter-run/v200-close/review-9d2b915.md`, section B). AGENTS.md already says `--docker` is the normal way.
- `kit/scripts/gates.py:187-190` stamps `- commit:` after the run, so a run that straddled a push names the later commit
  (`inspection.md`; `ready.py:190` refuses it, so no leak).
- Raised by the build, operations and inspection lenses and the draft.

**Done when:**
- [ ] One command for agents (for example `tests/gates.sh --head <sha>`) checks the sha out with `git worktree add --detach`
      under `$TMPDIR`, runs `--docker` on the factory Colima profile (#438) when Docker is reachable, and removes the copy; a
      host run of G3 or G6 needs an explicit `--host`.
- [ ] Before it runs, `git merge-tree --write-tree <base> <head>`; a conflict exits with "rebase first" and no gate run.
- [ ] `gates.py` prints the commit taken before the run next to the one after.
- [ ] Planted cases: an edit in the source worktree during a run leaves the verdict valid; a conflicting head is refused.
- [ ] Reviewer briefs cite the controller's gate line and do not re-run G3 or G6 on the host. AGENTS.md's gate paragraph
      follows (the maintainer's file and merge).

### D. A pre-handover check builders run, and the bar enforces (theme 8). Milestone 0.14.0
Labels: `retro`, `enhancement`. Parent: #508.

**Goal:** a builder's PR passes the bar on the first try: its body has the template's exact parts, its own task is ticked,
and its evidence opens for anyone.

**Why:**
- The bar refused #549: "In one line missing", no Evidence section or image; the builder wrote `**One line:**` from a scratch
  brief while `kit/playbooks/final-pr.md:33` says `**In one line:**` (#549 edit history 12:17:35Z to 12:17:52Z).
- `pr_body.py check` flagged "Blocker 1/2/3" at lines 47 to 49 of #547's body, in a delta review's Notes describing fixes
  (`~/.specter-run/v230-t8/review-2adfdd9.md`); the rule reads the whole Review scope (`kit/scripts/pr_body.py:35-38`).
- No merged task line in v210, v220 or v230 was ticked; the v230 page read "0 of 7 tasks done" with 5 merged (#508 12-11
  09:59Z). Only factory-built task PRs tick themselves (#484).
- #547 merged with Evidence pointing at `~/.specter-run/v230-t8/shots/` and "controller to push"; `pr_body.py:33` passes any
  Evidence heading with text; 2 of 60 merged bodies embed an image (`inspection.md`).
- Raised by the build and inspection lenses and the draft.

**Done when:**
- [ ] `pr_body.py skeleton` prints the five summary parts with their exact labels; briefs say to start from it.
- [ ] One pre-handover command runs `pr_body.py check` on the draft body and checks the task's own `tasks.md` line is ticked
      at the head; briefs call it before the handover comment.
- [ ] `merge_bar.py` refuses a task PR whose own `tasks.md` line is unticked (story and spec PRs exempt).
- [ ] The evidence rule accepts an image, a link or a command with its rc, and refuses a bare local path or a "to push"
      promise.
- [ ] The Notes case is decided in the spec (stays strict, or `### Notes` is out of the blocker rule) with its trust trade-off,
      and gets a planted case either way.

### E. A story PR to main names the docs it refreshes (theme 14). Milestone 1.0
Labels: `retro`, `enhancement`. Parent: #507.

**Reason for 1.0:** release #540 refreshes README, the deck, the roadmap and the screenshots in this cycle; the check matters
once stories ship between releases.

**Goal:** README, `docs/overview/` and the screenshots match what is on main when a story merges, not only at release.

**Why:**
- #76 12-11 12:38Z, the maintainer: "... please tell if you updated readme, docs and svgs and all diagrams so its already
  live on the repo". Answer: partly. Retro 4 quoted "actually yeah docs maybe be a little stale. in general...".

**Done when:**
- [ ] `pr_body.py check` on a PR into main from a story branch requires a `Docs:` line naming the README and
      `docs/overview/` files it updated, or "none affected" with a reason.
- [ ] `kit/playbooks/final-pr.md` shows the line.

## Comments on existing issues

### #330 (retro gate): the minimal gate now, and every review round on GitHub (theme 6). Move to 0.14.0
Retro 5 ran 7 days after retro 4 and covered 5 stories and 60 PRs. `### Retro notes` sat in 15 of 60 PR bodies and none after
#449 (12-08 12:04Z), the fourth retro to find rule 9 broken; #508's actions sit in `later` with no box ticked. Review rounds
before the last one live only in `~/.specter-run/*/review-*.md`: #523, #527, #534, #547 and #549 have 0 GitHub reviews, and
this retro rebuilt blocker counts from scratch files (`inspection.md`, `operations.md`). Rule 22's gate half is already
here (from #445). Proposal, the minimal part for 0.14.0:
- `merge_bar.py` refuses a story PR into main when the ledger's newest `## Retro` heading is older than the previous story
  PR merged to main;
- `pr_body.py check` requires `### Retro notes` on story PRs;
- `merge_bar.py` refuses a task PR with no PR comment carrying a `VERDICT:` line, so every review round is posted before
  its fix starts.

### #339 (track.py): the audit is blind to PR cards and to #76 (theme 10). Milestone 0.14.0
`track.py --audit` gave rc 0 at retro time, yet #437, #440 and #446 were merged but not Done, and #492 and #474 sat in
Backlog with live work; `track.py:251` reads issues only (`operations.md`). #76's R3 row said run 3 stopped at task 4 (the
report says 7 of 7), and its Local state named four worktrees that did not exist (`maintainer.md`); the controller
regenerated both at 12:58Z on 12-11. Proposal: the audit also reads PR cards (a merged or closed PR not in Done; a Backlog
issue with an open PR or a registered worktree), and fails when #76's body names a worktree path that `git worktree list`
does not show or a date older than the ledger's newest retro. #76's worktree and open-PR lines are generated, not typed.

### #539 (one look): layout is a checked thing, and the planner reads the design system (theme 5). Milestone 0.14.0 (in the story)
#548 passed two review rounds and a story screenshot found it; `tests/spec_view_proof.py:71-78` shoots at 390 and asserts no
width, its default `--v200-ref` (`:178`) names deleted branches, and no gate runs it (`inspection.md`). #449's SVG text
overflow passed `docs_diagrams.py check`. The v230 spec pointed at `spec_report.py`'s CSS as "the specter tokens" although
`docs/design/style.md` has existed since 12-02, which led to the late task 8 (`planner.md`). Done-when additions for #539:
- every page proof asserts `document.documentElement.scrollWidth <= innerWidth` at 390 and 1280, light and dark, and the
  spec page proof runs in a gate with a default ref that exists;
- `docs_diagrams.py check` fails text wider than its box;
- the planner card and the feature template's "Spec and doc impact" (`kit/templates/feature/design.md:53`) name the
  design system for any UI-facing feature;
- the planned G4 single-palette check stays as written.

### #340 (parallel.md): WIP and disjoint siblings (theme 3). The lint part to 0.14.0, the rest stays 0.15.0
Four stories were open at once on 12-10 and 12-11; v230 tasks 3 and 4 were both `after: 2` and both listed
`kit/scripts/spec_view.py` under Touches, and #527 conflicted (`planner.md`, `build.md`). Proposal: `spec_lint.py` WARNs when
two tasks with no `after:` link between them share a Touches path (cheap, 0.14.0); parallel.md gains the WIP line (one story
to its story PR; parallel builders only inside it), next to its rebase rule.

### #337 (recurring review classes become checks): specs probe their claims (theme 7). Milestone 1.0
Reason for 1.0: the v240 and v210 specs are already written; the next new specs are P3/P4 work. Evidence: the v180 spec's B2
(#437 retro notes), #482 (REQ-V160-01 promising a re-ask the code skips), #456's 8 blockers over three rounds and #457's
block-order blocker, all "the code does not do that" (`planner.md`). Retro 4's top theme was the same class. Also: v230's
Q4 to Q8 were recorded `decided: a 2026-12-10 planner` while the first story-PR body said the maintainer decided Q1 to Q8
(caught by the story review, fixed in 3e84855; `planner.md`). Proposal: a "Claims checked against code" block in the design
template (claim, command, result) with a `spec_lint` WARN when it is missing; `spec_lint` FAILs a "today" line without a
resolving cite; an "Untrusted text and paths" row with three standing questions; the story-PR template takes "decided by"
from `design.md`, never from memory.

### #135 (red then green as executed facts): tests that cannot fail, and fakes that accept anything (theme 9). Milestone 1.0
Reason for 1.0: it must hold before the real-repo run (P4) grades code tasks. Evidence: #547's two tests that could not fail
(mutation-proven), #427's vacuous red assertion, #439's provenance case green at the base by luck, #441's fake answering
`issue(number:)` for any number (a CLEAN review missed the regression), #428's first-parent bug past four reviews with no
real pulled-base fixture. Red first is stated in 35 of 60 bodies but replayed by nothing (`build.md`, `inspection.md`).
Retro 3 found four such tests (#334). Proposal: the bar replays the new or changed tests at the red commit the builder names
and requires a failing rc; one shared gh fake for kit tests that fails on an unexpected call.

### #338 (measure what the ladder claims): calibrate the factory's Inspector (theme 12). Milestone 1.0
Reason for 1.0: before the real-repo run (P4). R3 run 3's deliveries were graded by the factory itself (report finding 1),
six of seven were Markdown, and the human-style reviews this sprint caught classes the Inspector has never been shown to
catch (`inspection.md`). Proposal: plant five defects on a fixture repo (a vacuous test, an assertion no mutation breaks, a
spec-versus-code disagreement, an unescaped untrusted string, an overflow); the Inspector blocks at least four; the result
goes in a run report.

### #306 (home paths): widen to text posted to GitHub (theme 11). Milestone 1.0
Reason for 1.0: rule 13 (changed) covers the session now; the check matters before the factory posts on a foreign repo.
Home paths reached public text four times: #459, #485 and two verbatim quotes on #76 (edited to `~/` on 12-11; the edit
history keeps the old text). Untrusted text reached output raw in #501 and #485. Proposal: the path rule runs on every body
the session or a station posts (a `post` helper refusing `/Users/<name>/`, `/home/<name>/`, `/private/tmp/claude-*`).

### #343 (operating model): one decision for the maintainer (theme 13)
Docs and spec PRs to main waited on a ping he did not see: #440 ready 12-08 09:31Z, merged 12-09 07:32Z (22 h); #446 20 h;
both merged seconds after "Merge #440 and #446 - what are you waiting for then. merge them,. i approve" (`maintainer.md`).
Merges to main are on his reserved list. Options: (a) docs, spec and prompt PRs to main merge at the bar like task PRs; code,
rules and releases stay his (recommended); (b) keep his merge, but they go in the status digest's "waiting on you" with the
exact command; (c) no change.

## Parked (no issue; a comment where named)
- Advisory batches in `later` never come back (#399, #450, #481, #536; one, the dead proof ref, already bit): a trigger per
  batch, for gate inspection #551 (`inspection.md`).
- `mergedBy` is the maintainer's account on every PR to main, so his own merges cannot be told from those on his word
  (`maintainer.md`): a line in #343's decision record when option (a) above is chosen.
- A weekly sweep of `~/.specter-run` scratch dirs and ended detached worktrees (`operations.md`): with C's cleanup.
- Session and builder cost unrecorded, so wall-time losses cannot be priced (`build.md`, `operations.md`): already #401 (1.0).
