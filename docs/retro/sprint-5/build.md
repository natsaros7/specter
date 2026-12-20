# Build lens
Window 2026-12-04T17:42Z to 2026-12-11T13:00Z. Lens: Implementing (what slowed it, code health, whether TDD happened, whether the
Builder had its tools). Sources are cited per line. Journal and gate paths are under `~/.specter-run/`.

## Went well

- **Red first is the norm on code PRs, and it is stated with a base SHA.** Bodies say "Red first: eee3fbf ran 4 failed" (#428), "214b7de
  ran 48 failed, b4d1481 7 failed" (#427), "o17j on the base 676a6ba (red): 1" (#500), "14b on the base 4e7c829 (red)" (#509),
  "o19 m / n on the base d120d23 (red)" (#490). A regex over the 60 merged bodies (`red first`, `ran N failed`, `on the base`,
  `mutation`) matches 35. Of 16 task-level PRs I spot-checked (#408, #409, #411, #413, #447, #448, #452, #454, #455, #460, #480, #482, #484, #490, #500, #509), 15 ship a test file in the diff; #452 (prompt text) ships none.
- **Reviews mutation-proved tests, which caught tests that could not fail.** #547's first review found two star tests that passed
  with the code broken; the fix reports "mutation (a) ... now makes `spec_view_test.py` exit 1 (2 failed)" and "mutation (b) ... exits 1"
  (#547 Notes, `### Review`). #534 mutated a copy of the kit eight ways, each turning the proof red at a named step. #427 retro note:
  "one red assertion was vacuous (`refs/heads/../...` is rc 1 every time)".
- **The factory's Builder delivered code and docs without hand-holding when its tools worked.** R3 run 3: 7 of 7 delivered, 6 of 7 with
  0 fix rounds, 7.36 of 20 USD (`docs/evals/2026-12-09-specter-r3-run3.md`, Result table). v200 live proof: 2 task runs, each 0 fix
  rounds, PR ticked its own line, body passed `pr_body.py check`, 0.69 USD (`docs/evals/2026-12-11-v200-integration-live.md`, Result).
- **A factory defect found live was fixed test-first the same day and the run resumed.** Task 2 (builder exit 0, no report) became #458,
  fixed in #460; task 4 (uncurable citations in the pass list) became #477, fixed in #482; reruns delivered the two rerun task PRs on the scratch copy (run 3 eval,
  "Both were fixed test first and merged before the reruns").
- **Orchestrator modules stayed small.** Largest orchestrator file is `specter_run.py` at 448 lines, the next `board_view.py` at 423
  (`wc -l orchestrator/*.py`). Only kit-side `spec_lint.py` (982) and `tiers.py` (795) are large, and neither was grown by a wave this sprint
  that I could find (not checked file by file).

## Went wrong

- **A builder that goes idle on a background job is invisible, and the sprint lost hours to it.** Three builders stalled about 7 h
  (v200 task 8, #502, v210 task 3), then the v200 live-proof builder stalled 3 more times right after its own runs finished; the eval
  records "about 16 hours between task 1 and its re-gate" (#508 12-10 16:18Z and 12-11 09:20Z; `docs/evals/2026-12-11-v200-integration-live.md`
  Finding 2). Root cause: no heartbeat and a harness where a background completion does not wake an idle teammate; briefs let builders
  background a run and end their turn.
- **Parallel builders were handed overlapping files, so a full gate run was spent on a head that could not merge.** v230 tasks 3 and 4
  both stacked on task 2 and both extended `kit/scripts/spec_view.py`; after #525 merged, #527 conflicted and its gate run at 3ce71a5 was
  wasted (#508 12-11 08:39Z). `spec_view.py` took 7 non-merge commits and `tests/spec_view_test.py` 12 in the window
  (`git log --no-merges -- <path>`). Root cause: task splitting by feature, not by file, and no conflict probe before queuing gates.
- **Gates were expensive and noisy enough to cost rounds, and host runs lie.** A host G3/G6 run of the scratch copy's final PR took 69 minutes and failed twice
  for host-only reasons (G3 13e case-insensitive refs, G6 o19 `timeout` absent on macOS); the same gates passed in a container in about 9 minutes
  (v200 eval Finding 1). A story review's host o17 "had not finished after more than 20 minutes" (`~/.specter-run/v200-close/review-9d2b915.md` section B).
  Four agents ran selftest sections on the host at once (about 20 processes, false rc=124), and one builder `pkill`ed every `selftest.sh` on the machine
  (#330 12-07 07:13Z, 12-08 11:05Z). Root cause: scanner-slowed host plus no single gate entry point for agents that defaults to the container.
- **Shared test fakes broke on unrelated changes and cost whole gate rounds.** #441 moving off `gh` porcelain broke two shared fakes and two
  long-line pins, "three gate runs" (#441 `### Retro notes`); an advisory rewrap on #409 split a phrase G6 o4 greps per line, costing a gate round for
  tasks 3 and 4 (#330 12-07 07:53Z, #409 body "R2 at 33f9690: BLOCKED"). A fake that answered `issue(number:)` for any number let #441's first CLEAN review
  miss that `track.py N STATUS` no longer moved a PR (#330 12-08 08:46Z). Root cause: tests pin prose layout and fakes accept anything.
- **The tests did not cover what shipped broken, so a screenshot found it.** The 390 px spec page was 1078 px wide (44 stars), found when retaking
  story screenshots (#548), fixed in #549. `tests/spec_view_proof.py:71-78` shoots at 1280 and 390 but asserts only an `h1` and a `details.rq`; `grep -c scrollWidth`
  on it and on `tests/spec_view_test.py` is 0. Root cause: the proof checks "renders", not "fits", and a task that styles a page had no acceptance check for layout.
- **Builder briefs and kit templates disagreed, so the bar refused a finished PR, and a review-fix reply tripped the checker.** #549 was refused by the merge bar:
  `pr_body: part: In one line missing` and no Evidence image, because the brief said "One line:" while `kit/playbooks/final-pr.md:33` says `**In one line:**`
  (inputs section 5; #549 edit history 12:06Z to 12:17Z). On #547 a delta review's Notes started "Blocker 1", which `pr_body.py check` flags (`kit/scripts/pr_body.py:35-38`).
  Root cause: the builder's brief is hand-written scratch text, not generated from the template, and the builder did not run `pr_body.py check` before handover.
- **Merged work was never ticked in `tasks.md` for v210, v220, v230.** The v230 page showed "0 of 7 tasks done" with 5 merged (#508 12-11 09:59Z). Root cause: only v200's
  orchestrator-built task PRs tick themselves (#484); hand-run builders were never told to.

## Improve

- Builders block in the foreground on the run's rc file instead of going idle, and the brief says so (#508 12-11 09:20Z names this as the fix that worked).
- Run `git merge-tree --write-tree <integration> <head>` before queuing a gate run for a stacked sibling (#508 12-11 08:39Z).
- Generate the builder's PR-body skeleton from `kit/playbooks/final-pr.md` and make `pr_body.py check` a required step before handover (#549, #547).
- Add a layout assertion to `tests/spec_view_proof.py` (`document.documentElement.scrollWidth <= window.innerWidth` at 390) so the next page-styling task fails red, not at screenshot time.
- Before a red commit, check each new assertion can fail at all (#427 retro note), and keep mutation proof as the standing method for tests added in review fix rounds.
- One shared gh fake that fails on an unexpected call (#441 retro note, "Improve"); a way to run one G3 section from `gates.py` (same note).
- Agents run gates through `sh tests/gates.sh --docker` or the factory Colima profile only; the host path is for the maintainer (rule 19 evidence, #438).

## Proposed actions

1. **Heartbeat for in-progress work: `track.py --stale 45m` plus a "foreground-wait" line in every builder brief** | Three builders silent about 7 h, three more stalls and an
   about 16 h gap in one live proof, all unnoticed until the maintainer asked (#508 12-10 16:18Z, 12-11 09:20Z; v200 eval Finding 2; 19 status questions on #76) | in the next
   story, no task has a gap over 45 minutes between its PR `updatedAt` and the next step, and the controller's checkpoint output lists any silent task | S
2. **A pre-handover builder check: `pr_body.py check` plus tasks.md tick plus a gate run at the head, scripted as one command the brief calls** | #549 refused by the bar over a template
   mismatch, #547 flagged for "Blocker 1" wording, three stories (v210, v220, v230) with unticked tasks, the "tree changed during gates" gate output at 65cc62e
   (`~/.specter-run/v230-t8/gates-65cc62e.out`, lines 7-8) | zero merge-bar refusals on body shape and no `0 of N tasks done` mismatch on the next story page | M
3. **Plan stories by file ownership and probe conflicts before gates: the task list names each task's files, siblings may not share one, and the queue runs `git merge-tree` first**
   | #527's wasted gate run, `spec_view.py` 7 commits and its test 12 in a week, plus layout-blind proof (`tests/spec_view_proof.py:71-78`) that let #548 through | no gate run
   on a head that conflicts with integration, and the next UI task carries a width assertion that is red at the base | M

## Not on the record

- The builder-side TDD claim is mostly self-reported. #485's reviewer wrote "I did not rerun the builder's red 1 / green 0" and the red SHAs in #427 and #428 are quoted, not
  re-run by a gate. No tooling checks that a red commit precedes the green one (`git log` order is the only proof, and 35 of 60 PRs state it at all).
- Cost per task for hand-run (non-factory) builders is not recorded anywhere (inputs section 2, "Session cost: not recorded"), so the wall-time losses above cannot be priced.
- The factory Builder's tool health on code tasks is untested this sprint: run 3 was six docs tasks of seven (eval Finding 3) and the v200 proof was two one-line tasks on one new file. The
  Edit refusal (#307) and git-in-box (#413) fixes have not been exercised on a real multi-file code task by the Haiku Builder.
- No ticket owns the layout blind spot in `spec_view_proof.py`; #549 fixed the symptom only.
