# Maintainer's seat lens

Read from Nikos's side: how often he stepped in, whether status told him what to do, whether the visuals served him, whether
#76 alone resumes a session. Times from `gh` are UTC; `git log` times are local (UTC+2), so only the overnight item uses local time. Evidence was gathered before reading `docs/retro/ledger.md`.

## Went well
- **Overnight autonomy with no interruptions.** 24 commits landed 2026-11-29 00:10 to 03:30 local time (slice 1 tasks, fix rounds, first shadow run)
  with no maintainer quote in that window. Evidence: `git log --since=2026-11-28 --format='%h %ad %s' --date=format:'%m-%d %H:%M'`; #96 comment 06:44 summarises it.
- **A standing instruction removed an approval.** On #123 Nikos said "once you create the PR with the evidence and you review it then merge it";
  the PR was opened and merged in 14 s (06:31:18 to 06:31:32) with no further round trip. Evidence: #103 comment 2026-11-30T06:32; `gh pr view 123`.
- **Visual requests were met fast once the direction was clear.** Board v3 went from his "too much data?" (19:33) to built (19:46) to "that looks a lot cooler"
  and merged (19:47); the queue pane (#121) merged 19:46 to 20:23 on request. Evidence: #115 comments 19:33, 19:46, 19:47.
- **Escalation to him was correct in kind.** The two R1 escalations were infra faults the Foreman could not fix, and he was told within the run's report, not by a silent hang. Evidence: `docs/evals/2026-11-29-acme-orchestrator.md`, `...-run2.md`; #108 body.
- **Rewrites of #76 give the goal and the rules in the first screen.** The body states the goal, the rolling-state rule, the corporate-OK limit (local Colima only) and the merge boundary. Evidence: `gh issue view 76 --json body`.

## Went wrong
- **Nikos was the QA for the orchestrator's own UI and tracking, 6 times.** Corrections he had to type: "this board is too simplistic" (#115 body),
  "too much data? i was expecting something more professional" (#115, 19:33), "all issues i see are on backlog. i dont see changes in the statuses" (#127 body),
  "i need to refresh now manually" (#124 body), "task.py for example is huge. same for selftest.sh" (#110, 19:10), and "are there already suggestions and course of action once that happens?" (#125 body).
  Root cause: nothing was verified from the user's seat before "done" (board built and merged as v1 #114 at 19:09, found simplistic by 19:15; v2 built at 19:30, rejected at 19:33).
  The ledger lists 5 of these and not the "too simplistic" or #125 questions; each is a rework cycle on code that had already been reviewed and merged.
- **Merge approvals were typed one by one, about 8 times in 90 minutes.** "Merged ... on the maintainer's instruction" on #111, #114, #116, #119, #121 (19:09 to 20:23), plus #96 (waited 06:44 to 17:53, 11 h, though much of that is sleep), #102 and #123.
  Several were small, stacked or already Opus-cleared (#111 "re-review clean, gates rc 0", #116 two review rounds, #121). Root cause: the merge rule is by path class (orchestrator = maintainer),
  not by evidence, so a clean reviewed PR still waits for a chat message. Evidence: #105, #107, #108, #115, #120 final comments; `gh pr list --state merged --search "merged:>=2026-11-28"` (all merged by `natsaros7`, so the audit trail does not show which merge was a delegated one).
- **The first green real run is recorded nowhere durable.** Journal `20261130T063739-90697` (3 dispatches, 3m23s) lives in `~/.specter-run/` outside the repo. #103 has no result comment after 06:32 ("Next: the first real-agent trial"),
  `docs/evals/` has only the three 2026-11-29 reports, and no `docs/container-trial` branch exists (`git ls-remote --heads origin | grep trial` is empty).
  Yet #76 (rewritten 07:06) still says the trial is "running now" and gives `docs/evals/2026-11-30-acme-container-trial.md`, while the #103 comment names `2026-11-29-acme-container-trial.md`. Neither file exists. Root cause: the trial brief asked for a report, but no step checks that the report landed before the next task starts.
- **#76 and the other resume pointer disagree, and AGENTS.md sends a fresh session to both.** `.specs/features/v090-orchestrator/tasks.md:6-11` ("Resume here (2026-11-29)") says "Fix the pass list and generator prompts ... then R1 run 2". That is two days stale; run 2 and the container trial happened. Root cause: two resume locations, one rewritten, one not.
- **"Waiting on Nikos" is incomplete in #76.** PR #126 (open since 06:58, board code, needs his merge) is absent from #76's "Waiting on the maintainer" and "In flight". The project board does show #124 in "Waiting on Nikos", so the information exists in one place and not the other. Also missing from "In flight": #122, #125, #127, #128, #130, all in progress, and four live worktrees (`git worktree list`: board, esc, evidence, explainer) holding unmerged work. #125 has 0 comments although `../specter-wt-esc` has uncommitted `escalation.py`.
- **The explainer asked for twice.** v1 shipped as PR #101 (20:07 to 20:21), 9 sections; the next day he asked "i want visual explanation for all stages of the factory and how exactly it works" (#128). `docs/overview/factory.html` on main is still the v1 (last modified Nov 29 20:21); v2 sits unmerged on `docs/explainer-v2` with a dirty tree. Root cause: v1's brief (`explainer-brief.md`) covered the cast and flow, not the stage-by-stage mechanics, real times and where things run, which is what a visual person wants first.

## Improve
- **Merge policy by evidence, not path.** For orchestrator and board PRs, a standing "merge when gates rc 0, a fresh deep review says no critical or important, and the Evidence block is present". Keep the maintainer for releases, rule changes, settings, kit trust scripts. Nikos already gave exactly this for #123. Evidence: #103 comment 06:32; #76 "How to work" Merges bullet.
- **One resume pointer.** Delete the "Resume here" block in tasks.md in favour of a two-line pointer to #76, or generate it. Evidence: tasks.md:6-11 vs #76 body.
- **A "Waiting on Nikos" section generated from data**, not typed: open PRs not authored for self-merge plus issues with `status: waiting on maintainer`, each with the one action ("merge #126: gates rc 0, evidence linked"). The board already has a queue pane (#120/#121). Evidence: #125's proposal applies the same idea to escalations.
- **Preview before build for anything he will look at.** A static mock or screenshot goes to him (or a grilled default) before 700 lines of view code. Evidence: board v2 was `board_model.py` 318 + `board_view.py` 366 lines (#115 19:30), thrown away three minutes after he saw it.
- **A done-checklist for visual and tracking features**: opened from the user's seat, ran for a real stretch, status label and board column updated (#127). Evidence: #124 frozen page, #127 stale backlog.
- **Close the run loop in the tracker the same minute**: each factory run ends with a comment on its issue (run id, rounds, cost, verdict) and a committed eval report. Evidence: the trial has neither.

## Proposed actions
1. **Replace per-PR merge asks with an evidence-based standing merge rule for orchestrator and board PRs** | about 8 merge instructions in one evening (#111, #114, #116, #119, #121, #123, #96, #102) for PRs that already had a clean Opus re-review, green gates and evidence; #123 shows it works | Retro 2 counts "merge" messages from Nikos: at most 1 per sprint, all for releases or rule changes, and `gh pr list` shows no PR waiting more than 1 h on a clean review | S (one line in #76, one line in AGENTS.md via `/writing-for-agents`, which he runs himself)
2. **Make #76 the single, accurate resume point: a "Waiting on Nikos" list with the one action each, the in-flight table matching `gh issue list --label "status: in progress"` and `git worktree list`, and the tasks.md Resume block removed** | #76 says the trial is running when it finished at 06:41 and its report file does not exist; PR #126 is waiting and not listed; tasks.md:6-11 contradicts it | Cold-start test at retro 2: a fresh session reads only #76, names the next action and the waiting items, and matches the controller's own list with 0 differences | S
3. **Add a "definition of done" gate for what Nikos sees: a run or feature ends with a committed eval report plus a comment on its issue, and any UI or tracking change shows a preview before the build and two timed captures after** | 6 maintainer corrections (board x3, statuses, refresh, escalation question), the trial result missing from the tracker, the explainer asked for twice | Retro 2 quotes of the "looks wrong or stale" type drop from 6 to at most 1; every journal run id in `~/.specter-run/journal` has a matching `docs/evals/` entry | M

## Missed by the solo retro
- The trial result is not in any durable place and #76 still says "running now"; the ledger cites only the local journal and lists "#76 went stale" as Done while #76 is stale again (pain 5).
- The second resume pointer, `tasks.md:6-11`, is stale and contradicts #76. Not mentioned.
- Merge approval load (about 8 instructions in 90 minutes) and which were avoidable. The ledger has no approval analysis at all, and its Working rules have nothing on merges.
- Two of Nikos's corrections are absent from its list: "this board is too simplistic" (v1 rework) and the escalation question (#125 is an action but is not counted as a maintainer correction). It also counts "asking with previews" as a win, but the preview came after v2 was built and rejected.
- PR #126 waiting on him and #122, #125, #127, #128, #130 missing from #76's in-flight table; four worktrees with unmerged work and no tracker comment.
- The explainer v1 then v2 rework, and the fact that main still carries v1.
