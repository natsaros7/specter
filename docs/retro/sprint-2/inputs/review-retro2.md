# Review: docs/retro-board (docs/retro/board-brief.md, docs/retro/ledger.md)

What this change does: adds a reusable brief for a five-lens retro board, wires it into the ledger's cycle, adds working
rules 6 to 9, and records retro 1's "Board pass" (theme table, draft corrections, verdict).
Checked: all commit SHAs and line counts, the 5 issues, the 5 lens files, #76, #110, #127, #130 comments, merged-PR list.
spec_lint (G4 part) and readme_check exit 0. No private names, emails, home paths or tokens in the diff. Both links resolve.

Verified true: task.py 484 -> 684 (c3631cf, 441eb68); selftest.sh 302 -> 906 (575ca2d, 441eb68); 78 non-merge commits / 28 fix
at f4e4c04 (then main); 12 of 16 PRs (#93..#123) with no SHA in Gates; four unreviewed fix waves (SHAs exist); $0.42+0.99+0.598 =
$2.01; #76 stale 25 min after trial end (06:41Z vs 07:06Z); #110 blocked-after-unblock; "2 of 4 criticals from the previous fix"
(N1 round 1, nested-repo C1 round 2); merge-rule decision matches #76 "How to work" Merges bullet; #134..#137 match the table.

## Important

1. Wrong fact: "$1.41 of the $2.01 ... on escalations caused by infrastructure" (ledger.md, Board pass, "Cost" bullet; same
   claim in #134 body and in the draft's Numbers row "Escalations caused by infrastructure ... 2 of 2" and pain 1).
   Only R1 run 2 ($0.99) was infra (DOCKER_HOST). Run 1 ($0.42) died because the pass list demanded command output the
   generator could not run, a prompt/design flaw (`docs/evals/2026-11-29-acme-orchestrator.md` lines 13, 30, 57-59: "the cause
   is the model's behaviour"; inspector lens "Went wrong" 4). The Foreman lens wording was loose and the pass copied it.
   Fix: "$1.41 of $2.01 went on the two escalated runs (a pass list that asked for commands the generator cannot run, then a lost
   DOCKER_HOST)". Correct the "2 of 2" row and pain 1's root cause in the same pass, and the #134 body.

2. The Board pass lists a draft root-cause correction but misses others the lenses raised and the brief's own step 4 asks for
   ("any correction to the draft's root causes"):
   - Draft "Went well": "Asking with previews ... approved at the next preview". Maintainer lens: the preview came after v2 was
     built and rejected; rule 8 now says the opposite. Not corrected.
   - Draft "Corrections from the maintainer" lists 5; the maintainer lens counts 6 ("too simplistic", the #125 question).
   - Draft pain 5 "Done" while #76 was stale again (mentioned under staleness, but the Done mark stays).
   Fix: add two lines under "What the draft missed" or edit those draft rows and say so.

3. Theme "Approval load" is not the foreman's finding. Ledger: "a 9 h idle wait for a merge" (lenses: maintainer, foreman).
   Foreman lens: the critical path waited ~9 h with NO PR open (PR #123 created 06:31:18Z, merged 14 s later); cause was PR
   creation tied to the merge decision. The decided rule (controller merges) does not fix that, and the foreman's action 3
   ("open the PR when a branch is review-ready, label it Waiting on Nikos") has no home anywhere: no issue, no rule, no
   parking-list entry. Fix: reword the cell to "about 8 merge instructions, and a 9 h wait with no PR open", and add the
   foreman's action as a working rule (S effort) or an issue. Same for foreman's "cost per issue at close", worktree
   hygiene, and maintainer's "one resume pointer" (the #76 body still points at the tasks.md Resume block, which #127 now
   only checks for staleness): either park them in the table or say they were dropped.

4. Reuse: a fresh session cannot run retro 2 from board-brief.md alone.
   - board-brief.md:3-5, 17: the brief sent to each agent says only "your lens is `<lens>`". The "Judges" text for that lens
     sits in the table above the `---` and nothing says to paste it. The agent gets a name, not its scope.
   - board-brief.md:3, 15, 54: it never says what to send. Is it everything below the first `---` (including "Facilitating",
     which is for the facilitator) or only the middle block? Say "send the block between the two `---` lines, plus the lens's
     table row".
   - board-brief.md:25, 34: `<retro input dir>` is never defined or filled. Retro 1's inputs lived in one session's scratchpad.
     Add a step 0: "create `<dir>`, copy the sprint's agent briefs, reports and reviews into it, check that every report has
     `### Retro notes`".
   - No archive step. Lens outputs and the cited `review-*.md` files live in a scratchpad that a reboot clears. The Board pass
     cites no lens file and breaks ledger rule "Numbers, each from a named source" (e.g. 12 of 16, 719 s, USD 1.41 have no
     source in the entry). Fix: add to Facilitating "attach the five lens files to the #130 comment (or commit them under
     `docs/retro/board/sprint-<n>/`) and cite them in the Board pass".

## Minor

5. Theme-table lens attribution, row 1 (ledger.md "Dry-run inputs and the task-2 handoff"): "architect, foreman". The foreman
   lens only touches it in a root-cause clause; its actions are the journal, tracking and the PR wait. The inspector lens
   raised it in "Improve" ("a cheap preflight review of runtime inputs before the next real-token run"). Better: "architect,
   inspector, foreman (root cause only)". #134's body repeats "architect and foreman". Other rows check out against the lens
   files.

6. "about 8 merge instructions in one evening" (ledger.md, table row 6): the maintainer lens counts #111, #114, #116, #119,
   #121 (19:09 to 20:23) plus #96, #102 and #123 (a standing instruction, next morning). Five in 74 minutes, eight over the
   sprint. Reword to "8 over the sprint, 5 of them in 74 minutes".

7. ledger.md "Writing an entry" step 3: "Every agent report of the sprint ends with `### Retro notes`". True for sprint 2
   controller dispatches only (rule 9). Factory agents get it after R1 (#130). Say "every controller dispatch report; the
   factory's agents from after R1".

8. ledger.md:47-52 rules 7 and 8 have no issue or check behind them ("Retro 1 board" only), unlike rule 6 (#137) and 9 (#130).
   The cycle step 4 wants a named home. Fine as rules, but the maintainer lens asked for a "definition of done" gate (action 3,
   effort M); the table says "working rules 7 and 8" with no note that the "two timed captures" part is rule 2.

9. board-brief.md: no model tier named for the five agents. Cost and quality differ between a light and a deep agent; the
   pilot's tier is not recorded either. Add one line ("run each lens on the standard tier unless the sprint was security
   work").

10. The decision row has no source link (ledger.md, "decided 2026-11-30"). Point to #76 "How to work" Merges or the #123
    comment, so a reader can check it.

Verdict: FIX, 0 Critical, 4 Important, 6 Minor.

---

# Re-review of 86a1c0c (scoped)

Gates: spec_lint (.specs) rc 0, readme_check rc 0. Links: decision comment 7271677965 on #130 exists and says what the cell says;
#105 comment holds the "too simplistic" quote; #135 and #127 carry the parked comments.

Per finding:
1. Cost fact: FIXED in ledger.md (Numbers row, pain 1, Cost bullet). OPEN: the #134 body still says "$1.41 went on
   escalations caused by infrastructure" (Problem bullet). Edit the issue.
2. Draft corrections: FIXED (Went-well item annotated, corrections list extended, pain 5 now "Partly done", new bullet
   "Draft items the board corrected"). Minor wording: that bullet says "6, not 5", but the list now has 7 bullets because it
   still holds the "stale 0.11 body of #76" item, which the maintainer lens did not count. Say "7, up from 5" or drop that item.
3. 9 h wait and dropped actions: FIXED (cell reworded, rule 10, parked row, comments on #135 and #127). The #76 "How to work"
   bullet still points at the tasks.md Resume block; fine until #127 lands.
4. Brief reuse: FIXED (step 1 input dir, step 2 which text to send and `<judges>`, tier named, archive in sprint-1/).
   Minor: the brief tells the facilitator to copy briefs, reports and reviews into sprint-<n>/, but only the five lens files
   were archived, so the lens files still cite `review-*.md`, `rereview*.md`, `scratchpad/...` that do not exist in the repo
   (architect.md:2,22; inspector.md:2). The Board pass line "the source for every number below" overstates this. Say "the
   lens outputs; the reviews they cite are not archived" or copy the cited files.
5. Lens attribution: FIXED in ledger.md (architect, inspector, foreman on cost). #134's body still says "architect and foreman"
   (same issue edit as 1).
6. Merge count: FIXED. 7. Retro-notes scope: FIXED. 9. Tier: FIXED. 10. Decision link: FIXED.
8. Rules 7 and 8 homes: not addressed (was Minor; acceptable, no change needed).

Sanitised archive scan (docs/retro/sprint-1/*.md): no /Users, /private, /tmp, /home, emails, IPs, URLs, tokens or private
project names. Only `natsaros7` (public repo owner, already in the ledger links) and "Nikos" appear. `~/.specter-run` is fine.

New breakage: none found.

Re-review verdict: FIX, 0 Critical, 0 Important, 3 Minor open (#134 body wording; "6, not 5" vs 7 bullets; archived lens
files cite unarchived reviews and the "source for every number" claim).
