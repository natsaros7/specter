# Inspector lens

> Facilitator correction (review of #341): "8 of 78 PRs carry `### Evidence`" counts one heading level only. 57 of 78 have an Evidence section (48 use `## Evidence`); 21 have none.

Evidence below is from `docs/retro/sprint-3/inputs/retro3-inputs.md` (cited as "inputs §n"); PR round and blocker counts there are regex estimates.

## Went well
- Rule 6 provenance held at scale: 78 of 78 merged PRs have `### Gates` and `### Review`, 75 name `reviewed at` (retro 2: 5 of 12). The 3 without are #162, #165, #166, all before #168 (inputs §1).
- Review caught real blockers before merge: about 47 across 25 PRs, e.g. #287 (2 blockers loosened hygiene), #243 (the check wrote the label's tier, so it always passed), #229 (an unlisted section file never runs), #295 (ICMPv6 line passed vacuously) (inputs §3).
- Deep-tier review on trust-layer PRs from round 1 (rule 3): #287, #292, #293, #324 reviewed by claude-opus-5-5 with Sonnet builders (inputs §1 row 3). #324's body shows the split.
- The factory's own guards held under real runs. R3 run 1 escalated both guarded cases (v110 task 8 ratchet refusal, v130 task 4). R2 had 0 missed escalations in 3 runs. `gates.py` flagged `tree changed during gates` when a reviewer checked out #270 mid-gate, and ready.py rejected the block (inputs §4, §5).
- Report review stopped wrong numbers going out. #308 went three rounds; B1 said one raise where the diff shows 3 raises and 2 lowers (inputs §3, §5).

## Went wrong
- #288 merged on a provenance FAIL. Root cause: the controller piped provenance through `tail` and chained the merge with `;`, so the exit code was lost. Evidence: #259 comment 12-02 21:15Z (inputs §1 row 6). It was repaired afterwards by `merge-at-bar.sh`; whether later PRs all used that script is UNVERIFIED (inputs §3).
- Review is the main place defects are found, and the same classes recur late. #322 I-1 (prompts tell the builder to run `hygiene.py` without `--specs .specs`) was found by the round 2 review of #319, not by the author. #178 stays open because a "named for the stations" clause was found missing in #301's review. #207 needed 3 passes, and the v110 spec needed 5 rounds, with rounds 3-5 each catching the previous fix's slip (inputs §2, §5). Root cause: author checks are not scripted, so reviewers redo the same hand checks.
- Fix-round premises are not checked mechanically. The v110 spec table row wrap was missed by three reviews and spec_lint, and found by the fourth (#179 comment 16:03Z). The lesson-to-check loop (#251) has 1 batch (#253) and nothing since 12-01 (inputs §7). Root cause: findings stay as prose.
- The factory's own Inspector evidence is thin. Only 8 of 78 PR bodies have `### Evidence`, against a rule that every PR gets one (inputs §3). Rule 11 and several others have no checkable record (inputs Gaps). Review minutes for R3 were not recorded and the timed review was waived (inputs §4). Root cause: evidence is not a gate field.
- Tier did not always match the risk. The reviewer label `claude-opus-5-5 (deep)` appeared on a docs-tier PR (R3 finding 6). The `/claude-security` scan was substituted by `/security-review` plus deep review because of org policy (#131 comment, inputs §5). Root cause: the tier label is written by hand and not derived from Touches.
- A host restart killed the reviews and gates of #319 and #321 with "no rc". #318's WIP was committed `untested`, and its tests sat in a section that never ran until moved from o15 to o19 (inputs §5). Root cause: gate and review runs are not resumable, and a section that never runs is not detected (the same class as #229).

## Improve
- Make provenance and merge one non-bypassable step: `merge-at-bar.sh` as the only merge route, with a hook or a check on the merged PR that its merge commit matches the `reviewed at` SHA (inputs §1, #288).
- Add a G4 check that every section file under `tests/sections` and `orchestrator/tests/sections` is listed in a runner. #229 and #318 were the same defect.
- Move the late-found classes into scripts: `spec_lint` flags a non-`|` line between table rows (#179), provenance names a fenced `### Gates` (#179 comment 17:21Z), and a prompt lint checks that `hygiene.py` calls carry `--specs`.
- Make `### Evidence` required when the diff touches user-visible output, and have ready.py check for it (8 of 78 today).
- Record the review's tier and the Touches-derived expected tier side by side, so a mismatch such as R3 finding 6 is flagged rather than noticed.

## Proposed actions
1. Add a ready.py or G4 check that merged PRs satisfy provenance, and a section-reachability check (every section file is run) | #288 merged on FAIL; #229 and #318 had tests that never ran (inputs §1, §5) | zero merges without provenance PASS in the next sprint's list, and a planted unlisted section turns G4 red | S-M
2. Script the review classes that recur: spec_lint table-row wrap, the provenance fence message, and a prompt lint for `hygiene.py --specs`. Each lands with the finding that exposed it (#251 loop) | #322 I-1, #179 comments at 16:03Z and 17:21Z, 5-round v110 spec | fewer rounds per PR: the share of PRs needing 3 or more rounds (16 of 78 today) drops, and no repeat of a class already scripted | M
3. Make evidence and tier derivable: require `### Evidence` by Touches class, and derive the expected review tier from Touches and compare it to the label | 8 of 78 have Evidence; docs-tier PR labelled deep (inputs §3, §4) | ready.py rejects a UI or output-changing PR without Evidence, and the tier-mismatch finding does not appear in the next run report | M

## Missed by the draft
The draft already has the never-runs class (its item 3, a case counter), #288 and `merge-at-bar.sh` (its item 6), and the 75 of 78 provenance figure. It lacks:
- Only 8 of 78 PR bodies carry `### Evidence`, although the ledger's own Review row (line 12) and the merge-authority decision require the block.
- Tier mismatch: the `claude-opus-5-5 (deep)` label on a docs-tier PR (R3 finding 6), and the `/claude-security` scan replaced by `/security-review` because of org policy.
- The late-found classes the reviewers caught by hand, which have no scripted check yet: the table-row wrap that three reviews and spec_lint missed (#179 16:03Z), the fenced `### Gates` that provenance does not name (#179 17:21Z), and `hygiene.py` called without `--specs` in the prompts (#322 I-1).
- The merge-route check: which later PRs used `merge-at-bar.sh` is unverified.
