# Retro 5: proposed issues and comments (draft, not filed)

The facilitator's proposals from the draft, before the board. Nothing here is filed yet. Each entry has the shape of
#508 (Goal, Why, Done when, Parent). Labels: `retro` plus a type. The board pass may merge, drop or re-home any of them.
Before filing, search once more for an existing issue (`gh issue list --state all --search "<words>"`).

## New issues

### A. `track.py --stale`: in-progress work that has gone silent (pain 1)
Labels: `retro`, `enhancement`. Parent: #508. Milestone: 0.14.0 (it guards the v210 live proof).

**Goal:** the controller learns within one checkpoint that a worker has gone quiet, without waiting for a message.

**Why:**
- #508 12-10 16:18Z: three builders (v200 task 8, #502, v210 task 3) idled about 7 h each. Nothing arrived, so nothing
  looked wrong.
- #508 12-11 09:20Z: the v200 live-proof builder stalled 3 times, each right after its own background run finished.
- Working rule 16 (retro 2) asks for a sign-of-life check at every landing. It has failed as prose, so it moves to a tool.

**Done when:**
- [ ] `track.py --stale 45m` lists every open issue in progress whose linked PR, branch and run directory have had no
      activity for longer than the limit (PR `updatedAt`, last push, run-dir mtime), and exits 1 when there is one.
- [ ] The landing audit (`merge_bar.py`) prints its result.
- [ ] A planted case: an in-progress issue with a 2 h old PR turns it red; a fresh one stays green.
- [ ] Builder briefs say: wait in the foreground on your rc file, never go idle with work in flight.

### B. A status digest at every landing (pain 2)
Labels: `retro`, `enhancement`. Parent: #343. Milestone: 0.14.0.

**Goal:** the maintainer reads where things stand without asking.

**Why:**
- 19 status questions from the maintainer on #76 over four working days (12-07, 12-08, 12-09, 12-11; list in
  `retro5-inputs.md` section 3), among them "where are we? have you completed it?" and "so so is the visual revamp in
  yet?".
- On 12-09, stopping at a checkpoint took 7 messages (08:56Z to 09:42Z): nothing showed what was in flight.
- Retro 1's board asked for a definition of done for what the maintainer sees; retro 4's board found the board cannot say
  what he was told. Repeated, so it is a tool, not a rule.

**Done when:**
- [ ] One command (for example `track.py --status`) prints, from the tracker alone: merged since the last digest, in
      flight with its last activity, waiting on the maintainer, next on the critical path (#343 P2 row), and the current
      milestone's open/closed count.
- [ ] The controller posts its output as one comment on #76 at every landing and every checkpoint, and the digest
      lists any in-flight run, agent or unpushed branch, so "stop" can be answered from it.
- [ ] Measure: the status questions in the next retro window, against 19 here.

### C. Gates per head in a detached copy, and a merge pre-check (pain 5)
Labels: `retro`, `enhancement`. Parent: #508. Milestone: 0.14.0.

**Goal:** a gate run counts for the head it was started on, whatever happens in the worktree meanwhile, and no gate run is
spent on a head that cannot merge.

**Why:**
- A gate run started at 65cc62e (#547) overlapped the fixer's push of 2adfdd9 and reported "tree changed during gates"
  (`~/.specter-run/v230-t8/gates-65cc62e.out`, `kit/scripts/gates.py:187`), so it did not count.
- 12-11 13:00Z: the controller gated #552 at a06c628 inside the README builder's worktree while the builder fixed review
  blockers there; `~/.specter-run/readme/gates-a06c628.out` reports "tree changed during gates" and "- commit: cb67838".
  The controller now runs gates in `git worktree add --detach <tmp> <sha>` by hand.
- With retro 4's #384 and #385 that is three occurrences; working rule 19 has not held as prose.
- #508 12-11 08:39Z: #527's full gate run at 3ce71a5 was spent on a head that conflicted with the integration branch
  after its sibling #525 merged.

**Done when:**
- [ ] `gates.py --head <sha>` (or the queue that calls it) checks the sha out with `git worktree add --detach` under
      `$TMPDIR`, runs there, and removes the copy; edits to the working worktree cannot change its result.
- [ ] Before queuing, it runs `git merge-tree --write-tree <base> <head>` and refuses with "rebase first" on a conflict.
- [ ] Planted cases: an edit in the source worktree during a run leaves the verdict valid; a conflicting head is refused
      with no gate run.
- [ ] Working rule 19 is retired in favour of the tool.

### D. Gate suites run in the factory container; host runs only on request (pain 6)
Labels: `retro`, `enhancement`. Parent: #508. Milestone: 0.14.0.

**Goal:** no agent runs G3 or G6 on the scanned host by accident, and reviewers cite the controller's gate run instead of
re-running it.

**Why:**
- #330 12-07 07:13Z: four agents' host selftests at once (about 20 processes), false rc=124, 7 orphan processes.
- #330 12-08 11:05Z: a builder stopped its host run with pkill on every `selftest.sh` on the machine.
- #330 12-07 15:18Z: a container-only G3 failure (24 cases) passed every host run.
- A story review's host G6 run of o17 had not finished after 20 min and was stopped (`~/.specter-run/v200-close/review-9d2b915.md`,
  section B); o19 l times out on the host (#508 12-11 11:16Z, #334). Docker G6 passed.
- AGENTS.md already names `--docker` as the normal way. The prose has not held.

**Done when:**
- [ ] `tests/gates.sh` runs `--docker` (on the factory Colima profile, #438) when Docker is reachable, and a host run of G3
      or G6 needs an explicit `--host`.
- [ ] Reviewer briefs: "cite the controller's gate line; do not re-run G3 or G6 on the host".
- [ ] AGENTS.md's gate paragraph follows (the maintainer's file: his merge).

### E. One PR body template for briefs and the bar; the blocker rule and Notes (pain 10)
Labels: `retro`, `bug`. Parent: #506. Milestone: 0.14.0.

**Goal:** a builder's PR body passes the bar on the first try, and a review's Notes can describe fixed blockers.

**Why:**
- The bar refused #549 ("In one line missing"; no Evidence section or image); the builder wrote `**One line:**` (#549
  edit history, 12:17:35Z to 12:17:52Z), while `kit/playbooks/final-pr.md:33` says "**In one line:**". Briefs carry their own copy of the template.
- `pr_body.py check` flagged "Blocker 1/2/3" at lines 47 to 49 of #547's body, in a delta review's Notes that described
  fixes (`~/.specter-run/v230-t8/review-2adfdd9.md`); the controller reworded them. The rule (`kit/scripts/pr_body.py:35-38`, `blocker()` at `:203`) reads any list item
  starting with BLOCKER in the whole Review scope, Notes included.
- Only 2 of 60 merged PR bodies embed an image; #547's screenshots stayed under `~/.specter-run` ("controller to push").

**Done when:**
- [ ] `pr_body.py skeleton` prints the five summary parts with their exact labels; every brief that asks for a PR body says
      to start from it instead of quoting labels.
- [ ] A decision on the Notes case (stays strict, or `### Notes` is out of the blocker rule) with its trust trade-off
      written in the spec; whichever wins gets a planted case.
- [ ] UI PRs: the controller pushes screenshots to the `evidence` branch and embeds them before the bar.

### F. The merge bar refuses a task PR whose own `tasks.md` line is unticked (pain 12)
Labels: `retro`, `enhancement`. Parent: #508. Milestone: 0.14.0.

**Goal:** a merged task is ticked in its spec in the same PR.

**Why:**
- #508 12-11 09:59Z: no merged task line in v210, v220 or v230 was ticked; the v230 page showed "0 of 7 tasks done" with
  5 merged. Under v200 the factory's task PR ticks its own line (#484), but the session's builders were never asked to.

**Done when:**
- [ ] `merge_bar.py` (or `pr_body.py check --pr`) finds the task's line in the feature's `tasks.md` at the head and refuses
      when it is unticked; story and spec PRs are exempt.
- [ ] Planted case: an unticked task PR is refused with no write.
- [ ] Builder briefs: tick your own line in the last commit.

### G. A story PR to main names the docs it refreshes (pain 2)
Labels: `retro`, `enhancement`. Parent: #507. Milestone: 0.14.0.

**Goal:** README, the overview deck, the roadmap and the screenshots match what is on main when a story merges, not only
at release.

**Why:**
- #76 12-11 12:38Z, the maintainer: "... please tell if you updated readme, docs and svgs and all diagrams so its already
  live on the repo". Answer: partly; README, deck, roadmap text, two overview SVGs and screenshots lagged v200 and v230.
- Retro 4 quoted "actually yeah docs maybe be a little stale. in general..."; a repeat, so a check.

**Done when:**
- [ ] `pr_body.py check` on a PR into main from a story branch requires a `Docs:` line in "Not in this PR" or "For you"
      that names the README and `docs/overview/` files it updated, or "none affected" with a reason.
- [ ] The final-PR template (`kit/playbooks/final-pr.md`) shows the line.

## Comments on existing issues

### #330 (retro gate): the minimal check now (pain 3)
Retro 5 ran 7 days after retro 4 and covered 5 stories and 60 PRs; the ledger asks for a retro per wave and per story.
`### Retro notes` sat in 15 of 60 PR bodies and in none after #449 (12-08 12:04Z), the fourth retro to find rule 9 broken.
#508's ten retro actions are in milestone `later` with no box ticked. Proposal: a minimal check before the full gate:
`merge_bar.py` refuses a story PR into main when the ledger's newest `## Retro` heading is older than the previous story PR
merged to main, and `pr_body.py check` requires `### Retro notes` on story PRs. Move #330 (this minimal part) into 0.14.0.

### #539 (one look): every page proof asserts layout (pain 9)
Renders were claims for the third retro running (retro 1 pain 3, retro 4 pain 3). #548: the spec page was 1078 px wide at
390 px and a story screenshot found it; `tests/spec_view_proof.py:71-78` shoots at 390 but asserts nothing about width.
#449: `docs_diagrams.py check` passed overflowing SVG text. Since #539 re-skins every surface, its done-when gains: each
page proof asserts `document.documentElement.scrollWidth <= innerWidth` at 390 and 1280, light and dark, and
`docs_diagrams.py check` fails text wider than its box. The planned G4 single-palette check stays as written.

### #135 (red then green as executed facts): tests that cannot fail (pain 8)
#547's first review found two tests that could not fail (proven by mutation); #427 had a vacuous red assertion; #439's
provenance case passed at the base by luck; #441's fake answered any number, so a CLEAN review missed a regression.
Retro 3 found four such tests (#334). Proposal for the check: the bar finds the task's red commit (the builder's report
names it), runs the new or changed test files there, and requires a failing rc; a test that passes at the red commit is
reported by name.

### #337 (recurring review classes become checks): planned as current, again (pain 4)
The v180 spec stated a resume behaviour the code lacks (B2, #437 retro notes), #482 found REQ-V160-01 promising a re-ask
the code skips, and the v210 spec took three blocked review rounds with 8 blockers, one of them introduced by round 1's
fix (#456). Retro 4's top theme was the same class. Proposal: `spec_lint.py` FAILs a line marked "today" or "current" in a
spec or doc unless it carries a `file:line` or symbol cite that resolves.

### #306 (home paths in tracked files): widen to text posted to GitHub (pain 11)
Home paths reached public text four times in the sprint: #459 (an eval), #485 (a hold comment), and two verbatim maintainer
quotes on #76 (12-09 12:29Z, 12-11 11:23Z; edited to `~/` on 12-11, still in the edit history). Untrusted text reached output raw in #501 and #485. Proposal: the same path
rule runs on every body the session or a station posts (a `post` helper that refuses `/Users/<name>/`, `/home/<name>/`,
`/private/tmp/claude-*`), and rule 13 says a quoted path is shortened to `~/...`.
