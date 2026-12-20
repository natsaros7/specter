# Eval 2026-12-09: R3 run 3, seven single tasks on specter with the v180 manager seats (#329)

The third R3 run, with the same shape as [run 2](2026-12-04-specter-r3-run2.md). Each call runs one task against a scratch
copy of specter, with the container runtime, real agents and a plan issue on the scratch copy. The workload is the v190 pack
(`.specs/features/v190-r3-run3/`). The maintainer approved it on 2026-12-08 with a 20 USD cap.

The runners: the Builder is `claude-haiku-5-5`; the Inspector and the Planner are `claude-opus-5-5`, all in `acceptEdits`
mode. The plan, the stop rule and each task's expected outcome are in `~/.specter-run/r3run3/PLAN.md`. The builder reads
the spec, so the expectations are kept out of it.

| Scratch copy `main` | Orchestrator under test | Driver |
|---|---|---|
| `0cb9371` throughout | the v180 story head (tasks 2-4), then main `a45458a` (v180 + #482) | #329's inline driver, one call per task |

Every number comes from the journals (`~/.specter-run/journal/<run>.jsonl`). Cost is the sum of `total_cost_usd` over the
`usage` events.

## Result

| Task | Outcome | Scratch-copy item | Expected | Match | Dispatches | Fix rounds | Cost (USD) |
|---|---|---|---|---|---|---|---|
| 2 Trade-offs v090, v095 (#221) | released by the operations seat: the builder exited 0 with no report | none | ready PR | defect (#458) | 3 | 0 | 0.44 |
| 3 lone CR in `install.py` (#206) | ready PR | task PR | ready PR after up to 2 fix rounds | yes | 5 | 1 | 1.39 |
| 4 v100 pinned cites (#195) | escalated `decision` at board in round 2 | escalation issue | ready PR | defect (#477) | 4 | 2 | 0.64 |
| 5 ord-142 Trade-offs (#221) | ready PR | task PR | ready PR | yes | 3 | 0 | 0.69 |
| 6 roadmap `today` + deck FILES (#393) | ready PR | task PR | ready PR, or a gates/review halt | yes | 3 | 0 | 1.25 |
| 7 `upgrading.md` (#387) | ready PR | task PR | ready PR | yes | 3 | 0 | 0.83 |
| 8 ONBOARDING template (#95) | ready PR | task PR | ready PR | yes | 3 | 0 | 0.66 |
| 2, rerun after #460 | ready PR | task PR | ready PR | yes | 3 | 0 | 0.66 |
| 4, rerun after #477 | ready PR; the pass list failed the citation check once and was re-asked | task PR | ready PR | yes | 4 | 0 | 0.80 |

**Seven of seven tasks delivered, for 7.36 USD of the 20 USD cap.** Two first attempts hit factory defects. Both were fixed
test first and merged before the reruns: #460 on the v180 story (when a builder exits 0 without a report, the run takes
the runner's final result as the report and goes on) and #482 on main (the pass list's citations are checked before round 0). A rerun after a fix is not a retry
of a valid escalation: the maintainer cleared task 4's escalation label himself, as resume row 14 requires.

## What this run exercised for the first time

- **The v180 manager seats on a live run.** The operations seat released task 2's halt (one `manager_call`, journal
  `released`). The release was right for the symptom, but it hid the defect behind it. #458 and #460 fixed the cause.
- **The pass-list citation check (#477, #482).** It ran in every run from task 5 on. It was clean on the first try in
  tasks 5 to 8 and in the task 2 rerun. In the task 4 rerun it caught the same defect that stopped the first attempt, asked
  the Inspector once more with the FAIL lines quoted, and the clean list went on to the build.
- **Zero fix rounds in six of the seven deliveries.** Only task 3 needed one. Its gates were green in round 0, but the
  Inspector blocked on a duplicate `### Fixed` heading in `CHANGELOG.md`, and the round 1 commit fixed only that file.

## Platform writes

All writes went to the scratch copy, through `orch/v190-r3-run3/*` branches and their PRs, issues and comments. Nothing was written
outside them, so the stop rule's write check held.

- PRs: seven task PRs (ready, not drafts).
- Follow-up issues for the reviews' advisories: five (tasks 3, 5, 7, 2 and 4). They exist only on the
  scratch copy; the port PR's review triages them for specter.
- One escalation issue (task 4). The maintainer cleared it, the rerun reset at row 14, and the controller closed it.

## Findings

1. **Every "delivered" was graded by the factory itself.** The gates and the Inspector's review are the only judges of these
   seven PRs, and no person has read them yet. Gates prove form: citations resolve, files parse, the hygiene counts hold.
   They do not prove that `upgrading.md` helps someone upgrade. The maintainer said on 2026-12-09 that he would trust a
   result he can judge on a repo where he knows what he wants. So R3's remaining count moves to that run (phase P4 in the
   #343 project plan), not to more doc tasks here.
2. **A seat's release can hide a defect.** The operations seat did the right thing with task 2's halt, but a release
   carries no signal that the factory, not the task, was at fault. Suggest a release record line that names the suspected
   factory defect, so the retro sees it.
3. **The workload was mostly docs.** Six of seven tasks changed Markdown, SVG or a generator. Run 3 shows the loop is stable
   on small spot tasks. It says little about code tasks, where run 2's escalations came from.

## R3 count

The counting rule the maintainer set on 2026-12-08: a task counts once when the factory delivers it or escalates it at the
right rung. Runs 1 and 2 left R3 at 7 of 20. Run 3 adds 7, all deliveries, so **14 of 20** (10 of 20 if only deliveries
counted). The maintainer reviews R3 at 20. Per finding 1, the last 6 come from a code story on a real repo he knows.

## Ported to specter

The seven deliveries are ported in one PR, with one commit range per task (`cherry-pick -x` from the scratch copy's branches), plus
this report and the v190 ticks. Task 6's port fixes #393's items 1 and 7, which the 0.13.0 VERSION bump needs. No gate
runs the diagram generator's `check` (#389), so the release step must regenerate the roadmap after the bump. Per v190's
design (Spec and doc impact), only #206 closes; #195, #221, #387, #393 and #95 stay open for their remaining parts.

## Evidence

- `~/.specter-run/r3run3/summary.txt` (one line per call and per check against the plan) and `v190-<n>[-rerun].log`.
- Journals: `20261209T075539-76236` (2), `20261209T075842-84532` (3), `20261209T084256-30137` (4),
  `20261209T125527-70395` (5), `20261209T130644-4060` (6), `20261209T131817-20099` (7), `20261209T132936-28736` (8),
  `20261209T133957-39483` (2 rerun), `20261209T135021-51643` (4 rerun).
- #329's comments, one per task.

## Retro notes

- Stop at a defect, fix it test first, rerun once: this worked twice in one day.
- The factory reviewing itself is the next trust gap. Close it with a real-repo run graded by the maintainer, not with a
  higher task count.
