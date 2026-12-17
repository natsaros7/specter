# Eval 2026-12-15: v260 live proof, the operations manager against the step-ins of 12-12 (#604)

Runs 1 to 12, 12-15 to 12-17. REQ-V260-11 asks for one run of the v210 card flow on the dogfood mirror, started with
`line.py` only, that counts step-ins against the 5 of 2026-12-12 by name. Two faults are planted: the box image removed from
the profile (built or refused in one line, never held) and a first pick naming only guarded paths (refused at 0 USD).

**Verdict: met at the fixed tip.** From `fbb7cbc` on (runs 7, 8 and 12), both plants and the story's end needed 0
operations-manager step-ins. Before it there was 1: the session dropped story #43 by hand, caused by the card-guard bug
fixed in #644 (12-12 step-in 2 below).
- The image plant passed both ways: built with no step-in (runs 2, 6), and refused in one line with the fix when the VM was
  offline (run 5).
- The guarded plant failed on the first try. The guard read bare names as root paths (#644), then the refusal comment's
  write failed closed (#649). At the fixed tip it refused dogfood#45 at the pick with one comment and 0 USD (run 7), and
  passed it over with no second comment in runs 8 and 12.
- The buildable story, dogfood#42, ran through the factory to its final review. Its end needed no step-in (run 12): the tip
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
| Mirror `main` | the sandbox from `bb6b728` (`027c927`), merged `-s ours` over the mirror's main (`be2a89b`) as `dd8c0b1`; pushed by the maintainer from his terminal (an admin fast-forward; the session's push was refused by its permission check) |
| Cleared before the run | the v241 story: its port specter#641 merged by the maintainer, then mirror PR dogfood#38 closed unmerged, dogfood#36 and its follow-up #40 closed, `orch/v241-dogfood-box-image-step/{integration,spec}` deleted (recipe section 1 step 5, done after run 2, see Findings 1) |
| Holds at start | dogfood#10, #11, #14, #15 (other features) |
| Runtime | container, `factory` Colima profile; `specter-box:0.2` removed before run 2 and again before run 5, still absent before run 6 (run 5's build had failed) |
| Config | `~/.specter-run/v260-live/config.json`, a copy of the v210 run's (platform repo `natsaros7/specter-dogfood`, bot `nikos-factory`, one maintainer login, `token_cmd` the factory App token script, no `queue` key); `organize.story_usd` default 15, `status_issue` unset |

## Controller runs

| Run | rc | Wall | What it did |
|---|---|---|---|
| line-1 | 2 | 8 s | refused at config: the session started it without `CLAUDE_CODE_OAUTH_TOKEN` in the environment; nothing written |
| line-2 | 0 | 37 s | preflight rebuilt `specter-box:0.2` (journal `preflight_built`, 4.1 s from the build cache); carried the leftover v210 story dogfood#36 (still picked) to story end: [the digest comment](https://github.com/natsaros7/specter-dogfood/issues/36#issuecomment-7729249606), 0 removed |
| line-3 | 1 | 20 s | dogfood#33 picked; it still carried its v210 story marker (`kinds-rung-comment`), so the organizer resumed that dropped story and held at the maintainer rung (`tasks.md is missing at the integration tip`) |
| line-4 | 0 | 121 s | dogfood#43 (a fresh copy of #33's card) picked; the card guard did not refuse it; the spec station wrote spec PR dogfood#44 (0.58 USD) and the story waited on spec approval |
| line-5 | 2 | 17 s | at `73ff4fc`, image removed again, dogfood#45 picked: preflight could not build the image and refused, `preflight: image specter-box:0.2 could not be built; fix: docker build -t specter-box:0.2 ~/.specter-run/wt/v260-int/orchestrator/container`; nothing written, the pick not read |
| line-6 | 1 | 18 s | 12-17, at `a895765`, after the VM's DNS fix: preflight rebuilt `specter-box:0.2` (journal `preflight_built`, 3.2 s); dogfood#45 refused at the pick (`organize_skip why=guarded`, paths `orchestrator/README.md`, `orchestrator/escalation.py`, `orchestrator/route.py`); then `organize: cannot read the plan issue's labels (gh exit 1)`, no comment on #45 (Findings 5) |
| line-7 | 0 | 16 s | at `fbb7cbc`, dogfood#45 still picked: `organize_skip why=guarded`, then [one comment](https://github.com/natsaros7/specter-dogfood/issues/45#issuecomment-7808529634) naming the three paths and the next action; no dispatch, 0 USD; `organize: no story to carry` |
| line-8 | 0 | 218 s | dogfood#42 picked; #45 passed over with no second comment; the spec station wrote `v260-ui-brief-citations` and spec PR [dogfood#46](https://github.com/natsaros7/specter-dogfood/pull/46) (0.86 USD); the story waits on spec approval. The spec's task 1 is a DECISION (Q1, the citation fix's scope) |
| line-9 | 1 | 3709 s | after the spec merge: the organizer staged #42's tasks and opened its story PR; task 2 ran the Inspector (round 0 pass list `done-2.md`), the Builder, two fix rounds (the last one a Planner) and stopped at the build manager's rung, hold [dogfood#48](https://github.com/natsaros7/specter-dogfood/issues/48): `gates still red after 2 fix rounds`, the same 8 G4 cite FAILs in each `gate-{0,1,2}.out`, 0.86 USD (Findings 6) |
| line-10 | 1 | 1595 s | at `f0a0d55` (#652 merged), hold dogfood#48 cleared: task 2's Inspector and Builder ran; the Builder's brief edit passed the design's Tests check, but its own G4 run failed on 9 pass-list cites (#652's check saw no Touches, Findings 7), so it asked for a decision; held at the board rung, [dogfood#49](https://github.com/natsaros7/specter-dogfood/issues/49), 0.21 USD |
| line-11 | 1 | 4849 s | at `f0a0d55`, after step-in e: task 2's Inspector got the #652 retry (its first list quoted stale cites), and the Builder and one gate round (799 s on 6 CPUs) passed. Merged by the bar as [dogfood#50](https://github.com/natsaros7/specter-dogfood/pull/50) with **0 fix rounds**. Task 3 ("record the gates in tasks.md") had green gates at 3402e77, then a review blocker for the missing record; the Builder may not edit tasks.md, so it asked for a decision; held, [dogfood#51](https://github.com/natsaros7/specter-dogfood/issues/51) (Findings 8). 1.28 USD |
| line-12 | 0 | 859 s | at `f0a0d55`, after step-in h: #45 passed over again; the story's end with no step-in: the tip gate on a fresh export of `3245903` in the gate container, green, its block [on the story PR](https://github.com/natsaros7/specter-dogfood/pull/47#issuecomment-7823157789) (809 s); cleanup removed 3 work dirs and 1 local branch, kept the live run's, 0 failed; [one digest comment](https://github.com/natsaros7/specter-dogfood/issues/42#issuecomment-7823166275) with the status, stale list and final-review command; then `waiting: final review`. 0 USD |

## Step-ins

The 5 of 2026-12-12 and what happened to each:

| 12-12 step-in | Owner | 12-15 to 12-17 |
|---|---|---|
| 1. hold release and image build (image missing) | operations manager | **0.** Run 2 built it; run 5 refused in one line with the fix; run 6 built it again. No hold any time. |
| 2. guarded story dropped by hand | operations manager | **1.** Story #43 dropped by the session (spec PR dogfood#44 closed, its two branches deleted, #43 unpicked and closed), caused by the card-guard bug fixed in #644. At the fixed tip, run 6 refused dogfood#45 at 0 USD but posted no comment and stopped (Findings 5); run 7 refused it with its comment, no step-in. |
| 3. the pick | maintainer | done by the session on the maintainer's login at his instruction (#33 on 12-15 "do it"; #45 on "do those steps"; #42 on 12-17 "go on"); a deviation from REQ-V260-11, as in v210 |
| 4. the spec merge | maintainer | the maintainer decided the spec's Q1 (a, the card's own scope); the session recorded `- decided:` on the spec branch and merged dogfood#46 on his login (12-17); a deviation as the picks |
| 5. config edit and hold release (`queue` key) | none (fixed in 0.14.0) | **0.** The config has no `queue` key; no hold. |

Session actions outside the 12-12 list, each named:

| # | What | Why | By whom |
|---|---|---|---|
| a | started line-1 without the token variable | the session's slip | session; no state changed |
| b | removed `specter:pick` and `specter:escalated` from dogfood#33 and closed it as superseded | the session chose a card that carried a v210 story marker (Findings 2) | session |
| c | closed dogfood#38, #36, #40 and deleted the v241 branches | recipe section 1 step 5, after the port merged | session, after the maintainer merged specter#641 |
| d | pointed the `factory` VM's resolver at the usernet gateway (`nameserver 192.168.5.2`), after a first fix to the VM's new IP | Findings 4: the environment, not a seat fault | the maintainer, from his terminal (the session may not edit `resolv.conf`) |
| e | added task 2's `- **Touches:**` bullet to dogfood#42's design.md on `orch/v260-ui-brief-citations/integration` (9bbc8e8) | Findings 7: the spec's shape, not the code | session at the board rung, on the maintainer's delegation |
| f | cleared holds dogfood#48 and #49 with a comment each | #48 after the fix #652 merged; #49 after step-in e | session at the build manager's and board rungs |
| g | `box_cpus` 2 → 6 and the `factory` VM 6 → 8 CPUs, from run 11 on | gate rounds took 13.5 min on 2 CPUs (specter#653); the maintainer: "give more power and cpus to collima if we need to" | session |
| h | recorded task 3's gate line and Tests check in dogfood#42's tasks.md and ticked task 3 (3245903) | Findings 8: the task could not be done in a box | session at the board rung, on the maintainer's delegation |
| i | cleared hold dogfood#51 | after step-in h | session at the board rung |
| j | stopped Colima `default`; `factory` 8 → 10 CPUs, 12 → 18 GiB; boxes 8 CPUs, 8g, from run 12 on | the maintainer: "stop default profile as well. right now lean heavy on factory to get going" | session, at the maintainer's word |

## Controller commands, by name

| Command | Count |
|---|---|
| `line.py` | 12 |
| `task` | 0 |
| `organize` alone | 0 |
| `merge_bar.py` (by the controller) | 0 |

Other commands the session ran, by kind: the sandbox build and mirror setup (`sandbox.sh`, a `-s ours` merge; the push
was the maintainer's), two `docker image rm specter-box:0.2` (the plant), label edits (#33, #43, #45), the drop of story
#43 (one PR close, two branch deletes), the v241 cleanup (setup row above), a by-hand `docker build` and `colima
restart` to diagnose run 5, and on 12-17 two `colima stop`/`start --activate=false` and container `nslookup` probes to
find and verify the DNS fix (Findings 4).

## Findings

1. **A ported mirror story that stays open holds the organizer's one slot.** dogfood#36 still carried `specter:pick` from v210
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
7. **The spec station wrote a task's Touches where the kit does not read them** (specter#654). dogfood#42's tasks.md had
   `Touches: docs/ui/SPECTER_UI_BRIEF.md` under task 2; the kit reads only a `- **Touches:**` bullet under `### Task N` in
   design.md (`orchestrator/core.py#touches`, spec_lint's TOUCHES). With no Touches seen, #652's check fails open by design,
   so run 10 met the same stale cites. The session added the bullet to the card's design.md on the story branch (step-in e).
   Filed, not fixed in v260 (the 12-17 timebox): a spec lint rule or the spec station's brief closes it.
8. **The spec station wrote a task no factory box can do** (specter#661). dogfood#42's task 3 asked the Builder to run
   `sh tests/gates.sh --docker` and record the result in tasks.md. The box has no Docker, the run rules forbid edits to
   tasks.md, and the trusted gate round runs after the Builder's commit. Round 0's gates were green; the review blocked the
   missing record; the fix round asked for a decision. The session recorded the orchestrator's gate line and the design's
   Tests check under task 3 and ticked it (step-in h). Every task PR already carries the orchestrator's Gates block, so a
   "record the gates" task adds a round and nothing else.
9. **More CPUs did not speed up the in-box gate round** (specter#656). Run 9 on `box_cpus` 2: 800 s; run 11 on 6: 799 s.
   The host-side `gates.py --head` went from 330 s to 117 s on the same VM. The box is not CPU-bound; file I/O across the
   VM boundary is the first suspect (the gate box bind-mounts the export from the macOS host).

## Cost

3.79 USD in all (run 12 spent nothing on models): the planner's spec dispatches for dogfood#43 (0.58, run 4, dropped)
and dogfood#42 (0.86, run 8), and run 9's task 2 (0.86: Inspector 0.20, Builder 0.03 over two rounds, Planner fix 0.46,
build manager 0.17), run 10's task 2 (0.21: Inspector and Builder), and run 11's tasks 2 and 3 (1.28).

## Still to run

Nothing for v260. The mirror's story PR dogfood#47 waits on the maintainer's final review, as REQ-V260-09 designs; the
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
