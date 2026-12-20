# Retro 3 inputs (facts only), window 2026-11-30 12:00Z to 2026-12-03 ~21:45Z

Collected read-only on 2026-12-03. Repos: natsaros7/specter (default), natsaros7/specter-factory-sandbox, a scratch copy of specter.
"UNVERIFIED" marks anything not checked against a source. Round and blocker counts in section 3 come from a regex over each PR body's `### Review` block, so they are approximate (the block's wording varies).

## 1. Retro 2 carried actions and working rules 1-17

Carried list (ledger.md "Carried into sprint 3"), state by `gh issue view`:

| Item | State | Evidence |
|---|---|---|
| #154 scan_text mask, don't withhold | done | closed 11-30 13:19Z, PR #166 |
| #157 foreman refuses task n when a ticked prereq is unmerged | done | closed 12-01 13:12Z |
| #161 prove an escalation brief on a real run | done | closed 11-30 12:28Z; PASS comment: planted E4 spec defect escalated as "gates red after the cap", 4 dispatches, $1.10, journal `20261130T121717-73977` |
| #135 prompt part (Foreman runs the new test on base) | NOT done | #135 open ("record run setup, tool use, red-then-green as executed facts") |
| #150 acme OrderControllerIT flaky | NOT done | open |
| #127 one `track` command | done | closed 11-30 13:54Z, PR #168 |
| #137 provenance (reviewed SHA in PR body, checked before merge) | done, but see rule 6 | closed 11-30 13:54Z, PR #168; 75 of 78 PRs since carry `reviewed at` |
| #158 report_table.py | done | closed 11-30 13:00Z, PR #165 |
| #110 quality pass | PARTIAL, open | v110 tasks.md: tasks 1-7, 12-14 ticked (10 of 23); 8-11 and 15-23 open (15-23 "deferred, D3"); #188 (task 23, fresh re-audit) open |
| #159 cite by symbol or sha | open | task 1 of v110 merged (#194); issue #159 still open |
| #136 Foreman threat model | NOT done | open |
| #160 journal operator steps | NOT done | open |
| "then slice 2" | done | v090 slice 2 tasks merged 12-01 (#241-#255), R2 passed 12-02 (decision 23, #285) |

Working rules 1-17 (evidence is an issue, PR, file, or later incident):

| # | Rule (short) | Status | Evidence |
|---|---|---|---|
| 1 | Fake smoke test before real-token runs | applied | `tests/live` and fake runners; R3 run 1 preceded by P0-P4 checks on #299. No run was lost to an input defect except R2 run 1 E1 (ruleset glob, found only on a real push) |
| 2 | UI evidence: two captures apart | UNVERIFIED | not checked |
| 3 | Trust-layer fixes on deep tier from round 1 | applied | trust PRs (#287, #292, #293, #324) reviewed by claude-opus-5-5 deep/adversarial; builders were Sonnet generators (#324 body) |
| 4 | Start next item while waiting | UNVERIFIED | #318 and #319 built in parallel 12-03 (#76 Micro) |
| 5 | Rebase stacked PR; moves into `kit/playbooks/parallel.md` | NOT done | `grep -c -i 'rebase\|delete-branch' kit/playbooks/parallel.md` = 0. A related lesson sits on #179 (20:34Z) and #259 as candidates only |
| 6 | Gates block + `reviewed at` + provenance PASS, `--match-head-commit` | mostly applied, 1 broken | 78 of 78 PRs have `### Gates` and `### Review`; 75 have `reviewed at` (the 3 without: #162, #165, #166, all 11-30 before #168). BROKEN once: #288 merged on a provenance FAIL (see #259 comment 12-02 21:15Z: controller piped provenance through `tail` and chained the merge with `;`). Repaired by `~/.specter-run/merge-at-bar.sh` (#76 step 5) |
| 7 | Real run ends with eval report + issue comment | applied | `docs/evals/` has r2-run1/2/3 (#276, #284), box-egress, r3-run1 (#308); each with a #240 / #299 comment |
| 8 | Preview before building UI/tracking change | UNVERIFIED | #267 (one specter look) reviewed; no direct evidence of the preview step |
| 9 | Dispatch briefs ask for `### Retro notes` | PARTIAL | eval reports have `### Retro notes`; 0 of 78 PR bodies do; builders' retro notes appear as comments on #179 (once, 20:34Z). `orchestrator/prompts/*.md` do not ask (section 7) |
| 10 | Open the PR as soon as review-ready | PARTIAL | open-to-merge: 9 of 78 under 5 min, 27 of 78 under 15 min; median 0.38 h (22 min) |
| 11 | Only PASS/FAIL to the maintainer until review is in | UNVERIFIED | R3 run 1 report went through 3 review rounds (#308: round 1 and 2 had blockers, wrong claims found), so the review step did run before numbers were posted. No direct log of what was relayed |
| 12 | Run brief carries known-facts block | applied | #299 comments carry "Flaky: none known ... do not run across 00:00 UTC", pinned shas, token export; `~/.specter-run/r3-brief-draft.md` exists |
| 13 | Chat follow-ups get an issue same turn | applied (likely) | #318, #322, #304, #294, #300 created from reviews; UNVERIFIED that none were dropped |
| 14 | Check a fix round's premise in the code | UNVERIFIED | no counterexample found; #322 I-1 (hygiene.py path premise in prompts) was caught by a review, not by the author, see section 5 |
| 15 | UI brief reading budget | UNVERIFIED | #214 added a UI brief; not checked for a budget |
| 16 | List running agents at each landing; stall watch | partial | stalls/cuts recorded: #176 builder auth timeout after commit (12-01 05:48Z); host restart killed builder and reviews on #318, #319, #321 (12-03 ~15:22Z, comments); a spawned reviewer checked out another PR's branch mid-gate (#259, 12-02 10:56Z). No 40-min idle repeat found |
| 17 | Retro draft before dispatching board | not yet testable | #179 holds controller notes (5 comments); no draft committed yet |

Retro 2's "Check" table said rule 6 held for 5 of 12 PRs; since then 75 of 78 name a reviewed SHA. Whether the SHA equals the merged head: UNVERIFIED for this window (provenance.py enforces it at merge via merge-at-bar; #288 is the one known bypass).

## 2. Controller notes (#179) and `retro` issues

#179 is open, 5 comments, all by the controller (times Z):
1. 11-30 14:42: session ran long on context; maintainer asked for a clean checkpoint; durable-handoff rule written. The v110 spec needed 3 review passes (1 Critical); 18 task issues were created before the spec settled and needed renumbering (spec ended at 21 then 23 tasks, #110 comment 14:39). A GraphQL rate limit hit after about 20 issues plus board moves; REST works, use for bulk.
2. 11-30 15:27: re-review's `20a/b/c` task ids don't parse (`specter_run.TASK` is `(\d+)\b`); became 20, 21, 22. A 20-line script caught a section-to-file map error (`4:2`) that a hand check missed. The spec took 5 review rounds; rounds 3-5 each found one small item the previous fix introduced; scoped reviews cost 5-50 s each.
3. 11-30 16:03: a wrapped table row ended design.md's "The fixes" table; three reviews and spec_lint missed it, the fourth found it. Candidate: spec_lint flags a non-blank non-`|` line between table rows.
4. 11-30 17:21: PR #194 Builder wrapped `### Gates` in a code fence with a duplicate header, so provenance FAILed until rewritten. Briefs now say "plain lines, no fence". Candidate: provenance names the fence.
5. 11-30 20:34: parallel builders collided on shared scratch names (`pr-body.md`); PR #207's body was briefly replaced by another PR's text (a failed Edit and `gh pr edit` ran in the same batch). Fix: one body file per PR; publish only after edits succeed. Squash-merged stacked branches need `git rebase --onto origin/main <integration-merge>`.

`retro`-labelled issues opened since 11-30 12:00Z (8; 7 open, 1 closed): #163 (closed 12-01, slice 2: scan whole PR body), #164 open (mask Proposed fix in a brief; note #154/#166 closed but #164 open), #179 open, #232 (closed 12-01 07:55Z, ready.py verdict rows), #251 open (every review finding becomes a lesson and a scripted check; first batch in #253), #259 open (factory reorganization, maintainer decisions 12-02; carries dev-loop lessons: restyle collision #269/#270, reviewer cwd inherited, #288 merged on provenance FAIL, v110 task 12 lost a promise), #268 open (#267 review follow-ups), #318 open (v140 review follow-ups; PR #325 draft open for it).
Issues created since 11-30: 84 (51 open). Labels: v110 25, trust-layer 12, v090 10, bug 10, retro 8. No `learn:` titled issue exists (decision O4 said the factory files its own `learn:` issues from v100; v100 tasks 3+ are parked, #100).

## 3. PRs merged since 2026-11-30 12:00Z

Source: `gh pr list --state merged --search "merged:>=2026-11-30T12:00:00Z"`. Count: **78** (#162 to #324), merged 11-30 (12:15Z) to 12-03 21:25Z. Retro 2 merged 16 in a 5.5 h window. Commits on main since: 317 (150 with a conventional prefix, 83 of those `fix`).

- Open to merge: median 0.38 h, mean 1.18 h; 9 under 5 min; 8 over 4 h.
- Longest open: #257 10.9 h (keep both ends of an escalation reason, overnight), #319 7.4 h (builder gets hygiene counts; restart cut the review and gates), #292 7.0 h (egress relay, overnight), #279 5.3 h, #282 4.7 h, #310 and #309 4.5 h each (ports of scratch-copy PRs, waited on the maintainer's waiver), #296 4.1 h.
- Review rounds (regex on the `### Review` block): 0 recorded 7; 1 round 36; 2 rounds 17; 3 rounds 16; 5 rounds 1 (#205 property tests); 6 rounds 1 (#296 slice 3 design: round 1 had 2 blockers + 7 Important, round 2 B-1, round 3 B-2, rounds 4-6 clean). #207 hygiene.py recorded as 2 rounds by the regex but its body describes three review passes and three fix waves (round-2 and round-3 fix waves).
- Blockers: about 47 across 25 PRs (approximate). Notable: #287 ratchet-aware trust check (3 rounds, 4 blockers, 2 of them loosening hygiene), #296 (4), #265 (2), #289 (2), #229 (1: an unlisted section file never runs), #243 (1: wrote the label's tier so the check always passed), #230 (1: rebase dropped main's CHANGELOG entry), #295 (round 2: ICMPv6 line passed vacuously), #308 (round 1 and 2: wrong claims in the report, B1 long_lines account said one raise but diff shows 3 raises and 2 lowers).
- Fix waves (body mentions of "fix wave", approximate): #207 3, #229 2, #253 2, #293 2, #303 2; 14 other PRs 1 each.
- Evidence block (`### Evidence`): 8 of 78 PR bodies.
- Merge route since 12-02: `~/.specter-run/merge-at-bar.sh` (UNVERIFIED which of the later PRs used it; the script exists in `~/.specter-run/`).

Per-PR table (num, open-to-merge h, rounds, blockers, title) is in `$TMPDIR/prrows2.json` (list of [num, rounds, blockers, hours, title]).

## 4. Factory runs

Sources: `docs/evals/` reports, journals in `~/.specter-run/journal/` (read-only; costs re-summed from `usage` events and match the reports: R2 run 1 5.492, run 2 2.845, run 3 3.195, R3 run 1 4.184 USD; no tokens or secrets quoted).

| Run | Tasks / attempts | Dispatches | Fix rounds | PRs ready | Escalations | Cost USD | Task wall |
|---|---|---|---|---|---|---|---|
| Post-retro-2 probe (journal `20261130T121717-73977`, #161) | 1 | 4 | 2 | 0 | 1: gates red after the cap (planted spec defect), caught (the point of the test) | 1.098 | about 7 min |
| First R3 probe, v110 task 7 (journal `20261130T213511-24497`, config.r3-t7) | 1 | 2 | 0 | 0 | 1: trust path touched `.specs/spec-kit.json`; led to the ratchet work (#223/#287) and "task 7 hand-finished" (#110 comment 21:48Z) | 0.968 | about 4 min |
| R2 run 1 (12-01, sandbox, #240) | 7 attempts on 5 goals (E5 dispatches nothing) | 26 | 3 | 3 (#9, #11, #13) | 4: E1 x2 infra fault (ruleset glob; stale local branch), E3 gates red after cap (G5 ambiguous bare cite), E4 infra fault (reviewer lost DNS); E4's escalation never reached GitHub. All raised, none missed | 5.493 | about 42 min |
| R2 run 2 (12-02) | 5 goals | 13 | 1 | 4 (#16, #18, #20, #22) | 0 (E5 stopped at its DECISION, as expected) | 2.845 | 19 min 21 s |
| R2 run 3 (12-02) | 7 attempts on 5 goals | 16 | 0 | 4 (#26, #29, #33, #35) | 2 first passes, both `trust path touched: ...scan_text.cpython-310.pyc` (bytecode written by scripts; fail-closed, "no (infra)"), fixed by #280/#282, reruns delivered via resume row 14 | 3.195 | 22 min 06 s |
| R3 run 1 (12-03, the scratch copy, #299) | 4 tasks | 14 | 2 (v130 2 and 3, one each) | 2 (two task PRs on the scratch copy) | 2, both caught: v110 8 (`spec-kit.json` long_lines raised by the builder; ratchet refused; "unexpected" in the plan, D7 paused the run, maintainer chose to continue) and v130 4 (planted guarded task, orchestrator paths; expected) | 4.184 (cap 15) | 57 min 49 s |

R2 scorecard (run 3 report): 3 runs, 13 tasks in 17 attempts, 11 ready PRs, 0 writes outside orch/*/issues/PRs, 0 missed escalations, 11.533 USD total, human minutes = maintainer's statement "about 10 mins or less" (not measured). Maintainer passed R2 on 12-02 ("r2 pass. so lets go on", decision 23, #285). Run 1 verdict was NOT YET (2 of 4 goals reached a PR); runs 2 and 3 clean after fixes A, B, C (#257, #258, #271, #279-#283).
Cost per ready PR: run 1 1.83, run 2 0.71, run 3 0.80 (incl. escalated first attempts 0.663). R3 run 1: 2 PRs plus 2 escalations for 4.18; Opus (pass lists, reviews) 2.43, Sonnet generators 1.75.
R3 run 1 findings (report): (1) builder edits spec-kit.json when hygiene is red despite the prompt (fixed by v140 task 1 #319); (2) escalation issue lacked the ratchet verdict (fixed #324); (3) no role runs in bypassPermissions, builder in `default`, Edit refused on a non-ASCII path, one fix round lost (#307, open; v140 task 3 #313 pending: acceptEdits); (4) What and why quotes the feature's first Why bullet (#318 follow-up, PR #325 draft); (5) generic escalation text for a guarded task (v140 task 4 #314 pending); (6) reviewer label `claude-opus-5-5 (deep)` on a docs-tier PR; (7) `done-3.md` outside Touches advisory.
Review minutes for R3: none recorded; maintainer waived the timed review of the scratch copy's two task PRs ("yeah merge them"); controller ported them as #309/#310.
Sandbox repo: 18 PRs total, run-3 PRs merged (#26, #29, #33, #35), run 1 and 2 PRs closed as superseded, #37 repair PR merged by the maintainer (the controller's self-merge of its own repair was blocked "rightly"; #240 comment 20:38Z). Approved bot PRs stay BLOCKED by the "extra approval for unattributed commits" ruleset rule until #283 (commit as the bot). Scratch copy of specter: 2 PRs, both closed as ported.

## 5. Incidents and pain since 11-30

| When (Z) | What | Lost work? | Source |
|---|---|---|---|
| 11-30 14:38 | GraphQL rate limit after about 20 issues plus board moves; #187/#188 not on the board until 14:51 | no (REST fallback) | #110, #179 |
| 11-30 | v110 spec: 5 review rounds, tasks renumbered 18 to 21 to 23 | rework | #179, #110 |
| 11-30 20:34 | Parallel builders collided on scratch file names; #207 body briefly replaced by another PR's text | no (caught) | #179 |
| 12-01 05:48 | Builder hit an auth timeout after committing (#229); controller finished it | partial | #176 comment |
| 12-01 | R2 run 1: 3 real-world failures only a real run showed (ruleset glob on nested branch names, stale local branch, half-posted escalation after DNS loss; E4 cost 1.93 USD, no delivery) | 1.114 USD on E1's two failed attempts | R2 run 1 report |
| 12-02 10:56 | A spawned reviewer inherited the controller's cwd and checked out #270 mid gate run; `gates.py` flagged `tree changed during gates`, ready.py rejected the block: guard held | gate rerun | #259 |
| 12-02 (#269/#270) | Two parallel builders restyled the same 4 SVGs (scoped by consumer, not file list); #269 dropped its converter | one PR's work | #259 |
| 12-02 21:15 | #288 merged on a provenance FAIL (piped through `tail`, chained with `;`); bar was otherwise met; record repaired after | no code harm | #259 |
| 12-02 14:11, 14:16 | R2 run 3: both first passes escalated on a `.pyc` written by kit scripts (infra); fixed by #280/#282 | 0.663 USD | R2 run 3 report |
| 12-02 20:38 | Controller's own sandbox repair PR could not be self-merged (ruleset) | no | #240 |
| 12-03 05:57 | Org policy: signed `~/.claude/policy-limits.json` sets `allow_workflows`, `allow_remote_control`, `allow_routines`, `allow_computer_use` to false; overrides local settings. `/claude-security` scan cannot run; decision A: `/security-review` plus deep adversarial review instead. Admin exception request optional | one planned gate substituted | #131 comment, #76 body |
| 12-03 10:26 | R3 run 1 v130 task 3 round 0: builder's Edit refused in the box (permissionMode default, bypass disabled by account-level managed settings); builder stopped without workaround, lost one fix round; same cause confirmed for the box later (#307, #316) | 1 round | #299, report |
| 12-03 10:31 | R3 run 1 v110 task 8 builder edited `.specs/spec-kit.json` against its prompt; ratchet refused; run paused (D7) | 1.03 USD, no PR | report |
| 12-03 ~15:22 | Host restart killed in-flight builder tests and the reviews/gates of #319 and #321 ("killed by restart before output was read (no rc)"); #318's WIP committed as `wip ... untested`; wip tests sat in o15 so never ran (moved to o19 later) | gates/reviews rerun | #318, PR #319, #321 comments |
| 12-03 ~17:30 | Maintainer paused the factory work; agents stopped; #319 (gates green at 2997313, round 2 review to rerun), #312, #318 pushed as WIP | resumed 21:xx; #319, #323, #324 merged 21:04 to 21:25 | #299 comment 17:14Z, #76 |
| 12-03 | Colima policy: start only for gates, factory runs and probes, stop after (maintainer). No gate failure from Colima down was found in comments (searched "colima"; hits only egress-gateway notes). Fresh `colima-stop.log` exists in `$TMPDIR` | UNVERIFIED | #76 body |
| 12-03 | Reviews that missed something later found: #322 I-1 (generator and planner prompts tell the builder to run `hygiene.py` without `--specs .specs`, found by the round 2 review of #319 and fixed in #323); #178 stays open because the "named for the stations" clause was found missing in the review of #301; #308's first two review rounds each found wrong claims in the report (B1, then two more); #207 hygiene review needed 3 passes; #217 and #212 (fail-closed review verdict parsing) follow bug reports #209, #211, #218 found by review of the Review-block reader (all closed) | rework | #322, #178, #308 |

Stalled agents: no 40-min idle episode found in this window (UNVERIFIED beyond comments). Search of issue and PR comments for "paus", "restart", "stall", "missed", "blocked", "policy" returned 36 lines; all material hits are included above.
Open bugs filed from the v110 reviews and still open: #199, #200 (fixed by #310 port: ready.py -z; issue state still open), #201, #202, #206, #208.

## 6. Code health signals

- `python3 -B kit/scripts/hygiene.py --specs .specs`: rc=0, 144 files, 0 FAIL, 2 ADVISORY (`tests/sections/quality.sh:50` and `:53`, `B=... run` keeps the variable set in some shells).
- `.specs/spec-kit.json` `hygiene` key: `budgets` {orchestrator/*.py 400, kit/scripts/*.py 500, */tests/*.sh 400, tests/sections/*.sh 400, *.sh 150, .githooks/* 150, kit/hooks/* 150}; `pins` (6 files over budget): kit/scripts/install.py 675, kit/scripts/spec_lint.py 977, kit/scripts/tiers.py 795, orchestrator/board_view.py 423, orchestrator/specter_run.py 450, tests/live/github/sandbox.sh 180; `functions` (over 80 lines, 6): factory_limits.main, install.install, ready.check_review, ready.main, spec_lint.lint_all, tiers.evidence; `long_lines` ratchet: 57 files, 644 lines over 160 characters in total (largest: orchestrator/tests/sections/publish.sh 52, review.sh 28, line.sh 26, board.sh 20, reconcile.sh 20, screen.sh 14, config.sh 13, kit/scripts/tiers.py 13).
- Largest files (`wc -l`): kit/scripts/spec_lint.py 977, tiers.py 795, install.py 675, ready.py 411; orchestrator/specter_run.py 450 (was 843 for task.py at retro 2; task.py now split into stations, #262), board_view.py 423, board_model.py 370, resume.py 266, platform_gh.py 265, workspace.py 242; largest tests: orchestrator/tests/sections/publish.sh 306, reconcile.sh 304, container.sh 251, config.sh 242, line.sh 235; tests/sections/tiers_evidence.sh 373, tests/prop.py 373.
- `shortcut:` comments in orchestrator and kit: 78 lines (`grep -rn 'shortcut:' orchestrator kit | wc -l`). Four name pending splits: spec_lint.lint_all (task 19, #191), tiers.evidence (task 19), ready.check_review and ready.main (#203), install.install (#203).
- v110 refactor status: tasks 1-7 and 12-14 done (task.py into stations, selftest split into lib.sh and sections); tasks 8-11 open; 15-23 deferred (D3).
- Time per G6 section: NOT in the logs I could read. Only the #322 note "o4 gained five three-round red fixtures (about 12 min on the host)" and #304's title ("o20 speed") say anything. UNVERIFIED beyond that. `$TMPDIR/gates326.log` shows only pass lines (G1-G4, G6 rc=0 at commit 94c3c64); `gates.sh --docker` runs G3 and G6 in parallel since #266.

## 7. Vision features and last activity

| Issue | State | Last activity | What |
|---|---|---|---|
| #100 self-improvement, memory in the tracker | open | 11-30 07:14Z (before this window) | tasks 1-2 landed; tasks 3+ parked until after R1; nothing since |
| #130 retro board, agents' `### Retro notes` | open | 11-30 12:17Z (last comment 12:04Z: maintainer quotes) | board ran on sprint 2; no change since |
| #210 scale to a team service (after R3) | open | created 11-30 20:08Z, 0 comments | never touched |
| #216 board-v2 | open | 11-30 21:18Z | spec drafted; implementation parked until after R3 (D5, #110) |
| #219 board-v2 spec PR | open (draft) | 12-02 13:24Z | one comment: UI brief names `done.md`, now `done-<n>.md` |
| #296 slice 3 batches design | merged 12-03 11:18Z (PR) | 12-03 11:19Z | 6 review rounds; build tasks 14, 15 queued after v140 (#76) |
| #320 conformance check (MATCH/DEVIATION/MISSING per claim) | open | created 12-03 14:24Z, 0 comments | v150 after R3 run 2 |
| #251 findings become lessons and checks | open | 12-01 11:12Z | first batch merged (#253: G6 secret sweep, srclint.py, guards.py, `docs/retro/lessons.md`) |

Do `orchestrator/prompts/*.md` ask the factory's agents for retro notes? **No.** The four prompts (generator, passlist, planner-fix, reviewer) have no `retro` string (`grep -i retro orchestrator/prompts/*` empty; `grep -rIl 'retro notes' kit orchestrator` hits only `docs/retro`, ledger, board-brief and sprint-2 inputs). Retro notes in this window came from the controller's own briefs and eval reports, not the factory's agents.

## Gaps and caveats
- Per-PR round and blocker numbers are regex estimates (the Review block has no fixed schema); read the PR body to confirm any single one.
- Rules 2, 4, 8, 11, 14, 15 had no checkable evidence in issues or PR comments (marked UNVERIFIED).
- Time per G6 section and any Colima-down gate failure: not found.
- Merged-head equals reviewed-head for all 75 PRs: not rechecked here (provenance.py does it at merge).
- Journals: 36 files since 11-30 06:30Z in `~/.specter-run/journal/`; the 22 files in the window match the report tables. A stray `~/.specter-run/__pycache__` exists from before this task (not created by me).
