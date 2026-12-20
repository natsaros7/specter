# Maintainer lens
Evidence: `docs/retro/sprint-3/inputs/retro3-inputs.md` (cited as inputs §n), #76 body read via `gh api repos/natsaros7/specter/issues/76` on 12-04, #259 comments, `git log`.

## Went well
- The maintainer's steering was acted on within minutes. His "tidy first, no new features" (#259, 12-02 07:40Z) was followed by #257/#258 merged and the orchestrator freeze at 07:51Z, and the station split done by 09:37Z (#262, #263).
- Escalations said what happened and the maintainer could decide. R2: 0 missed escalations in 3 runs (inputs §4). R3 run 1: v110 8 paused under D7 and "maintainer chose to continue" (inputs §4). #161 proved an escalation brief on a planted defect (inputs §1).
- A pause and a host restart cost the maintainer no explaining. 12-03 ~17:30 pause, then #319, #323, #324 merged 21:04 to 21:25Z from #76 plus PR checkpoint comments (inputs §5). #76 has a numbered "Resume in 6 steps", a "Local state" block and "Waiting on the maintainer" line.
- Approval boundaries held. The controller's self-merge of its own sandbox repair (#37) was blocked and the maintainer merged it (#240, 20:38Z). Merge authority is written in #76 "Merging".
- Rule 6 recovery: after #288 merged on a provenance FAIL, `merge-at-bar.sh` made the bar a command (#259 comment 12-02 21:15Z; #76 step 5).

## Went wrong
- #76 contradicts itself, so a fresh session cannot trust step 2. Step 2 says `track.py --audit` should show "0 mismatches"; the same body says "shows 14 mismatches (housekeeping)", and the ledger draft says 27 on 12-03 (ledger "pain 4"). Cause: the body is hand-rewritten prose with no check against reality.
- #76's Micro list lags the repo. At the 21:40Z checkpoint it lists #313 (task 3) as "builder, then the controller runs the probe". #326 merged 12-03 23:57 local (`git log` cf8ad8e) and the "Merged 2026-12-03" list ends at #324. Lag was about 17 min when read, so the cause is a manual rewrite step, not neglect; it still means every landing needs a human-remembered edit.
- Resuming needs state outside git. #76 "Local state" lists `~/.specter-run/config.r3.json`, `merge-at-bar.sh` ("the only way to merge"), journals, a Keychain token, an untracked `.claude/settings.json`. A session on another machine, or after a wiped home, cannot merge anything. Cause: hot-fix scripts were never promoted into the kit.
- The maintainer's time was never measured but is an exit criterion. R2 passed on "review minutes per PR at most 10 (the maintainer's statement)" (#76 R2 row; inputs §4 "not measured"); R3 review minutes "none recorded", scratch-copy review waived (inputs §4). Cause: no timer or log of when a decision was requested versus answered.
- The maintainer drove corrections the controller should have caught. Prioritisation ("tidy first", #259 07:40Z), the late retro ("are all those forgotten somewhere?", ledger Retro 3 intro), the 12-03 pause (inputs §5). Cause: the sprint-boundary check lives in prose, not a tool. #179 notes show the controller recorded context overload on 11-30 14:42Z as well.
- Approval waits cost wall time. #309 and #310 (ports of scratch-copy PRs) open 4.5 h each "waited on the maintainer's waiver" (inputs §3); bot PRs stay BLOCKED by the unattributed-commit ruleset until #283 (inputs §4). Cause: approvals needed were discovered mid-run, not listed in the run brief.
- Escalation text is still generic where it matters. v140 task 4 (#314) fixes "generic escalation text for a guarded task" (inputs §4 finding 5); the ratchet verdict was missing until #324. Cause: escalation issues are written from the failure type, not from "what should the maintainer do next".

## Improve
- Generate the #76 Micro and "Merged" lists from `track.py`/`gh` at each landing (`track.py --audit` as a hard gate in `merge-at-bar.sh`), so the body cannot disagree with the board. Evidence: the 0 versus 14 versus 27 mismatch above.
- Put `merge-at-bar.sh` and a `resume --check` (verifies config files, Keychain item, worktrees listed in #76 exist) into `kit/`. Evidence: #76 "Local state".
- Log "decision requested" and "decision answered" timestamps in the journal or an issue comment convention, so maintainer minutes per PR are measured for the R3 bar of "maintainer review every 20 tasks". Evidence: inputs §4, review minutes none recorded.
- Escalation issues end with a fixed line: `Maintainer: choose A (...) or B (...); default if silent: ...`. Evidence: #314, #324.
- Run briefs list the approvals a run will need (waivers, ruleset, merges of trust PRs) before the run starts. Evidence: #309/#310 4.5 h, #37.

## Proposed actions
1. Make #76 resumable by check, not prose: `kit` script that fails when #76's step-2 expectation (audit count), merged list or live worktree list disagrees with GitHub/git, run by `merge-at-bar.sh` | 0 vs 14 vs 27 mismatches and the lagging Micro list (#76 body, ledger draft pain 4) | the audit shows 0 at three consecutive landings and a cold session picks the right next item without questions | M
2. Promote `merge-at-bar.sh` plus the resume local-state check into the kit | the only merge path and its config live in `~/.specter-run/` (#76 "Local state") | a fresh clone merges a test PR through the kit script and `resume --check` exits 0 | S
3. Record maintainer decision latency and require an explicit `Maintainer: choose ...; default ...` line in every escalation issue | R2 "10 minutes" is a statement, not a measure (inputs §4); #309/#310 waited 4.5 h; #314 generic text | next run report prints median minutes per decision from the journal and every escalation has the line | M

## Missed by the draft
- #76's own contradiction (step 2 "expect 0 mismatches" against the body's 14 and the ledger's 27); the draft credits "durable handoff held" (Went well) without noting that the resume steps themselves are inconsistent.
- The R2 and R3 maintainer-effort criteria rest on a statement or a waiver, with no measurement (inputs §4); the draft has no maintainer-time item.
- Approval waits (#309/#310 4.5 h, the ruleset block until #283, #37 self-merge refusal) as a cost the run brief should have listed up front.
- Resume depends on unversioned local state; the draft's pain 6 covers `merge-at-bar.sh` but not config, Keychain and worktree state.
