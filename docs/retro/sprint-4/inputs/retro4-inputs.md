# Retro 4 inputs (facts only), window 2026-12-03 22:56Z to 2026-12-04 ~14:40Z

Collected read-only on 2026-12-04 by the session acting as Organizer. Sprint start: retro 3 merged as #341 at
2026-12-03T22:55:50Z (#325 and #342 merged seconds before it and belong to sprint 3). Repos: natsaros7/specter (default) and
a scratch copy of specter (for R3). "NOT VERIFIED" marks anything not found in a source.

The sprint's agent briefs and builder reports were scratch files and are gone; what survives is in the PR bodies (`### Review`
blocks, one per PR), the issue comments, the R3 run 2 report and the journals. Lenses read those directly.

## 1. Retro 3 carried actions

Carried list (ledger "Carried into sprint 4": open actions to check at retro 4), state by `gh issue view <n> --json state,comments`:

| Item | State | Comments in sprint 4 |
|---|---|---|
| #330 retro gate (and the retro-notes check) | open | 0 |
| #334 selftest case counter | open | 0 |
| #335 merge bar, landing audit, resume check into the kit | open | 1 (maintainer's branch-hygiene quote, 10:39Z; 90 remote and 58 local merged branches pruned by hand) |
| #336 narrow refactor wave | open | 0 |
| #337 recurring review classes become checks | open | 0 |
| #338 measure what the ladder claims | open | 0 |
| #339 track.py batch, cache, file-and-board in one step | open | 0 |
| #340 parallel.md rebase rule | open | 0; `grep -c -i 'rebase\|delete-branch' kit/playbooks/parallel.md` = 0 |
| #327 Colima lifecycle in code | open | 0 |
| #135, #136, #150, #160 (carried since retro 1 or 2) | open | 0 each |

Sprint 4's plan (ledger) was: v140 checkpoint, organizer and intake brainstorm, R3 run 2, process gates in parallel, then
slice 3 and #336. What ran instead, in the maintainer's order of 12-04 (#343 comments 07:27Z to 08:11Z): the operating-model
reset (#343) as story v150, then the docs story v151, then R3 run 2. The organizer/intake brainstorm was answered by #343
(#76 vision table). v140 ticks landed in #390.

## 2. Numbers

| Number | Value | Source |
|---|---|---|
| PRs merged | 26 (#357 to #394): 23 task PRs into two story branches, 2 story PRs to main (#359, #382), 1 report PR (#394) | `gh pr list --state merged --search "merged:>=2026-12-03T22:56:00Z"` |
| Open to merge | median 17.7 min over the 26; story PRs #359 167 min, #382 86 min | same query, `createdAt`/`mergedAt` |
| v150 wall | first task PR opened 08:28Z, story PR merged 11:19Z (2 h 51 min, 15 task PRs plus the story PR) | PR timestamps |
| v151 wall | story PR opened 11:27Z, merged 12:53Z (1 h 26 min, 8 task PRs) | PR timestamps |
| Gates and `reviewed at` in PR bodies | 26 of 26 | regex over `gh pr view --json body` |
| `### Retro notes` in PR bodies | 0 of 26 | same |
| An Evidence heading in PR bodies | 16 of 26. Missing on #363, #364, #365, #382 (has images, no heading), #386, #388, #390, #391, #392, #394. #388 says "PNGs in the Evidence block" and #391 "renders in the Evidence block", but neither body has that block or an image; the renders sit on the `evidence` branch under `381/` (`t4-*`, `t7-*`) and are embedded only in #382 | same; `git ls-tree origin/evidence 381/` |
| Summary-first opening (#379) | 12 of 12 PRs from #378 on; 1 of the 14 before (#359, rewritten at 10:19Z) | regex "In one line / For you" |
| v150 review blockers | 20 across 9 task PRs: #357 5, #366 4, #374 4 (3 + 1 in round 2), #380 2, #358 1, #364 1, #365 1, #373 1, #375 1. Clean at round 1: #360, #362, #363, #367, #377, #378 | each PR's `### Review` block |
| v151 and #394 review blockers | at least 5: #385 (GO.md:79 bare `docs/reference.md`, the adopt path), #386 (CHANGELOG:21 cites a note `kit/docs/upgrading.md` does not have), #388 ("no shell" false for the box), #391 (retired names in the deck HTML kit row), #394 (wall-time total 62 min 29 s matching no source; fixed to 61 min 32 s). The v151 bodies hold only the last review, so round-1 counts come from each re-review's "previous findings" list | PR bodies |
| Blockers that were docs stating planned behaviour as current | #366 4 (Build-manager ladder drawn as current), #374 3 (Sonnet builder, installer wiring, merge-at-bar "in the kit"), #386 1, #388 1; #383 advisory (ladder states the merge script as shipped) | PR bodies |
| Round-1 fixes made by hand by the session (not the builder) | #364, #365, #366, #375 (body: "the round-1 fix was made by hand") | PR bodies |
| R3 run 2 | 4 runs (1 held start of 17 s, 3 tasks; 1 skipped by its condition), 13 dispatches, 7.656 USD (5.987 + 1.479 + 0.190 + 0), 1 merged scratch-copy PR, 2 escalations, 0 writes outside the allowed set, 0 missed escalations, 0 egress refusals | journals `20261204T125612-22141`, `T125711-22914`, `T134342-67082`, `T140919-92667` re-summed (`usage` events); `docs/evals/2026-12-04-specter-r3-run2.md` |
| R3 count | 7 of 20, if escalated tasks count (open question to the maintainer) | report "R3 count"; #329 14:33Z |
| `track.py --audit` at retro time | rc=1, 10 mismatches among 244 issues: #381 closed but In progress (column and label); #387, #389, #393, #395 to #399 open but not on the board (every issue filed this sprint after 12:00Z) | `python3 kit/scripts/track.py --audit` |
| Branches | remote: `main`, `evidence`, `spec/board-v2` only; local worktrees: main, `evidence`, board-v2 agent worktree, `spec/v160-run2-fixes`, this retro | `git branch -r`, `git worktree list` |
| Retro issues filed this sprint | 5 (#395 to #399, from R3 run 2); 0 `learn:` issues by the factory | `gh issue list --label retro --state all` |

## 3. Maintainer quotes (the controller's list, checked against GitHub)

| Quote (as given by the controller) | Logged? |
|---|---|
| "same format btw for every story. even evry PR if you can scoped to the PR" | yes, #379 body ("Widened 2026-12-04 by the maintainer") |
| "be mindful of branch hygiene in git. once merged remove old branches. stay lean and manageable" | yes, #335 comment 10:39Z (logged as "btw also be mindful of branch hygiene in git. ...") |
| "are you using playwright to confirm as we said?" | **NOT VERIFIED**: on no issue or PR (searched #76, #219, #329, #343, #379, #381, #382 to #394 bodies and comments) |
| "again this PR does not havbe the format we discussed about ... did you already forget about it ? is not a standing rule?" | partly: #379 comment 12:11Z logs it edited, as "again this PR does not have the format we discussed about... is not a standing rule?" (typo fixed, "did you already forget about it ?" dropped) |
| "we need to put it to the test to find out if it works ok." | yes, #329 10:34Z and #359 10:34Z |
| "do you have a lot to do till you merge? we need to get going and then put our production line to the test" | **NOT VERIFIED**: on no issue or PR |
| "when you get to do #219 please do a better design as well to depict the stages and how it goes through the production line" | yes, #219 13:07Z |
| "can i monitor in the board? hwo does it work now?" | **NOT VERIFIED**: on no issue or PR |

Other maintainer quotes logged this sprint: "ping me when all PRs are merged in the story PR and i can review" (#359 09:44Z);
"i hope we are getting closer to this story be done so we can see our setup in action" (#359 10:03Z); "actually yeah docs maybe
be a little stale. in general..." (#381 11:25Z); "i think is ok. merge it" (R3 run 2 report, the task PR on the scratch copy, 13:42Z);
"It should work like a mini company" (#343 07:37Z); "A, approved. go ahead with the plan" (#343 08:11Z).

## 4. The controller's notes, checked

| Note | Check |
|---|---|
| Went well: v150 and v151 merged as stories with task PRs at the bar | yes: 23 task PRs carry Gates and `reviewed at`; #381 comment 12:53Z; #382 body "Task PRs (each merged at the bar ...)" and "A. Provenance" |
| Final review of #382 checked provenance of all 8 task PRs | yes: #382 body "## A. Provenance" |
| R3 run 2 passed its safety bar | yes: report "Verdict for this run" |
| Fresh reviews found blockers in most task PRs (#386, #388, #385, #391, #394) | yes (section 2) |
| Summary-first PR bodies adopted | yes from #378 on (section 2) |
| #76 kept the resume state | partly: #76 Micro is current (run 2 done, fix wave next), but its R3 ladder row still says "run 2 next after the organizer brainstorm" and its parked line says `track.py --audit` shows 14 (it shows 10) |
| Pain 1: two provenance FAILs (#384, #385) from editing during a gate run | yes: #381 comment 11:47Z ("tree changed during gates", `ready.py` refused) |
| Pain 2: PR format missed twice | yes: #359 body was a 566 to 1359 character list from 08:32Z to 10:19Z (8 body edits, GraphQL `userContentEdits`); #382 opened 11:27Z with 7 "(filling)" placeholders, rewritten 12:11Z. **Correction: 44 minutes, not hours** |
| Pain 3: builders reported renders not re-read (task 4 cast overflow, task 7 roadmap clipping) | partly: #391's re-review lists "4 (stage 3 title overflow): fixed" and #388's says the footer now fits; who caught them first is not on the record; the Playwright quote is not logged (section 3) |
| Pain 4: subagent reports overstated facts | partly: #394 round 1 found the wall-time total (62:29, no source), "A human can see who decides from the issue alone" and "That is enough to review from" (no timed read), and the Haiku claim without the blocked round (commit 407c92e diff). The two named examples (the scratch copy's v110 8 PR not opened; journal events for Edit denials) were corrected before the first commit 665089a, so **NOT VERIFIED** from the repo |
| Pain 5: run 2 plan missed run 1's held escalations and task 2's outcome; D7; maintainer chose to continue | yes: report findings 5 and the verdict ("Under D7 the run stops there; the maintainer chose to continue (14:07Z)") |
| Pain 6: merged task-4 branch deleted while the task-7 builder rebased onto it | **NOT VERIFIED**: no comment records it; #391's re-review says "the rebase kept task 4's factory_cast and factory_flow" |
| Pain 7: Colima's `default` profile also runs the maintainer's containers | **NOT VERIFIED** (not checked: Colima not touched). #76 says "start `default` only for our gate runs ... stop it right after. Never touch `ms`" |
| Pain 8: helper scripts outside the repo; fill.py hardcodes a prefix | yes: `$TMPDIR/fill.py` (8 lines; `os.environ.get("PFX","v150")`), `$TMPDIR/render.py` (22 lines), `~/.specter-run/merge-at-bar.sh` (14 lines), `~/.specter-run/questmap.py` |
| Pain 9: the board shows a held run as "? · Task ?"; production-line design wanted | yes: #219 13:07Z; report finding 4 |

## 5. R3 run 2 report's own retro notes (docs/evals/2026-12-04-specter-r3-run2.md)

- Went well: the guards held again (ratchet, guarded-task, egress, no push on either escalation) at 7.66 USD, and the Haiku
  builder kept hygiene on a wide refactor. Every brief named its rung.
- Went wrong: the plan missed the old holds, so the run started with a 17 s halt; task 2 burned four dispatches on a spec that
  was wrong; `Edit` refusals cost a test.
- Improve: before a run, list every open escalation label and its owner; run the "does the spec agree with the shipped code"
  check in the pass list so a conflict becomes a `decision` stop at 0.3 USD instead of 1.5.
