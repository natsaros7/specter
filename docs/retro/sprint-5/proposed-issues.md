# Retro 5: issues and comments (final, after the board and the efficiency steer; filed 2026-12-11)

The final set after the board pass and the maintainer's steer of 2026-12-11: "the goal is to facilitate feature
implementation with as little stops as possible and review as possible via correct specs and upfront planning. to the goal
is efficiency and 100x productivity." Every action below says what it removes ("Removes:"), with this sprint's count. Actions
are ordered by that rule: upfront quality on the spec side first, then automation that replaces a manual step, then the rest.
An action that only added a gate was cut or folded (#558 into #555; #330's three refusals became automation).

New refusals in the whole set: **2**, each preventing rework: #556 does not start a gate run on a head that cannot merge, and
#135 does not let a test that passes at its red commit through. Every other check reports or fixes; it does not block.

Filed with `track.py file`, each new issue a sub-issue of #343; the comments are posted on each issue named. The lens files
cited are in this folder. Milestones: 0.14.0 holds what cuts stops in the next two stories (v240 #539, v210 #331); the rest
goes to 1.0 or later (unscheduled), revisit at the 1.0 plan, with its reason.

## 1. Spec side: correct specs and upfront planning

### #337 (recurring review classes become checks): specs probe their claims. Moved to 0.14.0 (the template part)
**Removes:** spec review rounds of the "the code does not do that" kind: up to 6 blocked rounds this sprint (#456 3, #457 1,
#482 1, v180 B2 1; 8 + 3 + 1 + 1 blockers).
Evidence: the v180 spec's B2 (#437 retro notes), #482 (REQ-V160-01 promising a re-ask the code skips), #456's 8 blockers over
three rounds and #457's block-order blocker (`planner.md`). Retro 4's top theme was the same class. v230's Q4 to Q8 were
recorded `decided: a 2026-12-10 planner` while the first story-PR body said the maintainer decided Q1 to Q8 (caught by the
story review, fixed in 3e84855). Proposal, now, for the v240 spec being written: a "Claims checked against code" block in the
design template (claim, command, result) that the planner fills before review, with a `spec_lint` WARN when it is empty; an
"Untrusted text and paths" row with three standing questions; the story-PR body takes "decided by" from `design.md`. Later
(1.0): a "today" line without a resolving cite becomes a FAIL once the WARN has run clean on two specs.

### #539 (one look): the planner reads the design system, and visual REQs carry a scripted acceptance. Milestone 0.14.0 (in the story)
**Removes:** the late restyle and the screenshot-found regression: 1 extra task (#547, 3 blockers in round 1), 1 story PR back
to draft (#537 11:28Z), 1 fix PR with 2 rounds (#549).
Evidence: the v230 spec pointed at `spec_report.py`'s CSS as "the specter tokens" though `docs/design/style.md` existed since
12-02 (`planner.md`). #548 passed two review rounds; `tests/spec_view_proof.py:71-78` shoots at 390 and asserts no width, its
default `--v200-ref` (`:178`) names deleted branches, and no gate runs it (`inspection.md`). #449's SVG text overflow passed
`docs_diagrams.py check`. Done-when additions: the planner card and the feature template's "Spec and doc impact"
(`kit/templates/feature/design.md:53`) name the design system for any UI-facing feature; a visual REQ names one scripted
acceptance (`scrollWidth <= innerWidth` at 390 and 1280, light and dark), which the page proof asserts in a gate with a default
ref that exists; `docs_diagrams.py check` fails text wider than its box; the planned G4 palette check stays.

### #340 (parallel.md): sibling tasks own disjoint files. Moved to 0.14.0
**Removes:** gate runs spent on heads that conflict, and the rebase after: 1 full gate run this sprint (#527 at 3ce71a5).
Evidence: v230 tasks 3 and 4 were both `after: 2` and both listed `kit/scripts/spec_view.py` under Touches (`planner.md`,
`build.md`). Proposal: `spec_lint.py` WARNs at plan time when two tasks with no `after:` link share a Touches path, so the
planner chains them before any builder starts; parallel.md gains the WIP line (rule 24) next to its rebase rule.

## 2. Automation that replaces a manual step

### C (#556). One gate entry point for agents: the exact head, detached, in the container, mergeable first. Milestone 0.14.0
**Goal:** a gate run counts for the head it was started on, runs where it is fast and honest, and is never spent on a head
that cannot merge.

**Removes:** voided gate runs (3: retro 4's #384/#385, 65cc62e, #552 at a06c628), slow and false host runs (69 min against
about 9 in a container; o17 stopped after 20 min; false rc=124), reviewers re-running suites, and the controller's manual
`git worktree add --detach` step.

**Why:**
- `~/.specter-run/v230-t8/gates-65cc62e.out` and `~/.specter-run/readme/gates-a06c628.out` both read "tree changed during
  gates"; the controller now gates in a detached worktree by hand (working rule 19).
- #527's full gate run at 3ce71a5 went to a head that conflicted after its sibling #525 merged (#508 12-11 08:39Z).
- Host runs: four selftests at once with false rc=124 (#330 12-07 07:13Z); a builder's pkill on every `selftest.sh` (#330
  12-08 11:05Z); a container-only G3 failure that passed host runs (#330 12-07 15:18Z); a host G3/G6 run of 69 min against
  about 9 min in a container (v200 eval Finding 1); a story review's host o17 stopped after 20 min
  (`~/.specter-run/v200-close/review-9d2b915.md`, section B).
- `kit/scripts/gates.py:187-190` stamps `- commit:` after the run (`inspection.md`).

**Done when:**
- [ ] One command for agents (for example `tests/gates.sh --head <sha>`) checks the sha out with `git worktree add --detach`
      under `$TMPDIR`, runs `--docker` on the factory Colima profile (#438) when Docker is reachable, and removes the copy; a
      host run of G3 or G6 needs an explicit `--host`.
- [ ] Before it runs, `git merge-tree --write-tree <base> <head>`; a conflict exits "rebase first" with no gate run (the one
      refusal here: it saves a full run).
- [ ] `gates.py` prints the commit taken before the run next to the one after.
- [ ] Planted cases: an edit in the source worktree during a run leaves the verdict valid; a conflicting head is refused.
- [ ] Reviewer briefs cite the controller's gate line instead of re-running G3 or G6. AGENTS.md's gate paragraph follows (the
      maintainer's file and merge).

### D (#557). A pre-handover command that makes the bar pass on the first try. Milestone 0.14.0
**Goal:** a builder's PR passes the bar on the first try: the body has the template's exact parts, its own task is ticked,
and its evidence opens for anyone, all done by one command before the handover, not found by the bar or a reviewer.

**Removes:** bar bounces and hand fixes: #549's refusal and body patch, #547's reword, and the hand-ticking of three stories'
tasks in close commits (v230 `1e11b7f`, and v210/v220 still unticked).

**Why:**
- The bar refused #549: "In one line missing", no Evidence; the builder wrote `**One line:**` from a scratch brief while
  `kit/playbooks/final-pr.md:33` says `**In one line:**` (#549 edit history 12:17:35Z to 12:17:52Z).
- `pr_body.py check` flagged "Blocker 1/2/3" at lines 47 to 49 of #547's body, in a delta review's Notes describing fixes
  (`~/.specter-run/v230-t8/review-2adfdd9.md`; the rule at `kit/scripts/pr_body.py:35-38`).
- No merged task line in v210, v220 or v230 was ticked; the v230 page read "0 of 7 tasks done" with 5 merged (#508 12-11
  09:59Z). Factory-built task PRs tick themselves (#484); hand-run builders were never asked.
- #547's Evidence pointed at `~/.specter-run/v230-t8/shots/` with "controller to push"; 2 of 60 bodies embed an image.

**Done when:**
- [ ] `pr_body.py skeleton` prints the five summary parts with their exact labels; briefs start from it.
- [ ] One pre-handover command: ticks the task's own `tasks.md` line if it is not ticked (and commits it), pushes local
      screenshots to the `evidence` branch and writes their links into the body, then runs `pr_body.py check`; briefs call
      it before the handover comment.
- [ ] The Notes case is decided in the spec (stays strict, or `### Notes` is out of the blocker rule), with its trust
      trade-off and a planted case.
- No new refusal: the bar's body check already exists; this makes it pass the first time.

### A (#554). `track.py --stale`: in-progress work that has gone silent. Milestone 0.14.0
**Goal:** the controller learns within one checkpoint that a worker has gone quiet, without waiting for a message.

**Removes:** idle hours and the maintainer's "where are we": three builders about 7 h each on 12-10, three more stalls on 12-11,
about 16 h inside the v200 proof, #502's 24 h from CLEAN to merge, #440/#446's 20 to 22 h.

**Why:**
- #508 12-10 16:18Z and 12-11 09:20Z; v200 eval Finding 2; #502 CLEAN 12-10 08:21Z, merged 12-11 08:14Z (`operations.md`).
- Docs PRs to main that were the controller's to merge waited on a ping (#440, #446; `maintainer.md`).
- Working rule 16 (retro 2) failed as prose.

**Done when:**
- [ ] `track.py --stale 45m` lists every in-progress issue whose PR, branch and run directory are quiet past the limit (PR
      `updatedAt`, last push, run-dir mtime), and every PR CLEAN at its head but unmerged past the limit, with the next action
      for each (ping, merge, re-brief). It reports; it blocks nothing.
- [ ] The controller's checkpoint step runs it and acts on each line.
- [ ] A planted case: an in-progress issue with a 2 h old PR is listed; a fresh one is not.
- [ ] Builder briefs: wait in the foreground on your rc file; never end a turn with a run in flight.

### B (#555). Status on a clock: a digest that answers before the maintainer asks. Milestone 0.14.0
**Goal:** the maintainer reads where things stand without asking, and every ask to him can be done as written.

**Removes:** status questions (19 this sprint), stop negotiations (7 messages on 12-09), re-asked asks (12-11 11:33Z), and
the hand-written status replies; it also takes over #558's job (docs that lag merged stories) as one more digest line.

**Why:**
- 19 status questions on #76 (`inputs/retro5-inputs.md` section 3); "where are we? have you completed it?" (12-11 12:17Z).
- "run writing-for-agents - give me exact command on that ... do it please i dont know how to do it manually" (12-11 11:33Z).
- "... please tell if you updated readme, docs and svgs and all diagrams so its already live on the repo" (12-11 12:38Z).
- Retro 1 and retro 4 boards found the same.

**Done when:**
- [ ] One command (for example `track.py --status`) prints from the tracker alone: merged since the last digest, in flight with
      its last activity (#554's data), waiting on the maintainer with the exact command and the default for each ask, next on
      the critical path (#343 P2 row), the milestone's open/closed count, and the merged stories README and `docs/overview/`
      do not mention yet.
- [ ] The controller posts its output on #76 at every landing and every 30 min while the maintainer is in session.
- [ ] Measure: fewer than 5 status questions in the next retro window (19 here).

### #339 (track.py): #76's state lines are generated, and the audit sees PR cards. Milestone 0.14.0 (reopened)
**Removes:** hand edits of #76 (regenerated by hand at 12:58Z on 12-11) and the corrections a fresh session needs (#76 named
four worktrees that did not exist and an R3 row the run 3 report contradicts), plus 5 cards moved by hand (#437, #440, #446,
#492, #474).
Proposal: generate #76's worktree, open-PR and R3 lines from `git worktree list`, `gh pr list` and the newest eval; the audit
reads PR cards (a merged PR not in Done; a Backlog issue with an open PR) and moves them itself where the target is
unambiguous, reporting the rest.

### #330 (retro gate): the retro's inputs collect themselves. Milestone 0.14.0
**Removes:** the retro's manual collection (this one rebuilt PR counts, walls and blocker counts from 60 bodies, PR comments
and scratch review files), and the reconstruction of review rounds that live only in `~/.specter-run/*/review-*.md` (#523,
#527, #534, #547 and #549 have 0 GitHub reviews).
Proposal, with no new refusal: `pr_body.py fill` posts each review round as a PR comment when it writes the Review block; the
agent's `### Retro notes` are copied from its report by the same fill; a `retro_inputs.py` builds the Numbers table of the
next entry (PRs, walls, blockers per round, body hygiene, audit rc) from GitHub alone; the status digest (#555) says "retro
due" when a story has merged since the newest ledger entry. The refusing gate (#330's original scope) waits for evidence that
the automation is not enough.

## 3. The rest, later (unscheduled), revisit at the 1.0 plan

### #135 (red then green as executed facts): the bar replays the red commit. Milestone later (unscheduled), revisit at the 1.0 plan
**Removes:** the reviewers' hand mutation runs (#547's two mutations, #534's eight) and the review rounds that found tests
which could not fail (#547 round 1, #427, #439, #441). One refusal, which prevents shipping a test that guards nothing.
Why later: it must hold before the real-repo run (P4) grades code tasks. Proposal: the bar replays the new or changed tests
at the red commit the builder names and requires a failing rc; one shared gh fake for kit tests that fails on an unexpected
call (#441's fake answered any number; #428 had no real pulled-base fixture).

### #338 (measure what the ladder claims): calibrate the factory's Inspector. Milestone later (unscheduled), revisit at the 1.0 plan
**Removes:** human review of factory output once the Inspector is shown to block planted defects. R3 run 3's deliveries were
graded by the factory itself (report finding 1), and this sprint's human-style reviews caught classes the Inspector was never
shown (`inspection.md`). Why later: before the real-repo run (P4). Proposal: five planted defects on a fixture repo; the
Inspector blocks at least four; the result goes in a run report.

### #306 (home paths): posted text is rewritten, not refused. Milestone later (unscheduled), revisit at the 1.0 plan
**Removes:** review blockers on home paths (#459, #485) and hand edits of public comments (two on #76, 12-11). Why later:
rule 13 (changed) covers the session now; the helper matters before the factory posts on a foreign repo. Proposal: one `post`
helper used by the session and the stations rewrites `/Users/<name>/`, `/home/<name>/` and `/private/tmp/claude-*` to `~/` or
`<scratch>` before posting, and reports what it changed.

## Cut or folded
- **#558** (a story PR to main names the docs it refreshes): a new refusal that removed no work. Closed as folded into #555,
  whose digest lists the merged stories README and `docs/overview/` do not mention yet; release #540 refreshes them this cycle.
- **#330's three refusals** (no story PR without a retro, required retro notes, required VERDICT comment): replaced by the
  automation above.
- **#557's tick refusal and evidence refusal**: replaced by the pre-handover command that ticks and pushes for the builder.

## Theme 13 is a broken existing rule, not a new decision
Docs, spec and prompt PRs to main already merge at the bar on the controller's authority (#343 merge model and #76, since
12-04). #440 (22 h) and #446 (20 h) waited on a ping instead and merged seconds after "Merge #440 and #446 - what are you
waiting for then. merge them,. i approve" (`maintainer.md`). No issue: #554 lists a PR that is CLEAN at its head but unmerged
past the limit, and the ledger's Check at retro 6 counts such waits.

## Parked (no issue)
- Advisory batches in `later` never come back (#399, #450, #481, #536; one, the dead proof ref, already bit): a trigger per
  batch, for gate inspection #551 (`inspection.md`).
- `mergedBy` is the maintainer's account on every PR to main (`maintainer.md`): the merge comment names who merged and on
  whose word.
- A weekly sweep of `~/.specter-run` scratch dirs and ended detached worktrees (`operations.md`): with #556's cleanup.
- Session and builder cost unrecorded (`build.md`, `operations.md`): already #401 (1.0).
