# Retro 5 inputs (facts only), window 2026-12-04 17:43Z to 2026-12-11 ~12:45Z

Collected read-only on 2026-12-11 by the session acting as Organizer. Sprint start: retro 4 merged as #406 at
2026-12-04T17:42:42Z. Repos: natsaros7/specter (default) and a scratch copy of specter. "NOT VERIFIED"
marks anything not found in a source. "Controller's notes" marks a fact the controller reported on 2026-12-11 that is on no
issue or PR when this file was written.

This file holds sources and numbers, not conclusions. The agent briefs and most builder reports were scratch files; what
survives is in the PR bodies (`### Review`, `### Notes`, `### Retro notes`), the PR and issue comments, the eval reports and
the journals. PR bodies keep only the last review; earlier rounds sit in PR comments, issue comments, or nowhere.

## 1. Retro 4 carried actions and working rules

Carried list (ledger "Carried into sprint 5"), state from `gh api repos/natsaros7/specter/issues/<n>` and its comments
dated after the sprint start:

| Item | State | Comments in sprint 5 |
|---|---|---|
| #335 merge bar, filler, landing audit into the kit | closed 12-07 20:44Z (v170, #416) | 4 |
| #400 PR body check at the merge bar | closed 12-07 20:44Z (v170, #416) | 2 |
| #339 track.py batch, file and board in one step | closed 12-08 09:10Z (#441) | 4 |
| #330 retro gate and retro notes | open, milestone 1.0 | 9, all retro inputs (12-07 to 12-08, one fold-in 12-11) |
| #395, #396, #397, #398 run 2 fixes | closed 12-07 09:32Z (v160, #402) | 1 each |
| #307 Edit refused in the box | closed 12-04 17:04Z | 1 |
| #399 factory text polish | open | 7 |
| #401 run report totals from the journals | open, 1.0 | 0 |
| #334 selftest case counter | open, later | 0 |
| #336 narrow refactor wave | closed 12-11 11:02Z as "Folded into #110" | 1 |
| #337 recurring review classes become checks | open, later | 0 |
| #338 measure what the ladder claims | open, later | 2 (fold-ins from #122 and #259, 12-11) |
| #340 parallel.md rebase rule | open, 0.15.0 | 0. `grep -c -i 'rebase\|delete-branch' kit/playbooks/parallel.md` = 1 (line 49, the bar's cleanup keeping a branch for `git rebase --onto`) |
| #327 Colima lifecycle in code | open, 0.15.0 | 0. Separately #438 (factory profile) got the maintainer's OK and was set up 12-11 11:39Z to 11:51Z |
| #389 docs_diagrams check in a gate | closed 12-11 11:02Z as "Folded into #507" (later) | 3 |
| #135, #136, #150, #160 | open | 0 each |
| #368 v200, #369 v180 | closed 12-11 12:17Z, 12-09 10:47Z | 6, 5 |
| #370, #371, #372 | open | 0 each |
| #331 v210 organizer | open, story in progress | 3 |
| #219 board-v2 spec draft | open draft PR | 1 |
| #445 (rule 22 to a kit rule and gate, filed 12-08) | closed 12-11 11:03Z as "Folded into #330" | 3 |

`gh issue list --label retro --state all`: 46 issues; one filed in sprint 5 (#445). Retro inputs instead went to #330
comments (12-07 to 12-08) and #508 comments (12-10 to 12-11). #508 ("Retro actions: lessons become checks", created 12-10 as
an umbrella) is in milestone `later`; none of its 13 task boxes is ticked.

Working rules, evidence per rule (no verdicts here):

| Rule | Evidence found |
|---|---|
| 1 | No "preflight" or "known facts" text in `.specs/features/v190-r3-run3/*.md` or `docs/evals/2026-12-09-specter-r3-run3.md` (grep, 0 hits). The v180 and v200 live proofs ran on fixtures with caps (6 USD, 2 tasks) |
| 4, 16 | #508 12-10 16:18Z: three builders idle about 7 h (v200 task 8, #502, v210 task 3); #508 12-11 09:20Z: the v200 live-proof builder stalled 3 times after its own background runs finished |
| 5 | see #340 above |
| 6 | 60 of 60 merged PR bodies carry `### Gates` and `- reviewed at:`; #416 retro notes: "#427 first through the kit's own bar" |
| 7 | Three run reports committed: `docs/evals/2026-12-09-specter-r3-run3.md` (#486), `2026-12-09-v180-routing-live.md` (#459), `2026-12-11-v200-integration-live.md` (#544) |
| 8 | #513 spike shown and approved before the v230 spec (#76 12-10 10:47Z, 10:51Z); palette gallery shown before #547 (#539 11:16Z, 11:29Z) |
| 9 | `### Retro notes` in 15 of 60 PR bodies (#416, #423, #425 to #429, #437, #439 to #441, #444, #447 to #449); none after #449 (merged 12-08 12:04Z) |
| 13 | 81 comments on #76 in the window quote the maintainer; see section 3 |
| 18 | `colima list` at 12:43Z: `factory` Stopped; `default` Running (not ours to judge, not touched) |
| 19 | `~/.specter-run/v230-t8/gates-65cc62e.out`: the run started at 65cc62e (#547's head, #546 11:37Z); it holds "- tree changed during gates" and "- commit: 2adfdd9", the fixer's push during the run (`kit/scripts/gates.py:187`). After the window, 12-11 13:00Z: #552 gated at a06c628 inside the builder's worktree `~/.specter-run/wt/readme` while the builder fixed review blockers; `~/.specter-run/readme/gates-a06c628.out` holds "- tree changed during gates" and "- commit: cb67838" |
| 20 | #330 12-07 13:35Z: `merge-at-bar.sh 425 \| tail -2 && <cleanup>` hid rc=1; the cleanup deleted task 2's remote branch, closing #425 and #418 (restored). v170 task 3's bar does cleanup only after re-reading the PR as MERGED |
| 21 | #330 12-07 07:53Z (#409's advisory fix named its finding); #547 `### Notes` "Fix for earlier finding 1/2/3" |
| 22 | added 12-08 (#446). #546 11:37Z handover comment names screenshots under `~/.specter-run/v230-t8/shots/`; #547 Evidence: "controller to push to the `evidence` branch". #440 retro notes: the organizer report "was lost when the laptop slept overnight" |

## 2. Numbers

| Number | Value | Source |
|---|---|---|
| PRs merged | 60: 46 into 7 story branches (spec, task and proof PRs), 5 story PRs to main (#402 v160, #416 v170, #437 v180, #545 v200, #537 v230), 9 other PRs to main (#439, #440, #441, #446, #482, #486, #487, #499, #514) | `gh pr list --state merged --search "merged:>=2026-12-04T17:42:43Z" --limit 300` |
| Open to merge | median 36.9 min over the 60 (retro 4: 17.7 min over 26) | same query, `createdAt`/`mergedAt` |
| Story PRs still open | v210 organizer (4 PRs merged into its branch since 12-09 07:50Z; #535 draft), v220 tracker structure (3 merged since 12-10 07:14Z; #530, #531, #533 drafts) | `gh pr list --state open` |
| Stories open at once | 4 on 12-10 to 12-11 (v200, v210, v220, v230) | story-branch PR dates |
| v160 wall | first task PR opened 12-04 17:55Z, story merged 12-07 09:32Z (2 d 15 h 37 min, over a weekend); its task PRs merged 12-07 07:23Z to 09:12Z; the story PR #402 opened 12-04 15:00Z | PR timestamps |
| v170 wall | 12-07 10:49Z to 20:42Z (9 h 52 min, 6 PRs) | PR timestamps |
| v180 wall | 12-08 09:35Z to 12-09 10:47Z (25 h 12 min, 9 PRs) | PR timestamps |
| v200 wall | 12-09 07:50Z to 12-11 12:16Z (2 d 4 h 26 min, 9 PRs); story PR open 51 min | PR timestamps |
| v230 wall | 12-10 15:00Z to 12-11 12:30Z (21 h 30 min, 9 PRs); story PR open 1 h 44 min, back to draft 11:28Z for a late task 8 | PR timestamps; #537 comment 11:28Z |
| Review blockers (at least) | v170 7: #416 2, #426 2, #427 3 (plus #423, three adversarial rounds, counts not recorded). v180 4: #448 1, #455 1, #459 2. v200 3: #457 3 (spec). v230 3: #547 3 (one about stars vs text, two tests that could not fail). v210 (open) 11: #456 8 over three blocked rounds, one introduced by round 1's fix; #485 3 over two rounds. v220 (open) 3: #499 2, #501 1. Main: #482 1. v160: none recorded | `VERDICT: BLOCKERS` comments on the PRs (`gh api repos/natsaros7/specter/issues/<n>/comments`), numbered items; "earlier finding N" in bodies |
| Blockers on untrusted text or home paths | #456 3 (trust), #485 3 (halt reason unscreened; a release approving someone else's spec; a home path in a public hold comment), #501 1 (a stranger's issue text raw in the audit), #459 1 (a home path in an eval) | same |
| Found after review | #548: the spec page 1078 px wide at 390 px (44 stars), found while retaking story screenshots, fixed by #549 the same hour | #548 body, #549 comment |
| Factory runs | R3 run 3: 9 runs (7 tasks, 2 reruns), 31 dispatches, 7.36 USD of a 20 USD cap, 7 of 7 delivered, 1 escalation (an issue on the scratch copy), 0 writes outside the plan. v180 live proof: 6 runs, 1.03 USD. v200 live proof: 2 task runs and the final PR, 0.69 USD, first try. Sum 9.08 USD | the three eval reports above (their totals; journals not re-summed here) |
| R3 count | 14 of 20 (10 if only deliveries count); the last 6 move to a real-repo run (P4) | run 3 report, "R3 count" |
| Release | v0.13.0 cut 12-09 (#487), tagged on the maintainer's instruction | #76 12-09 14:28Z, 14:29Z |
| `track.py --audit` | rc=0, "0 mismatch(es) among 328 issues" (retro 4: rc=1, 10 mismatches among 244) | `python3 kit/scripts/track.py --repo natsaros7/specter --audit`, 12:4xZ |
| Open issues | 117; milestones 0.14.0 12 open / 30 closed, 0.15.0 7/2, 1.0 24/0, later 72/14 | `gh issue list --state open`, `gh api .../milestones` |
| PR body hygiene | "In one line" 60/60; Gates and `reviewed at` 60/60; an Evidence heading 37/60 (missing on #402, #408 to #414, #423, #425, #426, #446, #455, #460, #478, #480, #482, #484 to #487, #537, #545, #549); an embedded image 2/60 (#537, #549); `### Retro notes` 15/60; real `(filling)` placeholders 0 (the two hits, #416 and #423, quote the rule) | regex over `gh pr view --json body` |
| Session cost | not recorded anywhere (#401 not built) | |

## 3. Maintainer quotes

81 comments on #76 dated in the window quote the maintainer, most marked "verbatim". Others are on #343, #537, #539 and
#438. The controller named four quotes from 12-11 for this retro; each is on GitHub:

| Quote | Where |
|---|---|
| "why do we keep having diffretne notattions for every concept? i want one coherent unified look and fell for specter." | #76 12-11 10:50Z |
| "where are we? have you completed it?" | #76 12-11 12:17Z |
| "so so is the visual revamp in yet? and how are you doing on background tasks? ..." | #76 12-11 12:25Z |
| "it should follow the visual restyle as well v230 btw." | #76 11:28Z, #537 11:28Z |

Status questions among the #76 quotes (hand-filtered from a regex on "where are", "status", "progress", "how close",
"is ... merged", "committed", "in flight"): 19. 12-07: 09:21Z, 16:28Z, 19:49Z, 20:41Z, 21:02Z. 12-08: 09:48Z. 12-09:
07:18Z, 08:41Z, 09:14Z, 09:25Z, 09:31Z, 09:37Z, 10:45Z, 11:52Z, 12:54Z. 12-11: 10:10Z, 10:31Z, 12:17Z, 12:25Z.

Stop requests on 12-09: 7 messages from "in the nearest checkpoint i want you to commit and push" (posted 08:56Z) to
"ok stop" (posted 09:42Z).

Logging facts: the 12-09 quotes carry a stated time later than the comment's own time (for example "10:22Z" in a comment
posted at 09:42Z; "09:55Z" posted at 09:31Z). Two verbatim quotes put a local home path on the public issue (#76 12-09
12:29Z and 12-11 11:23Z); both were edited to `~/` on 12-11, and GitHub's edit history keeps the old text. One quote is logged with the maintainer's repo names replaced by "[two of his own repos named]"
(12-09 13:52Z).

Other maintainer messages in the window that changed the plan or the rules (all on #76 unless named):
- 12-07 19:49Z "so what is holding us back to move on . i dont understand what takes so long. sohuldnt the statiots with managers be next? what is the prio here? go on go on come on"
- 12-08 10:59Z "... this is unacceptable. at any poiunt the handover should be duracble. thats why we have github issues - your memory" (rule 22)
- 12-09 13:44Z "man we have been struggling all the time in geenral to Identify together the major tasks needed to complete your project. ..."
- 12-09 13:52Z "... you should go on and need me only when something major needs my attention" (the steering change; #343 "major" list)
- 12-09 21:09Z "... make sure it does not drift again" and "all our issues should have a uniform fomrtat and style ..." (v220)
- 12-10 10:43Z the visual spec idea (#513, v230)
- 12-11 10:38Z "43? tickets/stories for v.14 as well? isnt it a bit too much?"; 10:40Z "... should we tidy up and close loose threads etc? recalibvrate and replan as we go to achieve our goal"; 10:41Z "... if dedicated focused work is better to completely finish up a story its better than haveing to juggle 3-4 open ended fronts. ..." (the 12-11 replan; #343 roadmap "recalibrated 2026-12-11", "WIP: one story to its story PR at a time")
- 12-11 12:38Z "... please tell if you updated readme, docs and svgs and all diagrams so its already live on the repo" (answer on #76: partly; README, deck, roadmap text, two overview SVGs and screenshots not updated)

## 4. Retro notes collected during the sprint

On #330 (12-07 to 12-08), each a comment by the session:
- 07:13Z: four agents ran `orchestrator/selftest.sh` sections on the host at once (about 20 processes); a `timeout 280` wrapper gave false rc=124; task 5 left 7 processes after pushing.
- 07:53Z: an advisory rewrap on #409 split a phrase G6 o4 greps per line, costing a full gate round for tasks 3 and 4; `git rebase --continue` dropped a body line starting with `#307`.
- 11:46Z: v170 task 1 (#423) took three adversarial review rounds over regex reading versus GitHub's renderer; REQ-V170-02 narrowed with a `shortcut:`.
- 13:35Z: the piped bar run and chained cleanup (rule 20 row above).
- 15:18Z: v170 task 4 passed host checks and failed G3 in the container (24 cases): `git -C <script dir>` where G3 runs from a copy without `.git`.
- 20:45Z: v170 summary of the above.
- 12-08 08:46Z: a CLEAN review on #441 missed that `track.py N STATUS` no longer moved a PR number; the fake answered `issue(number:)` for any number; live evidence covered issues only.
- 12-08 11:05Z: the v180 task 2 builder stopped its host selftest with pkill on every `selftest.sh` process on the machine.

On #508 (12-10 to 12-11), each a comment by the session:
- 12-10 16:18Z: three builders stalled silently about 7 h; nothing arrived, so the controller did not notice. Candidate `track.py --stale 45m`.
- 12-11 08:39Z: v230 tasks 3 and 4 both stacked on task 2 and both extended `spec_view.py`; after #525 merged, #527 conflicted, and its full gate run at 3ce71a5 was spent on a head that could not merge. Candidate: `git merge-tree --write-tree` before queuing gates.
- 12-11 09:20Z: the v200 live-proof builder stalled 3 times right after its own background runs finished.
- 12-11 09:59Z: no merged task line in v210, v220 or v230 was ticked in `tasks.md`; the v230 page showed "0 of 7 tasks done" with 5 merged.
- 12-11 11:16Z: the scratch-copy PR's Gates block came from a container with a read-only mount and a clone inside; a native `gates.py` on the Mac host hits host-only failures (G3 13e case-insensitive refs, o19 timeout).

`### Retro notes` in PR bodies (15 PRs, quoted in each body): #416, #423, #425, #426, #427, #428, #429, #437, #439, #440,
#441, #444, #447, #448, #449. Among them: #427 (a vacuous red assertion), #428 (the first-parent bug passed four reviews;
no fixture had a real pulled base), #437 (the v180 spec stated a resume behaviour the code lacks, B2), #439 (a provenance
case passed at the base by luck), #441 (three gate runs from shared fakes and long-line pins), #449 (`docs_diagrams.py
check` passed overflowing SVG text; a reviewer rendering caught it; a builder report claimed hygiene passed when it had not).

## 5. Controller's notes from 2026-12-11 (checked where possible)

| Note | Checked against |
|---|---|
| Phone-width overflow found by a story screenshot, not a test | #548 body and #549 comment agree. `tests/spec_view_proof.py:71-78` shoots at 1280 and 390 and checks an `h1` and a `details.rq`; it asserts nothing about width (no `scrollWidth` in the file) |
| `pr_body.py check` flagged "Blocker 1/2/3" in a delta review's Notes | Verified: `~/.specter-run/v230-t8/review-2adfdd9.md`, #547's delta review; its Notes started "- Blocker 1 (...)" and were flagged at body lines 47 to 49, now "Fix for earlier finding 1 (...)". Rule text: `kit/scripts/pr_body.py:35-38` (any list item or bold lead starting with BLOCKER(S) in the Review scope, which runs to the closing marker and so includes Notes); `blocker()` at `:203` |
| A gate run at 65cc62e overlapped a fixer's push ("tree changed during gates") | Verified: `~/.specter-run/v230-t8/gates-65cc62e.out` lines 7-8, "- tree changed during gates", "- commit: 2adfdd9". 65cc62e is #547's head at its handover (#546 11:37Z) |
| #547's first review found two tests that could not fail, mutation-proven | #547 Notes ("Fix for earlier finding 2 ... mutation (a) ... now makes ... exit 1"; finding 3, mutation (b)) and #547 journal comment |
| The merge bar refused #549: no "In one line", no image; the builder template said "One line:" | Verified: controller's transcript, `merge_bar: refused #549: the PR body has 2 finding(s), nothing merged` with `pr_body: part: In one line missing` and `pr_body: evidence: no Evidence section with text and no image or link in See it in action`. #549's edit history: `**One line:**` at 12:06:33Z and 12:17:35Z, `**In one line:**` at 12:17:52Z; merged 12:18Z. The kit template: `kit/playbooks/final-pr.md:33` "**In one line:**", `kit/playbooks/next-task.md:29`. The builder brief was a scratch file |
| A story review's host G6 could not finish o17 in 20 min and timed out o19 case l; Docker G6 passed | o17: `~/.specter-run/v200-close/review-9d2b915.md` section B, "G6 sections on the host": "o17 had not finished after more than 20 minutes on the scanner-slowed host. I stopped it". o19: #508 12-11 11:16Z; #334 comment 12-03 22:29Z (o19 l wraps runpy in `timeout`, absent on stock macOS) |
| Two default skins until the maintainer objected; palette C now; G4 check planned in #539 | #76 12-11 10:50Z; #539 decision 11:29Z; #539 scope comment 12:38Z |
| Status reached the maintainer only when he asked; docs lag merged stories | section 3 (19 status questions); #76 12-11 12:38Z |
| The factory Colima profile (#438) used for every gate run on 12-11 | #438 comments 11:39Z, 11:51Z; #547 journal comment "First gates run on the new factory Colima profile"; `colima list` 12:43Z |

## 6. Merged PRs in the window

| PR | Merged | Base | Title |
|---|---|---|---|
| #408 | 12-07 07:23Z | run2-fixes | feat(orchestrator): halt as decision on a Decision needed section |
| #411 | 12-07 07:33Z | run2-fixes | fix(kit): gates evidence reports exit 0 when every line is flagged |
| #410 | 12-07 07:37Z | run2-fixes | fix(orchestrator): roster names, a rung item and every round's model |
| #409 | 12-07 08:01Z | run2-fixes | feat(orchestrator): fall back to Bash on an Edit refusal; keep file mo |
| #413 | 12-07 08:01Z | run2-fixes | fix(orchestrator): say how to run git-using gates in the box |
| #414 | 12-07 09:12Z | run2-fixes | fix(orchestrator): halt on a refused edit instead of working around it |
| #402 | 12-07 09:32Z | main | fix(factory): R3 run 2 fixes (v160) |
| #423 | 12-07 11:50Z | merge-bar | feat(kit): PR-body check (v170 task 1) |
| #425 | 12-07 13:34Z | merge-bar | feat(kit): PR-body filler (v170 task 2) |
| #426 | 12-07 14:30Z | merge-bar | feat(kit): merge bar (v170 task 3) |
| #427 | 12-07 16:04Z | merge-bar | feat(kit): landing audit (v170 task 4) |
| #428 | 12-07 16:52Z | merge-bar | docs(kit): name the merge path in playbooks and cards (v170 task 5) |
| #429 | 12-07 20:05Z | merge-bar | docs(live): prove the kit's merge bar from a fresh clone |
| #416 | 12-07 20:42Z | main | v170: the merge bar in the kit (#335, #400) |
| #441 | 12-08 09:09Z | main | perf(kit): track.py in a few GraphQL calls, file and board in one step |
| #439 | 12-08 09:09Z | main | fix(kit): merge bar hardening from v170's review |
| #444 | 12-08 10:00Z | escalation-routing | feat(orchestrator): v180 task 1, the manager seat answers a manager-ru |
| #447 | 12-08 12:00Z | escalation-routing | feat(orchestrator): v180 task 2, release by rung |
| #448 | 12-08 12:03Z | escalation-routing | fix(orchestrator): v180 task 3, a released run leaves Waiting on you |
| #449 | 12-08 12:04Z | escalation-routing | docs(orchestrator): v180 task 4, say which halts a manager seat answer |
| #452 | 12-08 13:41Z | escalation-routing | fix(orchestrator): tell the seat what voids a release |
| #454 | 12-08 18:29Z | escalation-routing | fix(orchestrator): let a none answer pass the decision stop |
| #440 | 12-09 07:32Z | main | docs(specs): R3 run 3 task pack (v190) |
| #446 | 12-09 07:32Z | main | docs(retro): working rule 22, a handover is durable at once |
| #457 | 12-09 08:19Z | integration-publishing | docs(specs): v200 integration-branch publishing |
| #459 | 12-09 08:21Z | escalation-routing | docs(evals): v180 routing live proof |
| #456 | 12-09 08:30Z | organizer | docs(specs): v210 work organizer |
| #455 | 12-09 09:18Z | escalation-routing | fix(orchestrator): flooded gate reads as gate-limit under Go clients |
| #460 | 12-09 09:26Z | escalation-routing | fix(orchestrator): final result becomes the report when no file is wri |
| #478 | 12-09 10:31Z | organizer | feat(orchestrator): organizer pick and stage (v210 task 1) |
| #437 | 12-09 10:47Z | main | feat(orchestrator): escalation routing and release by rung |
| #480 | 12-09 11:14Z | integration-publishing | feat(orchestrator): task PRs into orch/<feature>/integration (v200 tas |
| #484 | 12-09 12:21Z | integration-publishing | feat(orchestrator): the task PR ticks its own line (v200 task 2) |
| #482 | 12-09 12:53Z | main | fix(orchestrator): check the pass list's cites before round 0 |
| #486 | 12-09 14:24Z | main | docs: R3 run 3, seven factory deliveries ported, and the run report |
| #487 | 12-09 20:36Z | main | docs(release): 0.13.0 changelog, version and overview |
| #490 | 12-09 21:06Z | integration-publishing | feat(orchestrator): a PR body the merge bar accepts (v200 task 3) |
| #499 | 12-09 21:36Z | main | docs(spec): v220 tracker structure, one issue shape and its check |
| #500 | 12-10 07:05Z | integration-publishing | fix(orchestrator): a ticked prerequisite blocks only while its PR is o |
| #501 | 12-10 07:39Z | tracker-structure | feat(track): issue_format parser, rules and six issue templates (v220  |
| #485 | 12-10 07:59Z | organizer | feat(orchestrator): spec station, the spec PR and its approval (v210 t |
| #509 | 12-10 08:29Z | integration-publishing | fix(kit): the auto-merge job never runs for an integration head (v200  |
| #511 | 12-10 08:39Z | integration-publishing | docs(specs): amend slice 3 to the integration branch (v200 task 6) |
| #512 | 12-10 08:52Z | integration-publishing | docs: say what the integration-branch code does (v200 task 7) |
| #514 | 12-10 14:54Z | main | docs(specs): v230 visual spec review spec (#513) |
| #522 | 12-10 15:39Z | visual-spec-review | feat(kit): leads, decisions parser, lint findings (v230 task 1) |
| #502 | 12-11 08:14Z | tracker-structure | feat(track): structure check in --audit, --no-board, --next-up (v220 t |
| #526 | 12-11 08:23Z | organizer | feat(orchestrator): organizer task loop and line.py driver (v210 task  |
| #523 | 12-11 08:31Z | visual-spec-review | feat(kit): spec_view, one local page per feature (v230 task 2) |
| #525 | 12-11 08:33Z | visual-spec-review | feat(kit): task graph on the spec page (v230 task 3) |
| #529 | 12-11 08:57Z | tracker-structure | feat(track): file --kind, edit and order (v220 task 3) |
| #527 | 12-11 09:11Z | visual-spec-review | feat(kit): --adr stubs from decided entries (v230 task 4) |
| #532 | 12-11 09:41Z | visual-spec-review | test(kit): G2 and G4 render every feature page (v230 task 5) |
| #528 | 12-11 10:38Z | visual-spec-review | docs(kit): the spec flow produces the page (v230 task 6) |
| #534 | 12-11 10:38Z | visual-spec-review | test(spec-view): browser proof on real specs |
| #544 | 12-11 11:20Z | integration-publishing | docs(evals): v200 live proof on a scratch copy of specter (v200 task 8) |
| #547 | 12-11 12:01Z | visual-spec-review | feat(kit): the spec page wears the one specter look (v230 task 8) |
| #545 | 12-11 12:16Z | main | feat(orchestrator): integration-branch publishing (v200) |
| #549 | 12-11 12:18Z | visual-spec-review | fix(spec_view): wrap the progress stars on narrow screens (v230 task 9 |
| #537 | 12-11 12:30Z | main | feat(kit): visual spec review, one page per feature (v230) |
