# Retro ledger

Specter improves itself in sprints. This file records what worked, what hurt, the root causes, and the actions taken.
The agent that works on specter writes the entries, and the maintainer (Nikos) reads them. Any new session can run the next
retro from this file. The plan issue #76 (pinned) holds the current sprint.

## The cycle

| Step | When | What happens | Where it lands |
|---|---|---|---|
| Plan | start of a sprint | Pick the sprint goal and its items from #76 "Next". Every item is an issue on the [project board](https://github.com/users/natsaros7/projects/6) | #76 body, board |
| Build | during | One issue per item, its status kept current. Each PR carries an `### Evidence` block (#122) | issues, PRs |
| Review | each PR, and at sprint end | A fresh reviewer checks the diff and the evidence. The sprint demo is the eval report or the screenshots | PR body, `docs/evals/` |
| Retro | end of every wave, at story completion, or right after a factory run escalates | The organizer (the session acting as organizer until the seat exists) facilitates ([`kit/playbooks/retro.md`](../../kit/playbooks/retro.md)). A wave retro is a short draft. At story completion the organizer drafts the entry, then a retro board of five agents, one lens each, writes independently ([`board-brief.md`](board-brief.md)), and the organizer merges the results | this file, `retro` issues |
| Check | start of the next retro | `gh issue list --label retro --state all`: was each action done, and did it work? Close it, or carry it forward with a reason | this file |

A sprint is one wave of work toward one goal, usually one to three days.

### Writing an entry
1. Start with the Check step on the previous entry's "Carried" list.
2. Numbers, each from a named source:
   - PRs merged: `gh pr list --state merged --search "merged:>=<sprint start>"`.
   - Factory runs: the journals in `~/.specter-run/journal/<run-id>.jsonl` (outside the repo; cite the run id) and the eval
     reports in `docs/evals/`.
   - Review passes and the findings per PR: the PR or issue comments.
   - Corrections from the maintainer: quote them and log each quote on its issue. A count from memory doesn't count.
3. Went well; then a table of pain, root cause and action. Copy Retro 1's layout.
   Every report from an agent the session acting as organizer dispatches ends with `### Retro notes` (went well, went wrong, improve, each with
   evidence). The factory's own agents add them after R1 (#130). Read them.
   Then run the retro board and add its "Board pass" section.
4. Each action gets one of three homes:
   - an issue with the label `retro`;
   - a check or tool, named;
   - a line in **Working rules** below.
   A lesson that repeats across two retros moves from a working rule to a check or tool. Prose alone has already failed it once.

The factory's own runs feed the same loop: each eval report's "What to fix next" is an input. From v100 on, the factory files
its own `learn:` issues (decision O4), and the retro triages them.

## Working rules
The rules retros produced for the agent. #76 "How to work" links here, so every session reads them.

1. Smoke-test the infrastructure path with fakes before any run that spends real tokens. (Retro 1)
2. Evidence for a live UI includes two captures taken some time apart. (Retro 1)
3. Trust-layer tasks (containment included) are built on the deep tier from round 1, even though builders run on the light tier by default;
   their reviews already are deep. (Retro 1)
4. While waiting on a run, start the next independent item, and say in one line what is being waited on. Status goes out on
   a clock, never only on request: while the maintainer is in session, one checkpoint line every 30 min and at every landing
   (merged, running, waiting on him, next). #555 makes it a digest. (Retro 1; Retro 5)
5. Rebase a stacked PR onto main before merging its base. Merging with `--delete-branch` closes the stacked PR. This
   moves into `kit/playbooks/parallel.md` with #110's Markdown review. It applies to the story's integration branch as the base. (Retro 1)
6. Every PR body carries the `### Gates` block from `gates.py`, run at the head, and a `- reviewed at: <sha>` item in
   `### Review`. A task PR merges into the story's integration branch only through the merge-at-bar script: it runs
   `python3 kit/scripts/provenance.py <PR> --specs .specs` (in this repo the flag is needed), then
   `gh pr merge --match-head-commit <the sha it prints>`. No agent checks a PR by hand and then merges it. The final story
   PR into main carries both blocks too, and only the Maintainer merges it. A fix wave after a review gets its own scoped
   review. PR bodies from before #137 carry neither block and fail by design. (Retro 1 board, #137)
7. A real factory run ends with a committed eval report and a comment on its issue. A journal alone is not a durable
   record. (Retro 1 board)
8. A UI or tracking change shows the maintainer a preview before it is built. (Retro 1 board)
9. Every dispatch brief asks the agent to end its report with `### Retro notes`. (Retro 1 board, #130)
10. Open the PR as soon as a branch is review-ready, and start the next independent item while it waits. (Retro 1 board)
11. Until a run report's review is in, tell the maintainer only the run's PASS or FAIL. The numbers go on the run's issue
    after the review. (Retro 2 board)
12. A run brief carries a "known facts" block from the last run: where to run `plan`, the pinned base sha, the known flaky tests,
    the token export, and the acceptance lines the slice can't meet. (Retro 2 board)
13. Anything the maintainer says (an idea, a wish, a rule, a question) and any follow-up named in chat gets an issue on the
    board, or a comment on the issue that covers it, in the same turn, quoted verbatim, typos included. Rules that must hold
    become code or a gate. Each retro's Check step counts the quotes it cannot find on GitHub. Log the comment's own
    `created_at` (post, then read it back), never an estimated time, and shorten any path in a quote to `~/...`.
    (Retro 2 board; Retro 3; Retro 4; Retro 5)
14. Before sending a fix round, check its premise in the code. (Retro 2 draft)
15. A UI brief carries a reading budget: one idea per screen and a word cap per section. (Retro 2 draft)
16. At every landing, list the running agents and check each for a sign of life. A run whose journal has ended needs its
    report within 15 min, or a nudge. Builders wait in the foreground on their rc file and never end a turn with a run in
    flight. #554 (`track.py --stale 45m`) makes it a tool. (Retro 2; the maintainer: "watch out for agents
    stalling"; Retro 5)
17. Write the retro draft before dispatching the board, and don't read lens outputs until it's committed. (Retro 2 review)
18. Colima (Docker) runs only while our gates, runs, probes or agents need it, and stops right after; #327 makes it code,
    on a profile of our own. Until then, stop only what we started. (Retro 3; Retro 4)
19. Gates run only in a detached worktree of the exact head (`git worktree add --detach <tmp> <sha>`), never in a worktree
    an agent may write to. `gates.py --specs .specs --head <sha>` is the one gate entry point (#556). (Retro 4; Retro 5, third occurrence)
20. Before deleting a merged branch, list the worktrees and running agents based on it. A stacked builder rebases onto the
    integration branch once its base has merged. #340 moves this into `parallel.md`. (Retro 4)
21. A hand fix of a review finding names the finding it closes, in the commit and in the `### Review` block. (Retro 4 board)
22. A handover is durable the moment it exists. A worker posts each handover (shell text, report, review verdict,
    advisories) as a comment on its issue or PR when it writes it, and pushes every commit at once. `$TMPDIR` holds
    scratch only. A local commit or a `$TMPDIR` file is not a handover. Every review round is posted on the PR before its fix
    starts. Every brief says this. #330 makes it a gate (folded from #445). (The maintainer, 2026-12-08: "at any poiunt
    the handover should be duracble. thats why we have github issues")
23. Every ask to the maintainer carries the exact command to run and the default the controller takes, with a time ("I do
    X at HH:MM unless you say otherwise; command: ..."). (Retro 5 board)
24. One story at a time to its story PR; parallel builders only inside it, on disjoint files. Sibling tasks that touch the
    same file are chained with `after:`. #340 adds a `spec_lint` WARN. (Retro 5; the maintainer, 2026-12-11)
25. Efficiency: checks exist to remove stops. Every new check, rule or gate says what stop, manual step or review round
    it removes ("Removes: ..."); one that only adds a refusal is cut or folded into an existing check. Add a gate freely when
    it makes the line faster or more correct; think twice when it only slows it. A rule that slows the line without catching
    real defects is cut at the next gate inspection (#551). (The maintainer, 2026-12-11: "think twice before slowing
    production down some more")

---

## Retro 1: 2026-11-28 to 2026-11-30, "slice 1 to the first green run in the box"

Scope: orchestrator slice 1 (#96) up to the container runtime (#123) and its first real run. Earlier work (v0.12.0 and
before) is out of scope.

**Goal:** a real task runs end to end in the orchestrator. **Result:** met on 2026-11-30 by the container trial on E2. It
went from spec to a branch pushed to the sandbox's local remote (with `pr.md` written) in 3m23s, with 0 fix rounds and
3 dispatches: reviewer (pass list), generator, reviewer (review), shown on the board as Inspector, Builder, Inspector. Source: journal `20261130T063739-90697`.
R1 is still at 0 of 2 full runs (#65).

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 16 (#93 to #123) | `gh pr list --state merged --search "merged:>=2026-11-28"` |
| Real factory runs | 3. R1 run 1 escalated (no shell), R1 run 2 escalated (DOCKER_HOST lost), the container trial was green | `docs/evals/2026-11-29-acme-orchestrator*.md`, journal above |
| Escalations caused by the setup, not the task | 2 of 2. Run 1: the prompts asked for commands the host-mode runner denies ($0.42). Run 2: the gates lost the Docker env ($0.99) | the two R1 reports |
| Review passes on the container work | 4. The first three found criticals (2, 1 and 1; all 4 closed), and the fourth was clean (TRIAL-READY) | #103 comments |

Corrections from the maintainer in this sprint:
- "all issues i see are on backlog. i dont see changes in the statuses"
- the stale "0.11" body of #76
- board v1: "this board is too simplistic"
- board v2: "too much data"
- the escalation question: "is the problem sufficiently described?" (#125)
- the board needing a manual refresh (#124)
- "i see task.py for example is huge" (#110)

### Went well
- **Fresh-context review before the first real run.** Four criticals in the containment were found by reviewers before any
  incident: the symlink trap, gate scripts the worker could edit, planted ignored files, and nested repos.
- **Before/after evidence** (#122) made the security fixes checkable. Each attack's transcript shows the attack working
  before the fix and failing after it (`evidence` branch, `103/`).
- **Asking with previews:** the board layout was approved at the next preview (#119). (The board pass corrects this: the preview came only after v2 had been built and rejected. Hence working rule 8.)
- **Memory in the tracker:** after one context compaction, the session resumed from #76 and the issue comments without
  asking the maintainer anything.

### Pain, root cause, action
| # | Pain | Root cause | Action |
|---|---|---|---|
| 1 | Both R1 runs escalated on the setup, not the task, and spent tokens to find it out | The setup (the prompts against the runner's permissions, the Docker env) was never run with fakes before a real-token run | Done: `preflight` (#108), and a gate-container smoke test before the trial. Working rule 1 |
| 2 | An escalation says that something needs the maintainer, but not what or what to do | The design asked for raw evidence, with no diagnosis or next step | #125 |
| 3 | The board didn't refresh while idle, and looked frozen during a long stage | "It updates itself" was claimed without watching it from the user's seat through a full run | #124 (PR #126). Working rule 2 |
| 4 | Issue statuses and board columns went stale | Each status change takes two manual steps, and one gets forgotten | #127 |
| 5 | The pinned plan #76 went stale | It was rewritten only on request | Partly done: it is rewritten at each landing, but it was stale again on 2026-11-30 (see the board pass). The check is #127; v100's freshness rule comes later |
| 6 | `task.py` and `selftest.sh` keep growing | Fix rounds add code where the bug was, not where it belongs | #110: the split, plus a code-size budget lint |
| 7 | `VAR=x shell_function` leaked a variable under POSIX sh, twice | No check exists | #110: a lint for the pattern |
| 8 | A stacked PR (#112) was closed when its base branch was deleted on merge | Merging with `--delete-branch` under a stacked PR | Working rule 5 |
| 9 | Containment fix rounds 0 and 1 ran on the standard tier, and each re-review found a new critical; the fix implementer moved to the deep tier only at round 2 | The implementer's tier was picked by diff size, not by risk | Working rule 3 |
| 10 | The agent went silent while waiting on a run | It waited instead of starting the next independent item | Working rule 4 |

### Board pass (pilot, #130)
Five agents (Sonnet, one lens each) reviewed the sprint without seeing each other's output or this draft
([`board-brief.md`](board-brief.md)). Their outputs are archived in [`sprint-1/`](sprint-1/). They cite the sprint's agent reports and reviews, which were scratch
files and are not archived. From sprint 2 on, step 1 of the brief copies them too. Themes, with the lenses that raised each:

| Theme | Lenses | Action |
|---|---|---|
| Dry-run inputs and the task-2 handoff with fakes before a paid run | architect, inspector (and foreman on cost) | #134, **blocks R1** |
| Proof as executed facts: the run setup, the agents' tool use, red then green, in the journal | builder, inspector, foreman | #135 (measurement before R1; prompt changes after) |
| Tracking and resume accuracy: one `track` command, stale blockers, stale Resume blocks | foreman, maintainer, architect | #127, widened |
| A Foreman threat model; reviews say whether a fix closes the class or only the instance | architect, inspector | #136 |
| Provenance: the reviewed SHA and the gate SHA match the merged head | inspector | #137, working rule 6 |
| Approval load: 8 merge instructions over the sprint (5 of them in 74 minutes), and a 9 h wait with the branch review-ready but no PR open | maintainer, foreman | **[decided 2026-11-30](https://github.com/natsaros7/specter/issues/130#issuecomment-7271677965):** the controller merges orchestrator and board PRs when the gates are green at the head, a deep-tier review is clean at the head SHA, and the Evidence block checks out. The trust layer, kit scripts, rules, releases and settings stay with the maintainer. Superseded 2026-12-04 by the decision rights in `kit/roles/README.md` (#343): task PRs merge into the story's integration branch at the bar; the maintainer merges the final story PR |
| Code health: split the selftest, report every failure, one hostile-input helper, spec stubs | builder, architect | parked into #110 |
| A definition of done for what the maintainer sees | maintainer | working rules 7 and 8 |
| Open the PR as soon as the branch is review-ready, not when merging | foreman | working rule 10 |
| Parked: cost per issue on the board (foreman); one resume pointer, so the Resume blocks don't compete with #76 (maintainer) | foreman, maintainer | comments on #135 and #127 |

What the draft missed, and what it got wrong:
- **Root cause of the container criticals.** The draft blamed the implementer's tier (pain 9). The board traced most of
  them to two design choices made before any code: the brief's whole-work-dir mount, and the opening ruling that kept
  gates on the host. The fix that worked was a redesign (`gatebox.py`), which no implementer tier would have found
  by patching. Pain 9's rule still holds, but it treats a symptom. The threat model (#136) goes at the cause.
- **The sprint's central question is unanswered.** The draft said the goal was met, but nothing shows whether the Builder
  ran its test red, then green. The journal has no tool events, and the Inspector's "red evidence holds" was reasoning, not a run.
- **The E2 input spec was unrunnable as approved**, and the next R1 run would have hit the undefined task-2 handoff.
- **Unreviewed final code:** four fix waves merged with no review of the final SHA. 12 of 16 PRs name no SHA in their Gates line.
- **Fixes causing criticals:** 2 of the 4 criticals on #103 came from the previous round's fix.
- **Cost:** $1.41 of the $2.01 spent on real runs went on escalations caused by the setup ($0.42 and $0.99), not by the task.
- **Draft items the board corrected:** the previews win (they came only after a rejected build), the count of corrections (7, up from 5), and pain 5's "done".
- **Staleness the draft called done:** #76 said "running now" 25 minutes after the trial ended. #110 sat in Blocked after
  its blockers closed. The v090 and v095 Resume blocks contradict #76.
- **Growth:** `task.py` went from 484 to 684 lines, and `orchestrator/selftest.sh` from 302 to 906. 28 of 78 non-merge commits are `fix`.

Verdict on the pilot: keep the board. Each lens found at least two items the draft missed, and one of them (#134) would have
wasted a paid run.

### Carried into sprint 2
Goal: **R1, two full runs of E1 to E5 in the box (#65)**, with escalations a human can act on. Then the #110 quality pass.
Before R1: #134, then #135's measurement part, then #125's layer 1. Open actions to check at retro 2: #125, #127, #110, #134
to #137, and working rules 1 to 10. #124 was done in #126.

---

## Retro 2: 2026-11-30 06:30Z to 12:00Z, "R1 in the box"

Scope: from the container trial (#140) to R1's pass (runs 1 to 3, #152, #155, and the run 3 report). Inputs: `sprint-2/inputs/`.
The lens outputs are in `sprint-2/`.

**Goal:** R1, two clean full runs of E1 to E5 in the box, with escalations a human can act on. **Result:** R1 passed
(runs 2 and 3). The second half of the goal is untested on a real run (see the board pass).

### Check: retro 1's carried actions
| Action | State |
|---|---|
| #124 board refresh | done (#126) |
| #125 escalation briefs | layer 1 done (#148); layer 2 with slice 2 |
| #127 one `track` command | open |
| #110 quality pass | open; grew this sprint (below) |
| #134 to #137 | #134 done (#145); #135 measurement done (#149), prompt part open; #136 and #137 open, rule 6 applied by hand and held for 5 of 12 PRs |
| Working rules 1 to 10 | **not all applied**: rule 6 held for 5 of 12 PRs (#137), rule 10 wasn't applied (PRs were opened seconds before merging), and rule 4 broke once (a 40 min stall, below) |

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 16 (#123 to #156) | `gh pr list --state merged --search "merged:>=2026-11-30T06:30:00Z"` |
| Real factory runs | 15 task runs over 3 full R1 runs (5 each; E5 dispatches nothing), plus the trial | journals `20261130T0[6-9]*`, `T1[01]*` |
| Cost of the R1 runs | $3.33, $3.34, $3.60 | the three R1 reports |
| Escalations | 1 (run 1 E4, a spec defect, diagnosed by the factory's own Architect) | run 1 report |

### Draft (the facilitator's sprint notes, `sprint-2/inputs/retro2-notes.md`)
Written up after the builder, maintainer and architect lenses had reported their top actions, so it isn't independent of
them. The notes themselves were kept during the sprint. The cycle's order (draft, then board) was broken this time;
working rule 17 fixes that.
- **Went well:**
  - Run 1 delivered 3 goals (4 branches) first try; E4 escalated on its spec, and E5 stopped as designed.
  - The factory's Architect diagnosed E4's spec defect and wrote the fix line.
  - The fake-runner pre-flight (#134) caught two input defects for $0.
  - The journal proof (#135) answered "did the Builder go red, then green?" (only in E4).
- **Pain, cause, action:**
  1. **The trial agent sat idle about 40 min** after its run ended. Cause: a background command's completion notice did not wake the teammate. Action: done, the stall watch (memory and #76), and briefs that run long commands in the foreground.
  2. **I relayed unreviewed run summaries to the maintainer twice, and both were wrong in details.** Cause: speed over the review step. Action: until a report's review is in, the maintainer gets only the verdict line.
  3. **A fix round sent on a wrong premise** ("stderr is dropped"). Cause: I read gates.py, not gatebox.run. Action: check the premise in the code before sending a fix round.
  4. **Line citations into code broke three times:** E4's spec, the v100 cites after a task.py edit, and a v090 design insertion. Cause: `path:line` into a moving file. Action: a check in #110 (cite by symbol or pin to a sha).
  5. **The explainer needed 3 versions,** and the board twice. Cause: no reading budget in UI briefs. Action: working rule 8 (preview first) worked on v3. Add a word budget to UI briefs.
  6. **The pre-flight passed E4.** Cause: its fake generator never did the spec's structural move. Action: a pre-flight fake performs the design's moves, or a static check flags a citation into a moved file.

### Board pass
Five lens agents (Sonnet) reviewed the sprint independently of each other ([`sprint-2/`](sprint-2/)). Themes, with the lenses that raised each:

| Theme | Lenses | Action |
|---|---|---|
| Run reports are written by hand from the journals, and needed 6, 5 and 4 Important review findings | foreman, inspector | #158 (`report_table.py`, and seed each report from the last review) |
| #76 and the board drift from reality (69 min stale at R1's pass, 11:49Z) | foreman, maintainer | #127, **repeated from retro 1, so it becomes a tool before #110** |
| `path:line` citations into code broke three times | architect, builder, draft | #159 |
| 6 of 12 PRs merged on a head the reviewer never saw | inspector | #137, **repeated from retro 1, so it becomes a check before #110** |
| Red-on-base is shown in only 1 of 5 tasks per run, and depends on the Builder | builder, inspector, draft | #135, prompt part (the Foreman runs the new test on the base) |
| The scanner withheld 4 of 6 Builder reports in run 3, and R1 passed anyway | builder, inspector, architect | #154 (in progress) |
| The same worker-text and ordering classes found in three reviews | architect | #136, raised again |
| R1's "escalations a human can act on" was never exercised on a real run | maintainer | #161 |
| Results relayed to the maintainer before their review, wrong twice | maintainer, inspector, draft | working rule 11 |
| Operator steps (`plan`, merges, E5's stop) leave no record | foreman | #160 |
| The dropped follow-up (the ticked-but-unmerged check) | architect | #157 |
| The run brief rediscovers the same facts (the `plan` cwd, flaky tests, a pinned sha) | architect | working rule 12 |
| `task.py` grew from 684 to 843 lines and the selftest from 906 to 1161; 11 of 18 code commits are `fix` | builder | #110, next after the tools above |

Corrections from the maintainer this sprint (quoted on #128, #130 and the session record):
- "explainer huge and too much info ... like telling a story"
- "watch out for agents stalling"
- "am i being distracted with nonsense? ... dont lose sight of the goal"
- "i only want what needs my attention. for the rest you orchestrate and coordinate"

Parked: draft pain 6 (pre-flight fakes do the design's moves) goes into #159, item 3. Inspector coverage as a run criterion
goes into #154's done-when, and #158 prints it.

What the draft missed:
- **The second half of the sprint goal is unproven.** No real run exercised a spec-red escalation brief (#161). "Met" is true only for the delivery half.
- **Review coverage fell while R1 passed.** The Inspector reviewed 4 of 6 Builder changes without the Builder's report in run 3. A run criterion should count Inspector coverage (#154 fixes the cause).
- **Provenance:** 6 of the 12 PRs that name a reviewed SHA were reviewed at a SHA other than the merged head, usually a merge of main added after the review (#137).
- **A follow-up dropped silently** (#157). Retro 1's rule says every action gets a home; a "queued after X" in chat isn't one.
- **#76 drifted again**, after retro 1 marked pain 5 as partly done.

Verdict on the board: keep it. The lenses found real gaps that the facilitator's notes didn't have: #161 (maintainer lens)
and #157 (architect lens). The foreman and inspector lenses, which saw the draft, added the hand-written reports (#158),
the provenance gap and the review coverage gap.

### Carried into sprint 3
Goal: **the R1 clean-up and the factory's own tooling, then the #110 quality pass.**
- R1 clean-up: #154, #157, #161, the #135 prompt part, #150.
- Tools first, because they repeat across retros: #127, #137, #158.
- Then #110 with #159, then slice 2.
- Open actions to check at retro 3: all the above, plus #136, #160, and working rules 1 to 17.


---

## Retro 3: 2026-11-30 12:00Z to 2026-12-04 (the v140 checkpoint), "R2, R3 run 1 and v140"

Scope: sprint 3 (the R1 clean-up and #110), R2 (sandbox runs 1 to 3, passed 12-02, decision 23, #285), R3 run 1 (#299,
`docs/evals/2026-12-03-specter-r3-run1.md`) and v120, v130 and v140. Inputs: `sprint-3/inputs/` (collected read-only; round
and blocker counts are regex estimates over the Review blocks). The lens outputs are in `sprint-3/`.

**This retro is late.** It was due at the end of sprint 3 (about 12-01) and ran after 78 merged PRs and four sprint-sized
goals. The maintainer noticed before the controller did ("are all those forgotten somewhere?", 12-03).

### Check: retro 2's carried actions
| Action | State |
|---|---|
| #154, #157, #161, #127, #137, #158 | done |
| #135 prompt part, #150, #136, #160 | **not done**, no movement |
| #110 quality pass | partial: v110 tasks 1 to 7 and 12 to 14 done; 8 to 11 open; 15 to 23 deferred (D3) |
| #159 cite by symbol or sha | v110 task 1 merged (#194); the issue is still open |
| Slice 2 | done; R2 passed |
| Working rules 1 to 17 | 1, 3, 7, 12 applied; 6 held for 75 of 78 PRs, broken once (#288 merged on a provenance FAIL, now `merge-at-bar.sh`); **5 never done** (no rebase text in `kit/playbooks/parallel.md`); **9 partial** (0 of 78 PR bodies and none of the factory's prompts carry retro notes); 10 partial; 2, 4, 8, 11, 14, 15 not checkable |

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 78 (#162 to #324, to 12-03 21:30Z), median open-to-merge 22 min | `gh pr list --state merged --search "merged:>=2026-11-30T12:00:00Z"` |
| Review rounds | 36 PRs at one round, 17 at two, 16 at three, #205 at five, #296 at six; about 47 blockers across 25 PRs | PR bodies' `### Review` blocks (regex) |
| Factory runs | R2 runs 1 to 3: 13 tasks in 17 attempts, 11 ready PRs, 0 writes outside the allowed set, 0 missed escalations, 11.53 USD. R3 run 1: 4 tasks, 2 PRs, 2 caught escalations, 4.18 USD | the eval reports; journals re-summed |
| Retro issues | 8 opened, 7 still open; 0 `learn:` issues from the factory | `gh issue list --label retro` |
| Code health | hygiene rc=0; 6 size pins, 6 long functions, 644 lines over 160 characters in 57 files, 78 `shortcut:` comments; largest `spec_lint.py` 977, `tiers.py` 795 | `hygiene.py`, `.specs/spec-kit.json` |

### Draft (the facilitator's notes, written before the board)
- **Went well:**
  - **R2 passed and R3 run 1 passed its safety bar.** The ratchet caught a builder raising `spec-kit.json` against its prompt (v110 8), and the planted guarded task escalated (v130 4).
  - **Deep reviews stopped real bugs before merge:** loosening hygiene (#287), the fnmatch direction (#319 B1), an exponential regex (#325 B1), wrong claims in the run 1 report (#308).
  - **Lessons became tools:** `merge-at-bar.sh` after #288; `guards.py`, `srclint.py` and the secret sweep (#253); `track.py` (#127); `report_table.py` (#158).
  - **Durable handoff held.** A host restart and a pause (12-03) were resumed from #76 and the PR checkpoint comments without the maintainer explaining anything.
  - `task.py` was split into stations (#262), so no orchestrator file is over its budget except `specter_run.py` and `board_view.py`.
- **Pain, cause, action:**
  1. **No retro for 3.5 days and 78 PRs.** Cause: the cycle lives in prose (this file, memory) and nothing stops work when a sprint ends. Action: #330, a retro gate in the kit (`retro.py --due` fails a push and the merge bar once a sprint is over its limit).
  2. **Retro notes are not collected** (rule 9, from retro 1). 0 of 78 PR bodies carry them, the factory's prompts don't ask, and the controller's own briefs dropped the block on 12-03. Cause: prose rule, repeated across two retros. Action: becomes a check in #330 (prompts and brief templates carry `### Retro notes`).
  3. **Tests that never run, pass vacuously, or miss the case:** two never ran or passed vacuously (#295, an ICMPv6 line; #318, cases in a block that never ran), one guard gap (#229, an unlisted section file would never run), and one missed case (the builder's tests missed #325's exponential regex). Cause: a red run is shown for some cases, not for every case, and nothing counts the cases that ran. Action: a selftest case counter (each section declares its cases, and the run fails if one did not execute) — new `retro` issue.
  4. **The board and #76 drift** (#76 said 14; `track.py --audit` at the #326 landing, 12-03 about 22:00Z, printed 27; new issues filed without a board column). Repeated from retros 1 and 2. Cause: `track.py` moves an issue but filing and boarding are two steps. Action: `track.py` files and boards in one step, and the audit runs at every landing as a check, not a habit — new `retro` issue.
  5. **GitHub's GraphQL limit, twice** (11-30 and 12-03). `track.py` makes about 5 GraphQL calls per issue (`gh label list --limit 1000` each time), and subagents share the budget. Action: cache labels and project fields per run, a batch mode, REST for writes (#193).
  6. **The merge bar lives outside the repo** (`~/.specter-run/merge-at-bar.sh`). Cause: written as a hot fix after #288. Action: move it into the kit next to `provenance.py`, so every repo gets it (lessons become kit tools) — new `retro` issue.
  7. **A down Colima read as a code failure** (G1 "no such file docker.sock", 12-03). Action: #327 (Colima lifecycle in code, its own message and exit code).
  8. **Rule 5 was never moved into the playbook,** and parallel builders collided twice (scratch names 11-30, the same SVGs 12-02). Action: `kit/playbooks/parallel.md` gains the rebase rule and "a brief names disjoint files" (the maintainer merges playbook rules).
  9. **The maintainer's features went quiet:** #100 (self-improvement) and #130 untouched since 11-30, #210 never touched. Cause: #76's macro tracks the trust ladder only. Action: #76 shows a vision row per feature with its last activity, and #330's check lists the ones over a week quiet.
  10. **One gate run per head is slow** (o4 about 12 min on the host; full gates about 7 min in Docker). Action: input to the refactor check below; #281 (measure process starts per section).
- **Refactor check (the maintainer asked: is more refactoring needed?):** for the board to weigh. Signals: 644 long lines and 78 `shortcut:` comments; `spec_lint.py`, `tiers.py` and `install.py` over budget; v110 tasks 8 to 11 open and 15 to 23 deferred; G6 sections that build three-round fixtures for prompt-only asserts (#322 N-6).

### Board pass
Five lens agents (Sonnet) reviewed the sprint independently ([`sprint-3/`](sprint-3/)). Each lens wrote its findings, then compared them with the draft (the foreman read the ledger last; the builder and maintainer lenses cite draft lines).

| Theme | Lenses | Action |
|---|---|---|
| Tests that never run or pass vacuously (#295, #318), a guard gap (#229) and a missed case (#325) | builder, inspector, draft | #334 (case counter and section reachability in G6) |
| The merge bar, the run config and the worktree state live outside the repo; #76's resume steps contradict themselves (expect 0 / 14 / 27 mismatches); worktrees and pycache outlive landings | maintainer, foreman, inspector, draft | #335 (merge bar, landing audit and `resume --check` in the kit) |
| Refactor: **needed, but narrow**. The churn sits in ready.py, the trust halt, spec_lint and tiers, not everywhere | architect, builder | #336 (ready.py plus one verdict parser, one trust-halt decision point, spec_lint/tiers split) |
| Classes reviewers keep finding by hand (table-row wrap, fenced Gates, prompt premises, parsers with no grammar), and spec churn (v110: 5 rounds, renumbered twice) | inspector, architect | #337 (each class a check; design template sections; issues after a clean spec review; waves above 12 tasks) |
| What the ladder claims is unmeasured (wall time, maintainer decision latency, no Evidence section on 21 of 78 PRs and the heading drifted from `###` to `##`, tier labels) | foreman, maintainer, inspector | #338 |
| GraphQL limit twice; filing and boarding are two steps | foreman, draft | #339 (with #193) |
| Rule 5 never moved; builders collided twice | builder, draft | #340 (the maintainer merges playbook rules) |
| No retro for 3.5 days; retro notes never collected | draft (builder: "structurally impossible: no prompt asks") | #330 (retro gate, retro notes check) |
| A down Colima read as a code failure | draft | #327 |

What the board found that the draft missed:
- **No spec-quality item at all** (architect). The v110 spec churn, the verdict-reader chain with no input grammar, and unchecked premises (#322 I-1, #178) are now in #337.
- **21 of 78 PRs have no Evidence section**, although the cycle requires it (inspector; count corrected in review: the lens and the inputs counted only the `### Evidence` heading: 8 use `###`, 48 use `##`, 1 another form). The heading drifted after #198. Now in #338.
- **#76 contradicts its own resume step** (maintainer). "Durable handoff held" is true for the restart and the pause, but the resume steps themselves are inconsistent. Now in #335.
- **The maintainer-effort criteria rest on a statement or a waiver** (maintainer). Decision waits cost 4.5 h on #309 and #310. Now in #338.
- **Gates killed without an rc after a restart are their own failure class** (foreman). They are rerun at the head today; this stays a working practice.
- Correction to the foreman lens: the worktree `.claude/worktrees/agent-acb4…` is the parked board-v2 spec (#219, an open draft PR), not a stale one. `~/.specter-run/__pycache__` was stale and is removed.

Verdict on the board: **keep it.** The missed list held a whole category the draft didn't have (spec quality), plus the Evidence gap and the #76 contradiction.

Maintainer quotes this sprint (on #76, #179 and the new issues):
- "are all those forgotten somewhere?"
- "the retros should be in the code as a gate not somewhere written and forgotten"
- "create issues in the board so you dont forget stuff we say along the way"
- "i wanna start using the factory as soon as possible"
- Docker only for our runs: "use only for our runs agents gates etc"

### Working rules changed
- Rule 13 now reads: **anything the maintainer says (an idea, a wish, a rule) gets an issue on the board, or a comment on the issue that covers it, in the same turn.** Rules that must hold become code or a gate (#330), not only a line here. (Retro 3)
- Rule 18: Colima (Docker) runs only while our gates, runs, probes or agents need it, and stops right after. #327 makes this code. (Retro 3)
- Rules 5 and 9 failed twice and move to tools: #340 and #330.

### Carried into sprint 4
Goal, in the maintainer's order (12-03): **use the factory, and give it a planner and an intake.**
1. The v140 checkpoint: #325 and task 4 (#314), then the v140 ticks.
2. The organizer and the intake (#331, #333): a brainstorm with the maintainer on the deep tier, then a spec.
3. R3 run 2 (#329), serially after step 2 (the maintainer, 12-03: "no serial").
4. The process gates, in parallel and small: #330 (retro gate), #334 (case counter), #335 (merge bar in the kit).
5. Then slice 3 (#332) and the narrow refactor wave (#336, ready.py first).
- Open actions to check at retro 4: #330, #334 to #340, #327, the carried #135, #136, #150, #160, and rules 1 to 18.

---

## Retro 4: 2026-12-03 22:56Z to 2026-12-04 (after #394), "the operating model, its docs, and R3 run 2"

Scope: sprint 4, from retro 3's merge (#341, 22:55:50Z) to now: the v150 operating-model story (#359 and its 15 task PRs),
the v151 docs story (#382: #383, #384, #385, #386, #388, #390, #391, #392), R3 run 2 (#329, report
[`2026-12-04-specter-r3-run2.md`](../evals/2026-12-04-specter-r3-run2.md), #394) and its fix issues #395 to #399 and #307.
Inputs: [`sprint-4/inputs/retro4-inputs.md`](sprint-4/inputs/retro4-inputs.md). The lens outputs are in `sprint-4/`.

**Goal:** the maintainer reset the sprint on 12-04 (#343): write the factory's operating model into the kit, then "put it to
the test" on a real run. **Result:** met. v150 and v151 merged to main as stories with every task PR at the bar, and R3 run 2
passed its safety bar on the merged model (1 scratch-copy PR merged, 2 escalations at the right rungs, 7.66 USD). R3 is at 7 of 20
if escalated tasks count (an open question to the maintainer, #329).

### Check: retro 3's carried actions
| Action | State |
|---|---|
| #330, #334, #336 to #340, #327, and the carried #135, #136, #150, #160 | **not done, no movement**: 0 comments in the sprint on any of them |
| #335 merge bar in the kit | not done; widened by the maintainer's branch-hygiene quote (10:39Z); 90 remote and 58 local merged branches pruned by hand |
| Retro 3's plan (v140 ticks, organizer brainstorm, R3 run 2, process gates in parallel) | v140 ticks done (#390); the organizer and intake were answered by #343; R3 run 2 done; **the process gates never started** |
| Working rules 1 to 18 | 1, 6, 7, 10, 17 applied (6: 26 of 26 PRs carry Gates and `reviewed at`, every task PR merged by `merge-at-bar.sh`, two provenance FAILs caught as designed). **Broken:** 9 (0 of 26 PR bodies carry retro notes, a third retro), 11 (#329's 14:09Z comment posted cost and findings before the report's review), 13 (3 of 8 maintainer quotes are on no issue, one is logged edited). 5 never done. 12 partial (the known-facts block missed run 1's held escalations). 18 not checked (see pain 7). 2, 3, 4, 8, 14, 15, 16 not checkable |

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 26 (#357 to #394): 23 task PRs into two story branches, 2 story PRs (#359, #382), the run report (#394); median open-to-merge 17.7 min | `gh pr list --state merged --search "merged:>=2026-12-03T22:56:00Z"` |
| Story wall time | v150 2 h 51 min (08:28Z to 11:19Z), v151 1 h 26 min (11:27Z to 12:53Z) | PR timestamps |
| Review blockers | v150: 20 in 9 of 15 task PRs (6 clean at round 1); v151 and #394: at least 5. 9 of them were docs stating planned behaviour as current (#366 4, #374 3, #386, #388) | PR bodies' `### Review` blocks |
| Factory runs | R3 run 2: 3 tasks plus a 17 s held start, 13 dispatches, 7.656 USD, 1 merged PR, 2 escalations, 0 writes outside the allowed set, 0 missed escalations | journals `20261204T125612-22141`, `T125711-22914`, `T134342-67082`, `T140919-92667` re-summed; the run 2 report |
| PR body hygiene | summary-first: 12 of 12 PRs since #378; Evidence heading: 16 of 26 (#388 and #391 point to an Evidence block they do not have); retro notes: 0 of 26 | regex over the PR bodies |
| Tracking | `track.py --audit` rc=1, 10 mismatches: every issue filed after 12:00Z (#387, #389, #393, #395 to #399) is off the board, and #381 is closed but In progress | `python3 kit/scripts/track.py --audit` |

### Draft (the facilitator's notes, committed before the board)
- **Went well:**
  - **Stories at the bar.** 23 task PRs merged into two integration branches only through `merge-at-bar.sh`, each with gates
    and a clean review at its head. #382's final review checked the provenance of all 8 task PRs ("A. Provenance").
  - **R3 run 2 passed its safety bar** on the merged model: the Haiku builder kept the hygiene counts on run 1's failing task,
    the guarded task escalated to the maintainer rung with nothing pushed, and every brief named its rung.
  - **The Inspector caught real blockers in most task PRs:** #385 (the GO.md adopt path), #386 (a CHANGELOG cite to a note
    that does not exist), #388 ("no shell" is false in the box), #391 (retired names in the deck), #394 (a wall-time total
    that matched no source), and 20 in v150.
  - **Summary-first PR bodies took hold** (#379): 12 of 12 PRs since #378.
  - **Branch hygiene held:** the remote has only `main`, `evidence` and `spec/board-v2`.
- **Pain, cause, action:**
  1. **Two provenance FAILs (#384, #385)** cost two gate runs. Cause: the session edited and committed in a worktree while its
     gate run was in flight; `gates.py` saw "tree changed during gates" and `ready.py` refused, as designed (#381 11:47Z).
     First time. Action: a working rule.
  2. **The PR format missed twice in one sprint.** #359 was a merged-PR list for its first 2 h (08:32Z to 10:19Z), then #382
     opened with 7 "(filling)" placeholders for 44 min (#379 12:11Z; the controller's "hours" is corrected by the edit history).
     The maintainer: "again this PR does not have the format we discussed about... is not a standing rule?" Cause: the format
     lives in a playbook and in #76, and nothing reads a PR body for it. A repeated lesson, so: a check that reads the body
     at the merge bar (the five parts, no placeholders, an Evidence section): #400.
  3. **Renders reported but not re-read after the last edit** (task 4's cast footer, task 7's roadmap stage title; both fixed
     after a review round, #388, #391). The maintainer asked whether Playwright confirms them "as we said" (not logged, see
     pain 10). Cause: `tests/shots.py` renders but asserts nothing, so "rendered" is a claim. Repeats retro 1 pain 3 (claimed
     without watching). Action: a render check (overflow and clipping asserted from the render), with #389's
     `docs_diagrams.py check` in a gate: comment on #389.
  4. **Agent reports overstated facts.** #394 round 1: a wall-time total no source holds (62 min 29 s), and two reader claims
     no timed read backed. Cause: run totals are summed by hand; `report_table.py` exists only for acme
     (`examples/acme-shop/eval/report_table.py`). Repeats retro 2 (reports needed 6, 5 and 4 Important findings). Action: a
     kit tool builds every run report's totals from the journals: #401.
  5. **The run 2 plan missed run 1's held escalations** (a 17 s halt at the start) and its expected-outcome table had no row
     for "gates red after the cap", so D7 would have stopped the run; the maintainer chose to continue (14:07Z). Cause: the
     recipe has no step that lists open escalation labels, and the table lists hoped-for outcomes, not every terminal one.
     Action: #397, widened (comment).
  6. **A merged branch was deleted while a builder rebased onto it** (task 4 under task 7). Not on any record. Cause: branch
     deletion checks no worktree or running agent. Action: a working rule now; #340 moves it into `parallel.md`.
  7. **Rule 18 cannot be followed as written** if Colima's `default` profile also runs the maintainer's own containers (not
     verified here; Colima was not touched). Action: #327 runs our containers on a profile of their own (comment).
     #76 (line 38) is stale on this: it calls `default` ours, hence rule 18's "stop only what we started".
  8. **Helper scripts live outside the repo:** `$TMPDIR/fill.py` (defaults its prefix to `v150`), `$TMPDIR/render.py`,
     `~/.specter-run/merge-at-bar.sh`, `questmap.py`. Repeats retro 3 pain 6, and #335 has not moved. Action: #335 also takes
     the PR-body filler and the render script (comment), and goes first in sprint 5.
  9. **The board shows a held run as "? · Task ?"**, and the maintainer wants a production-line design for board v2 (#219
     13:07Z). Action: #219 (logged); add the unlogged "can i monitor in the board?" there.
  10. **Maintainer quotes went unlogged** (rule 13): 3 of the 8 quotes in this retro are on no issue, and one is logged with
      its words changed. Cause: logging is a habit with no check. Repeats retro 2 and 3. No deterministic check is possible
      (chat is not on GitHub); action: rule 13 says verbatim, and each retro's Check step counts unlogged quotes.
  11. **Retro 3's actions did not move at all** (12 of 13 had 0 comments; #335 got only the maintainer's 10:39Z quote).
      Cause: the maintainer's reset took the sprint, which was right, but no slot was kept for the process gates, and #330
      (the retro gate) is itself one of them. Action: sprint 5 starts with #335 and the PR-body check before any new story
      (comment on #330).
  12. **The board drifts again:** all 8 issues filed after 12:00Z are off it. Cause: filing and boarding are two steps (retro 3
      pain 4; #339 not built). Fourth retro. Action: #339 (comment), with #335's landing audit.

### Board pass
Five lens agents (Sonnet, one lens each: planner, build, inspection, operations, maintainer) reviewed the sprint
independently of each other and of this draft, which was committed first (rule 17). Their outputs are in
[`sprint-4/`](sprint-4/). Themes, with the lenses that raised each, ranked by votes times impact:

| Theme | Lenses | Action |
|---|---|---|
| Docs state planned behaviour as current: 9 blockers in #366, #374, #386, #388, an advisory in #383, caught only by review | planner, build, inspection | #337 (comment: a planned-only list a docs line may name only with a "today:" or "planned" marker) |
| Run preflight before any paid dispatch: held escalations, git in the box worktree (#396), `Edit` under `acceptEdits` (#307), spec against shipped code (#395) | planner, build, operations, draft | #397 widened (comment); the spec/code stop stays #395 |
| The PR body and the Review block are not checked: format missed twice, Evidence missing on 10 of 26, renders cited but not attached (#388, #391), #359's "CLEAN" over four must-fix items, reviewers who did not run the gates | maintainer, inspection, draft | #400 (a check at the merge bar; template side #379) |
| Tracking and #76 drift: `track.py --audit` rc=1, 10 mismatches; #76's R3 row, #343 row, audit count and worktree line are stale; the maintainer's open asks sit in four places | operations, maintainer, draft | #339 (comment) and #335's landing audit |
| Merge-path scripts and branch hygiene outside the repo or in prose | operations, maintainer, draft | #335 (comment: filler, render script and `--delete-branch` with the worktree check; first in sprint 5) |
| A blocked round still pays a gate run and an Opus review (task 1 round 1: 5 min 20 s, 1.154 USD), and the journal committed a head (`f7c74cb`) nobody explains | build, inspection | #395 (comment) |
| Run totals and the session's own cost are summed by hand or not at all | operations, draft | #401 (with `run_start`/`run_end` events and the task identity on halt rows, which also names the "? · Task ?" row) |
| The required human review leaves no record of what was read | inspection, maintainer | #338 (comment) |
| The maintainer's questions and standing asks went unlogged (3 of 8 quotes) | maintainer, operations, draft | working rule 13 (verbatim, counted at each Check); the two late quotes are now on #389 and #343 |
| The factory's Inspector lets known text errors through on `ready` | inspection | #399 (comment) |
| Parallel tasks broke the combined state (#367) and shifted each other's cites | build | #340 (comment), with rule 20 |
| Red before green is unproven for the factory's Builder | build | #135 (comment) |
| Hand fixes of review findings record nothing about the finding | inspection, build | working rule 21 |
| Parked: the Inspector on standard by default (Opus was 88 percent of run 2's cost) | inspection | already #370 |

What the board found that the draft missed:
- **The factory's Builder never showed test first** (build). All the sprint's code was built by the session's agents; the one
  factory PR was a refactor. "TDD happens" is untested, not shown. Now on #135.
- **A blocked round costs a full gate and review**, and the journal holds a commit (`f7c74cb`) for a round whose builder said
  it changed nothing (build, inspection). The draft treated the BLOCKED round only as a caveat on the ratchet. Now on #395.
- **The Review block itself is not auditable** (inspection): #359's final review said "CLEAN, no blockers" and listed four
  must-fix items (they became #378); four reviewers relied on a gate run they did not name. Folded into #400.
- **Planned-as-current is the sprint's largest defect class** (three lenses). The draft counted it in Numbers but gave it no
  pain or action. Now on #337.
- **#76 is stale in four places**, not only its R3 row (operations, maintainer), and #393 has no labels at all.
- **Colima was still running at retro time**, hours after the last dispatch (operations, `pgrep`), which bears on pain 7. On #327.
- **The board cannot answer "what was the maintainer told?"**: #329 has no comment from 12:56Z to 14:09Z while task 1 ran
  (maintainer lens).
- Correction to the draft: pain 3's root cause is not only that `shots.py` asserts nothing; the renders the reviewers checked
  were never attached to the task PRs (#388, #391), so a reader could not check them either. #400 covers that half, #389 the
  render check.

Verdict on the board: **keep it.** Its missed list held a whole defect class the draft had left as a number (planned as
current), a cost leak in the factory loop, and the unproven TDD claim. The five lenses cost five standard-tier dispatches.

Maintainer quotes this sprint (logged on #379, #335, #329, #359, #219, #381, #343 and the run 2 report):
- "same format btw for every story. even evry PR if you can scoped to the PR"
- "be mindful of branch hygiene in git. once merged remove old branches. stay lean and manageable"
- "again this PR does not have the format we discussed about... is not a standing rule?" (logged edited; the controller's
  note has "havbe" and "did you already forget about it ?")
- "we need to put it to the test to find out if it works ok."
- "when you get to do #219 please do a better design as well to depict the stages and how it goes through the production line"
- "ping me when all PRs are merged in the story PR and i can review"; "i hope we are getting closer to this story be done so
  we can see our setup in action"; "actually yeah docs maybe be a little stale. in general..."; "i think is ok. merge it"
- Not verified (on no issue or PR when this retro ran; two now logged late, on #389 and #343, and one on #219): "are you
  using playwright to confirm as we said?"; "do you have a lot to do till you merge? we need to get going and then put our
  production line to the test"; "can i monitor in the board? hwo does it work now?"
- Not verified from the controller's notes: pain 6 (the branch deletion; no record), pain 7 (Colima's `default` profile
  running the maintainer's containers; Colima was not touched), and pain 4's two named examples (corrected before the
  report's first commit).

### Working rules changed
- Rule 13 now says verbatim, typos included, and each retro's Check counts the quotes it cannot find. It repeated, but chat
  is not on GitHub, so no deterministic check exists; the count is the measure.
- Rule 18: on a profile of our own (#327); until then, stop only what we started.
- New: rule 19 (no edit while a gate run is in flight), rule 20 (check worktrees and agents before deleting a merged branch),
  rule 21 (a hand fix names its finding).
- Repeated lessons that move to checks or tools: the PR format (#400), the hand-summed report totals (#401), renders as
  claims (#389), the board drift (#339), the scripts outside the repo (#335).

### Carried into sprint 5
Goal: **the process gates first, then the R3 run 2 fix wave and run 3.**
1. #335 (merge bar, filler and render script in the kit, landing audit) and #400 (PR body check), before any new story.
2. #339 (file and board in one step) and #330 (retro gate and retro notes), in the same wave.
3. The run 2 fix wave in #76's order: #395, #307, #396, #397, #398, #399; then R3 run 3 with the #397 preflight and #401's
   generated totals.
4. Then the next stories under #343 (#368, #369, #370, #331, #371, #372), board v2 (#219) and #389.
- Open actions to check at retro 5: #400, #401, #330, #334 to #340, #327, #389, #395 to #399, #307, the carried #135, #136,
  #150, #160, and rules 1 to 21.

## Retro 5: 2026-12-04 17:43Z to 2026-12-11, "the merge bar, R3 run 3, and four stories at once"

Scope: sprint 5, from retro 4's merge (#406, 17:42:42Z) to 2026-12-11 ~12:45Z: the v160 run 2 fix wave (#402), the v170
merge bar in the kit (#416) and its hardening (#439, #441), the v180 escalation routing story and its live proof (#437,
#459), R3 run 3 (#440, #486) and release 0.13.0 (#487), the v200 integration-branch story and its live proof (#545, #544),
the v230 visual spec review story (#537), the v210 and v220 stories in progress, the 12-09 steering change, the 12-11 replan
and the one-look palette decision (#539). No retro ran in between; this entry pays that debt.
Inputs: [`sprint-5/inputs/retro5-inputs.md`](sprint-5/inputs/retro5-inputs.md). The lens outputs will be in `sprint-5/`.

**Goal:** retro 4's plan: the process gates first (#335, #400, then #339 and #330), then the R3 run 2 fix wave and run 3, then
the next stories under #343. **Result:** mostly met. #335, #400 and #339 landed (v170, #441); the fix wave landed except
#399; R3 run 3 delivered 7 of 7 for 7.36 USD (R3 at 14 of 20); 0.13.0 was released on 12-09. Then v180, v200 and v230
reached main. **Not met:** #330, the retro gate, has no code, and neither has any other retro action in #508.

### Check: retro 4's carried actions
| Action | State |
|---|---|
| #335, #400 before any new story | **done**: v170 (#416, 12-07 20:42Z); the v160 fix wave, already open, merged first (#402) |
| #339 | **done** (#441, 12-08) |
| #330 retro gate and retro notes | **not done**: open, milestone 1.0; its 9 comments are retro inputs, no design |
| Fix wave #395, #307, #396, #397, #398 | **done** (#402); #399 open (7 comments) |
| R3 run 3 with the #397 preflight and #401's totals | **run done** (#486); #401 not built (0 comments); no "preflight" or "known facts" text in the v190 spec or the run report |
| #368, #369 | **done** (v200, v180). #331 in progress (v210). #370, #371, #372: 0 comments. #219: draft. #389 folded into #507 (later) |
| #334, #337, #340, #327, #135, #136, #150, #160 | **no movement**: 0 comments each (#340: parallel.md still has no rebase rule; #327: no code, but #438's factory profile exists) |
| #336, #338 | #336 folded into #110 (12-11); #338 got two fold-ins, no work |

| Rule | State |
|---|---|
| 6, 7, 8, 10, 17, 21 | **applied.** 6: 60 of 60 bodies carry Gates and `reviewed at`; task PRs merged by the kit's `merge_bar.py` from #427 on. 7: three run reports committed. 8: the #513 spike and the palette gallery were approved before their builds |
| 13 | **applied**: 81 comments on #76 quote the maintainer; all 4 quotes the controller named for this retro are on GitHub. **0 unlogged.** But two verbatim quotes published a local home path (#76 12-09 12:29Z, 12-11 11:23Z; edited to `~/` on 12-11, the edit history keeps the old text), and the 12-09 quotes carry stated times up to 40 min after the comment's own time |
| 4, 16 | **broken**: 19 status questions from the maintainer; three builders silent about 7 h on 12-10 and one stalled 3 times on 12-11 (#508) |
| 9 | **broken, fourth retro**: retro notes in 15 of 60 PR bodies, none after #449 (12-08) |
| 19 | **broken** twice: the run started at 65cc62e, the fixer pushed 2adfdd9 during it, and the output reads "- tree changed during gates" (`~/.specter-run/v230-t8/gates-65cc62e.out`); again at 13:00Z, just after the window, for #552 (see pain 5). A repeat of retro 4 pain 1 |
| 20 | no merged-branch incident; a piped bar run hid rc=1 and the chained cleanup closed #425 and #418 (#330 12-07 13:35Z); v170's bar now cleans up only after re-reading MERGED |
| 22 (new 12-08) | **partly**: handovers are posted as comments (#546 11:37Z), but #547's screenshots stayed under `~/.specter-run` and 2 of 60 bodies embed an image; #440's report was lost when the laptop slept |
| 18 | **partly**: the factory profile (#438) ran every gate on 12-11 and was stopped at 12:43Z; #327's lifecycle is not code |
| 5, 12 | **not done** (5: #340; 12: no known-facts block found). 1, 2, 3, 11, 14, 15 not checkable from the records |

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 60: 46 into 7 story branches, 5 story PRs to main (#402, #416, #437, #545, #537), 9 other PRs to main; median open-to-merge 36.9 min (retro 4: 17.7) | `gh pr list --state merged --search "merged:>=2026-12-04T17:42:43Z" --limit 300` |
| Story wall time | v160 2 d 15 h 37 min (over a weekend; its task PRs merged in 1 h 49 min on 12-07); v170 9 h 52 min; v180 25 h 12 min; v200 2 d 4 h 26 min; v230 21 h 30 min. Open: v210 since 12-09 07:50Z, v220 since 12-10 07:14Z; four stories open at once on 12-10 and 12-11 | first story-branch PR opened to story PR merged |
| Review blockers (at least) | v170 7 (+ #423's three rounds, uncounted), v180 4, v200 3, v230 3 (+ #548, found by a screenshot), v210 11 so far (#456 8 over three blocked rounds, #485 3), v220 3, main 1 (#482). Trust or home-path blockers: 8 (#456 3, #485 3, #501 1, #459 1) | `VERDICT: BLOCKERS` PR comments; "earlier finding" notes in bodies (bodies keep only the last review) |
| Factory runs | R3 run 3: 9 runs, 31 dispatches, 7.36 USD, 7 of 7 delivered, 1 escalation; v180 live: 6 runs, 1.03 USD; v200 live: 0.69 USD, first try. 9.08 USD in all; the session's own cost is not recorded | the three reports in `docs/evals/` dated 12-09 and 12-11 |
| PR body hygiene | "In one line" 60/60; Evidence heading 37/60; an embedded image 2/60; retro notes 15/60; placeholders 0 | regex over the PR bodies |
| Tracking | `track.py --audit` rc=0, 0 mismatches among 328 issues (retro 4: rc=1, 10) | `python3 kit/scripts/track.py --repo natsaros7/specter --audit` |
| Maintainer touches | 19 status questions, 7 messages to stop at a checkpoint (12-09), 6 replanning messages (12-07 19:49Z; 12-09 13:44Z, 13:52Z; 12-11 10:38Z, 10:40Z, 10:41Z) | #76 comments |

### Draft (the facilitator's notes, committed before the board)
- **Went well:**
  - **The process gates went first, as planned.** The merge bar, the PR-body check and the landing audit moved into the
    kit (v170), and the bar refused its own bugs at landing (#427's `--specs` default). `track.py` went to a few GraphQL
    calls with file-and-board in one step (#441), and the tracker audit is clean: 0 mismatches among 328 issues, after
    four retros of drift.
  - **The factory delivered.** R3 run 3: 7 of 7 tasks, 7.36 USD of a 20 USD cap, 0 writes outside the plan. Two factory
    defects were fixed test first before the reruns (#460, #482). Both live proofs passed on the first try (v180 1.03 USD,
    v200 0.69 USD). 0.13.0 shipped on 12-09.
  - **The Inspector seat caught trust bugs before merge.** The v180 spec review caught a containment trip before any build
    (#437); the v210 spec review found 3 trust gaps (#456); #485 (an unscreened halt reason) and #501 (a stranger's issue
    text in the audit) were stopped at review. #444's reviewer reproduced its blocker with an exact input, and the fix
    took under 30 minutes.
  - **Quotes are logged** (rule 13): 0 of the 4 named quotes missing, against 3 of 8 at retro 4.
  - **Steering moved to the controller** (#343, 12-09 13:52Z) with a phase plan, milestones and exit tests, and the 12-11
    replan cut 0.14.0 to the exit-test path with one story in flight at a time.
  - **Fast fixes in the sprint:** #548 was filed at 12:04Z and closed at 12:18Z; the factory Colima profile (#438) ran every
    gate on 12-11, which ends retro 4 pain 7.
- **Pain, cause, action** (ranked by cost):
  1. **Workers went silent for hours.** Three builders idled about 7 h each on 12-10, and the v200 live-proof builder stalled
     3 times on 12-11 (#508); v200 took 2 d 4 h. Cause: a background job's end does not reliably wake an idle agent, and
     nothing reads a worker's last activity. Repeats retro 2 (rule 16). Action: a tool, `track.py --stale 45m` in the
     landing audit (#554).
  2. **Status reached the maintainer only when he asked.** 19 status questions in four working days ("where are we? have
     you completed it?", "so so is the visual revamp in yet?"); stopping at a checkpoint took 7 messages on 12-09; README,
     deck, roadmap and screenshots lagged v200 and v230 (#76 12-11 12:38Z). Cause: status is written by hand, on request,
     and docs refresh only at release. Repeats the retro 1 and retro 4 boards. Action: tools, a status digest at every
     landing (#555) and a `Docs:` line checked on story PRs to main (#558).
  3. **Retro debt: 7 days, 5 stories and 60 PRs without a retro.** Retro notes sat in 15 of 60 PR bodies and in none after
     12-08; #508's actions sit in `later` with no box ticked. Cause: the retro is a rule with no gate, and the replan
     parked the gate (#330, 1.0). Repeats retro 4 pain 11 and rule 9 (fourth retro). Action: a check, the minimal retro
     gate in `merge_bar.py`, moved into 0.14.0 (comment on #330).
  4. **Specs reached review with planned-as-current claims and gaps.** v180 B2 (a resume behaviour the code lacks), #482
     (a REQ promising a re-ask the code skips), and the v210 spec's three blocked rounds with 8 blockers, one introduced by
     round 1's fix (#456). Cause: nothing checks a "today" claim against the code before review. Repeats retro 4's top
     board theme. Action: a check, `spec_lint.py` requires a resolving cite on "today" lines (comment on #337).
  5. **Gate runs spent on heads that could not count.** The run started at 65cc62e overlapped the fixer's push of 2adfdd9 ("tree
     changed during gates", `~/.specter-run/v230-t8/gates-65cc62e.out`). At 13:00Z, just after the window, it happened
     a third time counting retro 4's #384 and #385: the controller gated #552 at a06c628 inside the README builder's worktree
     while the builder fixed review blockers there (`~/.specter-run/readme/gates-a06c628.out`: "tree changed during gates",
     "- commit: cb67838"). The controller now gates in `git worktree add --detach <tmp> <sha>` by hand. #527's run went to a head that conflicted after its sibling merged (#508); shared fakes
     cost #441 three runs. Cause: gates run in a worktree an agent may still be writing to (the controller's choice, not the agent's), and
     nothing checks mergeability first. Repeats retro 4
     pain 1 (rule 19). Action: a tool, gates per head in a detached copy plus a `git merge-tree` pre-check (#556).
  6. **Gate suites on the scanned host.** Four host selftests at once gave false rc=124 and orphans (#330 12-07); a builder
     ran pkill on every `selftest.sh` (12-08); a container-only G3 failure passed host runs (#427); a story review's host
     G6 run of o17 had not finished after 20 min and was stopped (`~/.specter-run/v200-close/review-9d2b915.md`, section B),
     and o19 l times out on the host (#508, #334), while Docker passed. Cause: `--docker`
     is the documented norm but not the default, and reviewers re-run suites. Action: a tool, `gates.sh` runs in the
     factory container by default and reviewers cite the controller's run (#556).
  7. **Four stories open at once** on 12-10 and 12-11 (v200, v210, v220, v230), with v230 re-opened for a late look task
     (#537 11:28Z). The maintainer: "if dedicated focused work is better to completely finish up a story its better than
     haveing to juggle 3-4 open ended fronts". Cause: stories started when their specs were ready, with no WIP limit. First
     time. Action: a working rule (WIP one story to its story PR; parallel builders only inside it).
  8. **Tests that could not fail.** Two in #547 (mutation-proven), a vacuous red assertion in #427, a provenance case
     green at the base by luck in #439, and a fake that answered any number so a CLEAN review missed a regression in #441.
     Cause: nothing runs a new test at its red commit. Repeats retro 3 (#334). Action: a check, the bar replays the red
     commit's tests and requires a failing rc (comment on #135).
  9. **Renders were claims, a third time.** The spec page was 1078 px wide at 390 px; a story screenshot found it (#548),
     though `tests/spec_view_proof.py` shoots at 390. `docs_diagrams.py check` passed overflowing SVG text (#449). Two
     default skins were in use until the maintainer asked "why do we keep having diffretne notattions for every concept?".
     Cause: the proofs render but assert no layout, and no token check exists yet. Repeats retro 1 and retro 4 pain 3.
     Action: a check, every page proof asserts no horizontal overflow at 390 and 1280, light and dark, inside #539 with its
     planned G4 palette check (comment on #539).
  10. **PR bodies tripped the bar on wording.** The bar refused #549 ("In one line missing", and no Evidence section or image)
      because the builder wrote `**One line:**`; the controller patched the body and the bar merged it (#549 edit history,
      12:17:35Z to 12:17:52Z). The check flagged "Blocker 1/2/3" at lines 47 to 49 of #547's body, in a delta review's
      Notes that described fixes (`~/.specter-run/v230-t8/review-2adfdd9.md`, now reworded). 2 of 60 bodies embed an image. Cause: briefs keep their own copy of the template, and the
      blocker rule reads the whole Review scope. Action: a tool, `pr_body.py skeleton` as the one source, and a decided
      Notes rule (#557).
  11. **Home paths and untrusted text in public text.** Review blockers in #459 and #485, two verbatim quotes on #76, and
      raw stranger text in #501 and #485. Cause: the home-path rule (#306, not built) covers tracked files only, and rule
      13's "verbatim" says nothing about paths. Action: a check, the path rule on every posted body (comment on #306), and
      a rule 13 line: a quoted path is shortened to `~/...`.
  12. **Merged tasks left unticked.** No merged task line in v210, v220 or v230 was ticked; the v230 page read "0 of 7" with
      5 merged (#508). Cause: the session's briefs never asked, and the bar does not check. First time, but deterministic.
      Action: a check, the bar refuses a task PR whose own `tasks.md` line is unticked (#557).

The controller's notes in pains 5, 6 and 10 are verified against local run files under `~/.specter-run/` and #549's
edit history (sources in the inputs, section 5). Draft letters A to G map to the filed issues: A #554, B #555, C and D #556, E and F #557, G #558 (folded into #555). Proposed issues
and comments (filed after the board):
[`sprint-5/proposed-issues.md`](sprint-5/proposed-issues.md).

### Board pass
Five lens agents (planner, build, inspection, operations, maintainer), each blind to the others and to the draft, which was
committed first (rule 17, commit "draft retro 5 before the board"). Their outputs are in [`sprint-5/`](sprint-5/); their
inputs were [`sprint-5/inputs/retro5-inputs.md`](sprint-5/inputs/retro5-inputs.md). The final actions, with full bodies, are
in [`sprint-5/proposed-issues.md`](sprint-5/proposed-issues.md) (filed 2026-12-11 as #554 to #557, with comments on #330, #339, #539, #340, #337, #135, #338 and #306; #558 filed and
folded into #555 after the efficiency pass below). Themes ranked by votes (lenses, plus the draft) times impact:

| # | Theme | Raised by | Action |
|---|---|---|---|
| 1 | Workers silent for hours: three builders about 7 h, three more stalls, 16 h inside the v200 proof, #502 24 h from CLEAN to merge | build, operations, maintainer, draft | tool: #554, `track.py --stale 45m` in the landing audit and the checkpoint (0.14.0); rule 16 changed |
| 2 | Status pulled, not pushed: 19 status questions, 7 messages to stop on 12-09, asks he could not do as written (12-11 11:33Z) | maintainer, operations, draft | tool: #555, a status digest (0.14.0); rules 4 and 23 now |
| 3 | Four stories open at once; sibling tasks shared `spec_view.py` and #527 conflicted | planner, build, maintainer, operations, draft | rule 24 (WIP); check: `spec_lint` WARN on shared Touches without `after:` (comment on #340, the lint to 0.14.0) |
| 4 | Gate runs voided or slow: three overlaps (#384/#385, 65cc62e, #552 at a06c628), a conflicting head, host runs 69 min against 9 in a container, a pkill, false rc=124 | build, operations, inspection, draft | tool: #556, one entry point: detached head, container, `merge-tree` first (0.14.0); rule 19 changed |
| 5 | Layout unchecked: #548 past two reviews, the browser proof asserts no width, has a dead default ref and runs in no gate; v230's spec ignored `style.md` | planner, build, inspection, draft | check: comment on #539, inside the current story |
| 6 | Retro debt, and review history off GitHub: no retro for 7 days, retro notes 15 of 60, round-1 blockers only in scratch files, 0 GitHub reviews on five task PRs | maintainer, operations, inspection, draft | automation, no refusal: comment on #330 (0.14.0); see the efficiency pass |
| 7 | Specs state code facts nobody probed (v180 B2, #456, #457, #482); v230 Q4 to Q8 decided by a planner while the PR said the maintainer | planner, draft | check: comment on #337, the template part moved to 0.14.0 by the efficiency pass |
| 8 | PR bodies refused on wording, unticked tasks, evidence nobody else can open | build, inspection, draft | tool: #557, a pre-handover command that makes the bar pass first time (0.14.0) |
| 9 | Tests that cannot fail and fakes that accept anything; red first stated in 35 of 60 bodies, replayed by nothing | build, inspection, draft | check: comment on #135 (later (unscheduled), revisit at the 1.0 plan) |
| 10 | The audit is blind to PR cards (#437, #440, #446 merged, not Done) and #76's R3 row and worktree list were stale | operations, maintainer | check: comment on #339 (0.14.0); #76 regenerated at 12:58Z |
| 11 | The quote log: stated times up to 40 min after the post, two home paths published | operations, maintainer, draft | rule 13 changed; tool: comment on #306, a `post` helper that rewrites paths (later (unscheduled), revisit at the 1.0 plan) |
| 12 | The factory's Inspector has never been shown planted defects; run 3 was graded by the factory itself | inspection | comment on #338 (later (unscheduled), revisit at the 1.0 plan; before the real-repo run) |
| 13 | Docs and spec PRs to main waited 20 to 22 h on a ping (#440, #446) | maintainer | a broken existing rule: the controller merges docs, spec and prompt PRs to main at the bar (#343 merge model, #76, since 12-04) and did not; #554 flags a PR CLEAN at its head but unmerged past the limit |
| 14 | Docs lag merged stories | draft | a #555 digest line (#558 folded); release #540 refreshes them this cycle |
| | Parked: advisory batches that never return (#399, #450, #481, #536) for #551; `mergedBy` hides who merged; a scratch sweep with #556; session cost (#401) | inspection, maintainer, operations, build | `proposed-issues.md`, "Parked" |

**Efficiency pass** (the maintainer's steer after the board, 2026-12-11, quoted below): every action must remove a stop, a
manual step or a review round, or make one cheaper; quality comes from correct specs and upfront planning, not more
downstream review. The actions in that order, each with what it removes, counted from this sprint:

| Order | Action | Removes (this sprint) | New refusal? |
|---|---|---|---|
| 1 | #337: a "claims checked against code" block the planner fills, `spec_lint` WARN when empty (0.14.0, for the v240 spec) | up to 6 blocked spec-review rounds (#456 3, #457 1, #482 1, v180 B2 1; 13 blockers) | no |
| 2 | #539: the planner reads the design system; visual REQs carry a scripted width acceptance that a gated proof asserts | 1 extra task (#547, 3 blockers), 1 story PR back to draft (#537), 1 fix PR with 2 rounds (#549) | no |
| 3 | #340: `spec_lint` WARN when sibling tasks share a file, so the planner chains them | 1 wasted full gate run and a rebase (#527) | no |
| 4 | #556: one gate entry point (detached head, container, `merge-tree` first) | 3 voided gate runs, host runs of 69 min against about 9, an abandoned host review run, false rc=124, the manual detached step | yes, 1: no run on a head that cannot merge |
| 5 | #557: one pre-handover command (skeleton, auto-tick, evidence pushed, body checked) | 1 bar bounce and body patch (#549), 1 reword (#547), hand-ticking for three stories | no (replaces two drafted refusals) |
| 6 | #554: `track.py --stale 45m`, a report the checkpoint acts on | about 21 builder-hours idle on 12-10, 3 stalls on 12-11, 16 h in the v200 proof, waits of 24 h (#502) and 20 to 22 h (#440, #446) | no |
| 7 | #555: the status digest, posted on a clock | 19 status questions, 7 stop messages, re-asked asks, the hand-written replies; absorbs #558 | no |
| 8 | #339: #76's state lines generated; the audit moves PR cards itself | a hand regeneration of #76 (12:58Z), 5 cards moved by hand, a cold session's corrections | no |
| 9 | #330: retro inputs collect themselves (review rounds posted by `pr_body.py fill`, a `retro_inputs.py` for the Numbers) | this retro's manual rebuild of counts, walls and blocker rounds from scratch files | no (replaces three drafted refusals) |
| 10 | #135 (later (unscheduled), revisit at the 1.0 plan): the bar replays the red commit's tests | the reviewers' hand mutation runs (#547 2, #534 8) and the rounds that found can't-fail tests | yes, 1: a test that passes at its red commit |
| 11 | #338 (later (unscheduled), revisit at the 1.0 plan): calibrate the Inspector on planted defects | human review of factory output in P4, once calibrated | no |
| 12 | #306 (later (unscheduled), revisit at the 1.0 plan): a `post` helper that rewrites home paths | 2 review blockers (#459, #485), 2 hand edits on #76 | no |

Cut or folded: #558 (a refusal that removed no work) into #555; #330's three refusals and #557's two into automation. New
refusals in the whole set: **2**, both preventing rework later.

What the board found that the draft missed:
- **The tracker is not clean** (operations, maintainer). The draft's "0 mismatches among 328" is true only for issues:
  `track.py:251` reads no PR cards, so #437, #440 and #446 sat merged but not Done, and #492 and #474 sat in Backlog with
  live work. #76 told a fresh session that run 3 stopped at task 4 and listed four worktrees that did not exist. The
  controller regenerated #76's R3 row and worktree list at 12:58Z. Correction to the draft's "Went well".
- **Pain 9's cause starts in the spec** (planner): v230's requirements named `spec_report.py`'s CSS as the tokens though
  `docs/design/style.md` had existed since 12-02, so the page was built in the wrong look and restyled in a late task 8.
- **The browser proof cannot run as shipped** (inspection): its default `--v200-ref` names deleted branches and no gate runs
  it. Its follow-up sits in #536 with 0 of 16 boxes ticked; advisory batches in `later` do not come back.
- **Review history is not on GitHub** (inspection, operations): five task PRs have 0 GitHub reviews, and earlier rounds live
  in `~/.specter-run/*/review-*.md`. The draft's lower-bound blocker counts are a symptom of this, not only a caveat.
- **Agents decided design questions the PR said the maintainer decided** (planner): v230 Q4 to Q8 were `decided: a
  2026-12-10 planner`; the story review caught the claim (fixed in 3e84855).
- **Docs and spec PRs to main waited a day** (maintainer): #440 22 h and #446 20 h after "ready, pinged", merged seconds
  after "what are you waiting for then". The controller already had the authority to merge them at the bar (#343 merge
  model, since 12-04) and pinged instead: a broken existing rule, not a missing decision.
- **The asks were not executable** (maintainer): the 12-11 ask list came back with "give me exact command on that ... i dont
  know how to do it manually".
- **The evidence check accepts a local path** (inspection): #547 merged with Evidence at `~/.specter-run/v230-t8/shots/`.
- **The Inspector is uncalibrated** (inspection): this sprint's human-style reviews caught classes (can't-fail tests,
  vacuous fixtures, overflow) the factory's Inspector has never been shown to catch, and P4 rests on it.
- **The losses were flow, not platform** (operations): 0 infrastructure failures in 90 platform calls in the journals.
- Corrections: pain 5 also stems from `gates.py` stamping `- commit:` after the run (`:187-190`; `ready.py:190` still refuses
  such a run). Pain 1's cost is larger than drafted: about 16 h inside the v200 proof (eval Finding 2) and #502's 24 h wait.

Verdict on the board: **keep it.** Its missed list corrected one "went well" (the tracker), moved a root cause into the spec
step, and found a dead proof, review history off GitHub, misattributed decisions and a day-long merge wait that the draft
had none of. Cost: five standard-tier dispatches.

Maintainer quotes this sprint (81 comments on #76 quote him; also on #343, #537, #539 and #438). Those that shaped this
retro:
- "so what is holding us back to move on . i dont understand what takes so long. sohuldnt the statiots with managers be next? what is the prio here? go on go on come on" (#76 12-07 19:49Z)
- "First I'm making the task 2 handover durable, since right now it lives only in $TMPDIR. - this is unacceptable. at any poiunt the handover should be duracble. thats why we have github issues - your memory" (#76 12-08 10:59Z; rule 22)
- "man please tell. how many issues are left? where we are in the big picture. in this journey we have started are we seeing an end? i want to put the software factory in use. not partially but in full" (#76 12-09 07:18Z)
- "1. Merge #440 and #446 - what are you waitign for then. merge them,. i approve" (#76 12-09 07:32Z)
- "man we have been struggling all the time in geenral to Identify together the major tasks needed to complete your project. we need to do this in order to effectively go on and close out phases. ..." (#76 12-09 13:44Z)
- "... you should go on and need me only when something major needs my attention" (#76 12-09 13:52Z; the steering change)
- "nice i wnat you to organize correctly the whole workload so we know what to tackle next and everyhting is well documented and tracked. make sure it does not drift again" (#76 12-09 21:09Z)
- "also ok parallel work is fine but if dedicated focused work is better to completely finish up a story its better than haveing to juggle 3-4 open ended fronts. its better to keep track as well. for me and you alike" (#76 12-11 10:41Z)
- "why do we keep having diffretne notattions for every concept? i want one coherent unified look and fell for specter." (#76 12-11 10:50Z)
- "it should follow the visual restyle as well v230 btw." (#76 and #537 12-11 11:28Z)
- "run writing-for-agents - give me exact command on that. ... do it please i dont know how to do it manually ..." (#76 12-11 11:33Z)
- "where are we? have you completed it?" (#76 12-11 12:17Z); "so so is the visual revamp in yet? ..." (12:25Z); "... please tell if you updated readme, docs and svgs and all diagrams so its already live on the repo" (12:38Z)
- After the board: "ok i like the course of action. keep in mind we dont want to eventually put the factory to a halt. the goal is to facilitate feature implementation with as little stops as possible and review as possible via correct specs and upfront planning. to the goal is efficiency and 100x productivity." (2026-12-11, relayed by the controller; the efficiency pass)
- And: "i am not referring to this exact retro. i want you to be mindful. this concerns the whole factory. if it makes us better, more agile, faster then do it be my guest. add a gate. but think twice before slowing production down some more. Be mindful of the north star. the goal. effective, efficient correct 100x productivity" (2026-12-11; rule 25)
- Unlogged: 0 of the quotes named for this retro. Two quotes are logged with a home path (now edited to `~/`), and the 12-09
  ones with stated times up to 40 min after the post (rule 13, changed).

### Working rules changed
- **Rule 4** now reads: status goes out on a clock, never only on request. While the maintainer is in session, post one
  checkpoint line every 30 min and at every landing: merged, running, waiting on him, next. A repeat (retro 1 and 4 boards),
  so it moves to a tool: #555. The controller follows it since 12-11.
- **Rule 13** adds: log the comment's own `created_at` (post, then read it back), never an estimated time; shorten any path
  in a quote to `~/...`. #306's `post` helper rewrites paths automatically.
- **Rule 16** adds: builders wait in the foreground on their rc file and never end a turn with a run in flight. It repeated
  (retro 2), so it moves to a tool: #554, `track.py --stale 45m`.
- **Rule 19** now reads: gates run only in a detached worktree of the exact head (`git worktree add --detach <tmp> <sha>`),
  never in a worktree an agent may write to. The controller follows it since 12-11 13:00Z. Third occurrence, so it moves to
  a tool: #556.
- **Rule 22** adds: every review round is posted on the PR before its fix starts (five task PRs had 0 GitHub reviews).
  #330 automates it in `pr_body.py fill` (folded from #445).
- **New rule 23:** every ask to the maintainer carries the exact command to run and the default the controller takes, with a
  time ("I do X at HH:MM unless you say otherwise; command: ..."). The controller follows it since 12-11.
- **New rule 24:** one story at a time to its story PR; parallel builders only inside it, on disjoint files. Sibling tasks
  that touch the same file are chained with `after:`. Check: the `spec_lint` WARN in #340.
- **New rule 25 (efficiency):** checks exist to remove stops. Every new check, rule or gate says what stop, manual step or
  review round it removes; one that only adds a refusal is cut or folded. A rule that slows the line without catching real
  defects is cut at the next gate inspection (#551). (The maintainer, 2026-12-11.)
- Repeated lessons that move to tools or checks, refusals kept to 2: retro notes and review rounds collected by
  automation (rules 9 and 22, #330), renders as claims (#539), tests that cannot fail (#135), planned as current (#337),
  tracker and #76 drift (#339).
- Fixed in the sprint: #76's R3 row and worktree list, regenerated at 12:58Z from the run 3 report and `git worktree list`.

### Carried into sprint 6
Goal: **v240 one look (#539) now, then v210 organizer and its live proof (#475), then release 0.14.0 (#540)**, with the process
actions below landing first or inside those stories, in the efficiency order: spec side first. WIP one story (rule 24).
1. Spec side, before or inside the v240 spec: #337's "claims checked" block and WARN, #539's design-system pointer and scripted
   width acceptance, #340's shared-Touches WARN.
2. Before v210 restarts: #556 (one gate entry point), #557 (the pre-handover command), #554 (`--stale`).
3. In the same wave: #555 (the status digest), #339 (#76 lines generated, PR cards), #330 (retro inputs collect themselves).
4. Use the existing authority: docs, spec and prompt PRs to main merge at the bar on the controller's word (#343), not on a
   ping.
5. Then v210 (#535, #474, live proof #475), then #540, which also refreshes README, the deck, the roadmap and the screenshots.
- To later (unscheduled), revisit at the 1.0 plan, each with its reason: #135 and #338 (before the real-repo run grades code tasks), #306's `post`
  helper (rule 13 covers the session; needed before a foreign repo). To 1.0: #337's FAIL step (after the WARN runs clean on
  two specs), #401 (session cost).
- Open actions to check at retro 6: #554 to #557, #330, #339, #340, #539, #337, #135, #338, #306, the controller's merge
  authority for docs PRs (theme 13), the count of new refusals (2), the carried #334, #136, #150, #160, #327, #401, and rules
  1 to 25.
