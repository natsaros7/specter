# Eval 2026-12-15: v260 live proof, the operations manager against the step-ins of 12-12 (#604)

Runs 1 to 12, 12-15 to 12-17. REQ-V260-11 asks for one run of the v210 card flow on a scratch copy of specter, started with
`line.py` only, that counts step-ins against the 5 of 2026-12-12 by name. Two faults are planted: the box image removed from
the profile (built or refused in one line, never held) and a first pick naming only guarded paths (refused at 0 USD).

**Verdict: met at the fixed tip.** From `fbb7cbc` on (runs 7, 8 and 12), both plants and the story's end needed 0
operations-manager step-ins. Before it there was 1: the session dropped the guarded copy card's story by hand, caused by the card-guard bug
fixed in #644 (12-12 step-in 2 below).
- The image plant passed both ways: built with no step-in (runs 2, 6), and refused in one line with the fix when the VM was
  offline (run 5).
- The guarded plant failed on the first try. The guard read bare names as root paths (#644), then the refusal comment's
  write failed closed (#649). At the fixed tip it refused the planted guarded card at the pick with one comment and 0 USD (run 7), and
  passed it over with no second comment in runs 8 and 12.
- The buildable card's story ran through the factory to its final review. Its end needed no step-in (run 12): the tip
  gated at its exact head and green (REQ-V260-07), the ended runs' work dirs and branch removed with counts (REQ-V260-08),
  and one digest comment with `track.py --status` and `--stale` and the final-review ask (REQ-V260-09).

Not shown live: REQ-V260-07's conflict path and its same-tip reuse, and REQ-V260-08's stale worktree prune (the unit
and selftest cases cover them). The step-ins left came from other seats, each found live and filed: the pass list's stale cites (#652, fixed in this story),
a spec's Touches where the kit does not read them (#654), and a task no box can do (#661). The session also stepped in on
the environment: the VM's DNS (Findings 4) and resources. The step-in tables below name each one.

## Setup

| Item | Value |
|---|---|
| Orchestrator under test | the tip of `story/operations-manager/integration`: `bb6b728` for runs 1 to 4, `73ff4fc` (with #644) for run 5, `a895765` for run 6 (main merged in; the orchestrator is the same as at `73ff4fc`), `fbb7cbc` (with #649) for runs 7 to 9, `f0a0d55` (with #652) for runs 10 to 12. Deviation from recipe section 1 (run from `main`), as in v200 and v210: v260 is not on `main` yet. |
| Scratch copy `main` | the sandbox from `bb6b728` (`027c927`), merged `-s ours` over the scratch copy's main (`be2a89b`) as `dd8c0b1`; pushed by the maintainer from his terminal (an admin fast-forward; the session's push was refused by its permission check) |
| Cleared before the run | the v241 story: its port specter#641 merged by the maintainer, then the v241 story PR on the scratch copy closed unmerged, the v241 card and its follow-up closed, `orch/v241-box-image-step/{integration,spec}` deleted (recipe section 1 step 5, done after run 2, see Findings 1) |
| Holds at start | four escalation issues of earlier runs (other features) |
| Runtime | container, `factory` Colima profile; `specter-box:0.2` removed before run 2 and again before run 5, still absent before run 6 (run 5's build had failed) |
| Config | `~/.specter-run/v260-live/config.json`, a copy of the v210 run's (platform repo the scratch copy, bot `nikos-factory`, one maintainer login, `token_cmd` the factory App token script, no `queue` key); `organize.story_usd` default 15, `status_issue` unset |

## Controller runs

| Run | rc | Wall | What it did |
|---|---|---|---|
| line-1 | 2 | 8 s | refused at config: the session started it without `CLAUDE_CODE_OAUTH_TOKEN` in the environment; nothing written |
| line-2 | 0 | 37 s | preflight rebuilt `specter-box:0.2` (journal `preflight_built`, 4.1 s from the build cache); carried the leftover v210 story of the v241 card (still picked) to story end: the digest comment (comment 7729249606), 0 removed |
| line-3 | 1 | 20 s | the old v210 card picked; it still carried its v210 story marker (`kinds-rung-comment`), so the organizer resumed that dropped story and held at the maintainer rung (`tasks.md is missing at the integration tip`) |
| line-4 | 0 | 121 s | the guarded copy card (a fresh copy of the old v210 card) picked; the card guard did not refuse it; the spec station wrote the guarded copy's spec PR (0.58 USD) and the story waited on spec approval |
| line-5 | 2 | 17 s | at `73ff4fc`, image removed again, the planted guarded card picked: preflight could not build the image and refused, `preflight: image specter-box:0.2 could not be built; fix: docker build -t specter-box:0.2 ~/.specter-run/wt/v260-int/orchestrator/container`; nothing written, the pick not read |
| line-6 | 1 | 18 s | 12-17, at `a895765`, after the VM's DNS fix: preflight rebuilt `specter-box:0.2` (journal `preflight_built`, 3.2 s); the planted guarded card refused at the pick (`organize_skip why=guarded`, paths `orchestrator/README.md`, `orchestrator/escalation.py`, `orchestrator/route.py`); then `organize: cannot read the plan issue's labels (gh exit 1)`, no comment on the planted guarded card (Findings 5) |
| line-7 | 0 | 16 s | at `fbb7cbc`, the planted guarded card still picked: `organize_skip why=guarded`, then one comment (comment 7808529634) naming the three paths and the next action; no dispatch, 0 USD; `organize: no story to carry` |
| line-8 | 0 | 218 s | the buildable card picked; the planted guarded card passed over with no second comment; the spec station wrote `v260-ui-brief-citations` and the buildable card's spec PR (0.86 USD); the story waits on spec approval. The spec's task 1 is a DECISION (Q1, the citation fix's scope) |
| line-9 | 1 | 3709 s | after the spec merge: the organizer staged the buildable card's tasks and opened its story PR; task 2 ran the Inspector (round 0 pass list `done-2.md`), the Builder, two fix rounds (the last one a Planner) and stopped at the build manager's rung, the first hold: `gates still red after 2 fix rounds`, the same 8 G4 cite FAILs in each `gate-{0,1,2}.out`, 0.86 USD (Findings 6) |
| line-10 | 1 | 1595 s | at `f0a0d55` (#652 merged), the first hold cleared: task 2's Inspector and Builder ran; the Builder's brief edit passed the design's Tests check, but its own G4 run failed on 9 pass-list cites (#652's check saw no Touches, Findings 7), so it asked for a decision; held at the board rung, the second hold, 0.21 USD |
| line-11 | 1 | 4849 s | at `f0a0d55`, after step-in e: task 2's Inspector got the #652 retry (its first list quoted stale cites), and the Builder and one gate round (799 s on 6 CPUs) passed. Merged by the bar as the task 2 PR with **0 fix rounds**. Task 3 ("record the gates in tasks.md") had green gates at 3402e77, then a review blocker for the missing record; the Builder may not edit tasks.md, so it asked for a decision; held, the third hold (Findings 8). 1.28 USD |
| line-12 | 0 | 859 s | at `f0a0d55`, after step-in h: the planted guarded card passed over again; the story's end with no step-in: the tip gate on a fresh export of `3245903` in the gate container, green, its block on the story PR (comment 7823157789) (809 s); cleanup removed 3 work dirs and 1 local branch, kept the live run's, 0 failed; one digest comment (comment 7823166275) with the status, stale list and final-review command; then `waiting: final review`. 0 USD |

## Step-ins

The 5 of 2026-12-12 and what happened to each:

| 12-12 step-in | Owner | 12-15 to 12-17 |
|---|---|---|
| 1. hold release and image build (image missing) | operations manager | **0.** Run 2 built it; run 5 refused in one line with the fix; run 6 built it again. No hold any time. |
| 2. guarded story dropped by hand | operations manager | **1.** The guarded copy card's story dropped by the session (its spec PR closed, its two branches deleted, the guarded copy card unpicked and closed), caused by the card-guard bug fixed in #644. At the fixed tip, run 6 refused the planted guarded card at 0 USD but posted no comment and stopped (Findings 5); run 7 refused it with its comment, no step-in. |
| 3. the pick | maintainer | done by the session on the maintainer's login at his instruction (the old v210 card on 12-15 "do it"; the planted guarded card on "do those steps"; the buildable card on 12-17 "go on"); a deviation from REQ-V260-11, as in v210 |
| 4. the spec merge | maintainer | the maintainer decided the spec's Q1 (a, the card's own scope); the session recorded `- decided:` on the spec branch and merged the buildable card's spec PR on his login (12-17); a deviation as the picks |
| 5. config edit and hold release (`queue` key) | none (fixed in 0.14.0) | **0.** The config has no `queue` key; no hold. |

Session actions outside the 12-12 list, each named:

| # | What | Why | By whom |
|---|---|---|---|
| a | started line-1 without the token variable | the session's slip | session; no state changed |
| b | removed `specter:pick` and `specter:escalated` from the old v210 card and closed it as superseded | the session chose a card that carried a v210 story marker (Findings 2) | session |
| c | closed the v241 story PR, the v241 card, the v241 follow-up and deleted the v241 branches | recipe section 1 step 5, after the port merged | session, after the maintainer merged specter#641 |
| d | pointed the `factory` VM's resolver at the usernet gateway (`nameserver 192.168.5.2`), after a first fix to the VM's new IP | Findings 4: the environment, not a seat fault | the maintainer, from his terminal (the session may not edit `resolv.conf`) |
| e | added task 2's `- **Touches:**` bullet to the buildable card's design.md on `orch/v260-ui-brief-citations/integration` (9bbc8e8) | Findings 7: the spec's shape, not the code | session at the board rung, on the maintainer's delegation |
| f | cleared the first and the second hold with a comment each | the first hold after the fix #652 merged; the second hold after step-in e | session at the build manager's and board rungs |
| g | `box_cpus` 2 → 6 and the `factory` VM 6 → 8 CPUs, from run 11 on | gate rounds took 13.5 min on 2 CPUs (specter#653); the maintainer: "give more power and cpus to collima if we need to" | session |
| h | recorded task 3's gate line and Tests check in the buildable card's tasks.md and ticked task 3 (3245903) | Findings 8: the task could not be done in a box | session at the board rung, on the maintainer's delegation |
| i | cleared the third hold | after step-in h | session at the board rung |
| j | stopped Colima `default`; `factory` 8 → 10 CPUs, 12 → 18 GiB; boxes 8 CPUs, 8g, from run 12 on | the maintainer: "stop default profile as well. right now lean heavy on factory to get going" | session, at the maintainer's word |

## Controller commands, by name

| Command | Count |
|---|---|
| `line.py` | 12 |
| `task` | 0 |
| `organize` alone | 0 |
| `merge_bar.py` (by the controller) | 0 |

Other commands the session ran, by kind: the sandbox build and scratch copy setup (`sandbox.sh`, a `-s ours` merge; the push
was the maintainer's), two `docker image rm specter-box:0.2` (the plant), label edits (the old v210 card, the guarded copy card, the planted guarded card), the drop of the
guarded copy card's story (one PR close, two branch deletes), the v241 cleanup (setup row above), a by-hand `docker build` and `colima
restart` to diagnose run 5, and on 12-17 two `colima stop`/`start --activate=false` and container `nslookup` probes to
find and verify the DNS fix (Findings 4).

## Findings

1. **A ported scratch-copy story that stays open holds the organizer's one slot.** The v241 card still carried `specter:pick` from v210
   because its port to specter was open; run 2 carried it instead of the new pick. The recipe clears it at section 1 step 5,
   which waits on the port's merge, so the run had to wait for the maintainer's merge of specter#641.
2. **A card with an old story marker resumes that story, so the card guard never sees it.** The guard runs only for a card
   with no story. Picking a fresh card is the fix; the recipe could say so.
3. **The card guard read bare names as root paths** (#644). A card naming `orchestrator/escalation.py` and, in passing,
   `escalation.py` and `route.py` was carried, because root-level `route.py` is not guarded. Fixed in three review rounds:
   a bare name that is the last part of a named path counts as that path unless a root file of that name exists, and an
   over-long name can no longer crash the guard. Still carried, and caught later by the spec station's by-hand check (a spec
   dispatch each): a guarded path given only as a markdown link, and a shortened path such as `tests/operations_test.py`.
4. **The `factory` VM lost its DNS on 12-15 evening; TCP still worked.** Colima profiles share lima's `user-v2` network, which
   leases VM addresses by start order and forgets them on a reboot. Colima 0.10.3 wrote the VM's dnsmasq `listen-address` and
   `resolv.conf` once, with the address it had on 12-11 (`192.168.5.5`), and never rewrites them (a stop and start on 12-17
   left both untouched). After the reboot the VM got `.3`, dnsmasq could not bind and nothing answered; `ping` had misled the
   first diagnosis (ICMP is not routed on that network). The base image was not cached, so the build needed Docker Hub.
   Preflight handled it as designed (one line, exit 2, nothing written), but its line named the build, not the DNS. Fixed
   12-17 by pointing the resolver at the network's gateway, which does not depend on the lease (tracked in specter#438); a DNS probe
   in the preflight is in specter#647.
5. **The refusal comment was a write before the organizer knew its issue** (#649). The card guard runs inside the pick, and
   the organizer sets the issue whose stop label every write checks only after the pick returns. The comment's write asked
   for the labels of no issue, failed closed, and the run exited 1: no comment, and the next pick never read. The unit fake
   skipped the stop check on writes, so no case could see it; #649 sets the card as that issue before the comment and adds
   a case with a fake that keeps the real contract.
6. **A pass-list cite the build cannot cure was left to the gates** (#652). The Inspector's `done-2.md` cited 8
   `specter_run.py#...` symbols that no longer exist. The task touches only `docs/ui/brief.md`, and the Builder may neither edit
   the pass list nor add symbols outside its Touches. The pass-list check left every `symbol not found` to the gates, as if the
   build could add it, so two fix rounds and a Planner each failed G4 on the same 8 lines, after 62 min. #652 counts such a FAIL
   as a bad cite, so the Inspector gets its one retry before round 0, unless the cited file is one the Touches name (read as
   spec_lint reads them: globs, bare names, directories, repo prefixes).
7. **The spec station wrote a task's Touches where the kit does not read them** (specter#654). The buildable card's tasks.md had
   `Touches: docs/ui/SPECTER_UI_BRIEF.md` under task 2; the kit reads only a `- **Touches:**` bullet under `### Task N` in
   design.md (`orchestrator/core.py#touches`, spec_lint's TOUCHES). With no Touches seen, #652's check fails open by design,
   so run 10 met the same stale cites. The session added the bullet to the card's design.md on the story branch (step-in e).
   Filed, not fixed in v260 (the 12-17 timebox): a spec lint rule or the spec station's brief closes it.
8. **The spec station wrote a task no factory box can do** (specter#661). The buildable card's task 3 asked the Builder to run
   `sh tests/gates.sh --docker` and record the result in tasks.md. The box has no Docker, the run rules forbid edits to
   tasks.md, and the trusted gate round runs after the Builder's commit. Round 0's gates were green; the review blocked the
   missing record; the fix round asked for a decision. The session recorded the orchestrator's gate line and the design's
   Tests check under task 3 and ticked it (step-in h). Every task PR already carries the orchestrator's Gates block, so a
   "record the gates" task adds a round and nothing else.
9. **More CPUs did not speed up the in-box gate round** (specter#656). Run 9 on `box_cpus` 2: 800 s; run 11 on 6: 799 s.
   The host-side `gates.py --head` went from 330 s to 117 s on the same VM. The box is not CPU-bound; file I/O across the
   VM boundary is the first suspect (the gate box bind-mounts the export from the macOS host).

## Cost

3.79 USD in all (run 12 spent nothing on models): the planner's spec dispatches for the guarded copy card (0.58, run 4, dropped)
and the buildable card (0.86, run 8), and run 9's task 2 (0.86: Inspector 0.20, Builder 0.03 over two rounds, Planner fix 0.46,
build manager 0.17), run 10's task 2 (0.21: Inspector and Builder), and run 11's tasks 2 and 3 (1.28).

## Still to run

Nothing for v260. The scratch copy's story PR waits on the maintainer's final review, as REQ-V260-09 designs; the
recipe's port of that docs change to specter is a separate step, not part of this proof.

## Evidence

Journals in `~/.specter-run/journal/` on the maintainer's machine: `20261215T085548-28364` (run 2: preflight_built,
organize_stage, the story end), `20261215T090015-34988` (run 3: organize_held), `20261215T090217-40815` (run 4:
organize_stage, spec dispatch, usage), `20261215T210911-73492` (run 5: preflight_refused), `20261217T133639-77380` (run
6: preflight_built, organize_skip), `20261217T140637-19693` (run 7: organize_skip, the comment), `20261217T140725-20722`
(run 8: the spec station, usage), `20261217T153923-98460` and `20261217T153948-98692` (run 9: organize_stage,
story_pr_opened, task 2's dispatches, gates, escalated); `20261217T201623-39780` (run 10), `20261217T204546-63801` and
`20261217T211714-4493` (run 11), `20261217T221251-59132` (run 12: tip_gates, cleanup, story_end). Runs 9 to 11's work
dirs (their gate outputs and reports) were removed by run 12's story end, as REQ-V260-08 designs; the journals stay. Run
summaries in `~/.specter-run/v260-live/summary.txt`; the step-by-step log is on specter#604.
