# Review: docs/evals/2026-11-30-acme-container-trial.md (c70d16f)

What this change does: adds one eval report for the first container-runtime run of E2 (3 dispatches, green, pr.md written, branch pushed), with a comparison table against R1 run 1, run 2 and the hand run, a section on whether the Builder used the shell, and retro notes.

Verdict: FIX (2 Critical, 6 Important, 4 Minor). Numbers from the journal are right. The problems are in the reasoning about the shell, the R1 run 1 cause, and a few things that should not be in a public file.

Checked and correct: every per-dispatch time, token, cost, tier, verdict, blocker/advisory count, the 3 min 23 s wall time (06:37:41Z to 06:41:04Z), the 0.60 USD total (0.1374 + 0.1561 + 0.3040), the 37 s gate (06:39:42Z to 06:40:19Z), commit ids 3d08fe9 and 5d5f60c, the +27/+4 line counts and the 16-line done.md. Run 2 and run 1 per-dispatch columns match their reports. Both evidence URLs return HTTP 200 (image/png). Both images match the report and journal (3m 23s, $0.60, Build 1m 30s, 263,610 tokens = 18 + 4,664 + 237,498 + 21,430). The work dir is gone and `runs/<id>/` holds only journal.jsonl, pr.md and advisories.md, as stated. No emails, tokens or absolute home paths. `docker run specter-box:0.1` confirms Claude Code 2.1.332 and git 2.34.1. #135, #123, #103 and #65 exist.

## Critical

1. Line 64: "The two earlier R1 failures (no shell, docker context) did not recur: preflight passed and the gates container ran." This misstates the R1 run 1 cause.
   - Run 1 escalated because the pass list demanded red evidence that only a command can produce, the generator prompt did not say Bash is unavailable, and the host runner's allowlist (`Read Edit Write Glob Grep`) denied Bash, so the generator stopped without a report. That is a clash between the prompts and the runner's permissions in host mode, not infrastructure.
   - The report never says this. The table row (line 28) says only "no `Bash`, 5 denials". Line 64 pairs the no-shell failure with the docker-context one and credits preflight and the gates container, which suggests the container fixed it.
   - It did not. Run 2 already showed the prompt fixes (#102) working under the same no-shell host runner (report written despite no shell). The container run says nothing about that fault.
   - Fix: add one sentence to the intro or the table note, for example: "R1 run 1 escalated because the pass list asked for command output and the generator prompt did not say Bash was unavailable while the host allowlist denied Bash; run 2's prompt fixes (#102) removed that, and the container adds a shell on top." In line 64 split it: the no-shell failure was fixed by #102 (run 2), the docker-context failure is what preflight and the gate container address.

2. Line 62: "box dispatches, the in-box Maven cache, ... gates in a no-network container ..." is stated as shown. Only part of it is.
   - Shown by the journal: preflight, dispatches rc 0, trust_check, gate rc 0, tier, review, pr, push.
   - Not shown: that the Builder used the in-box Maven cache at all. The report's own shell section says that is unknown. The cache size not growing "says only that nothing new was needed" (line 42), so it cannot back a claim that the cache works.
   - "No-network" is the design from `orchestrator/README.md` (`--network none`). No journal event records it for this run. This is a smaller point; the journal does not show the docker flags.
   - Fix: drop "the in-box Maven cache" from the list, or write "the in-box Maven cache was mounted but its use is not shown (#135)". Write "gates in the gate container (README design: no network; not recorded in the journal)".

## Important

3. Lines 37-38: "read 237k cached tokens" is offered as circumstantial evidence of shell use, but the no-shell R1 generators read more: 354.9k (run 1) and 317.5k (run 2), both in this report's own table (line 27). The bullet argues the wrong way. Fix: delete the cache-read clause.

4. Line 37: "17 to 33 s in R1". R1 run 1's generator took 34.3 s (line 25), so the range is 17 to 34 s. The comparison is also confounded, and the report does not say so.
   - In the trial the generator did the test and the production guard (`OrderService.java` +4, `OrderOutboxIT` +27, 2 files, output 4.7k tokens). The R1 generators wrote a test only (26 lines, 3.7k and 3.9k out), per the run 1 report.
   - The pass list for this run also covers the guard (items 6, 7, 10), and tasks.md task 1 is "Test first, then skip the event". So more work explains much of the 91 s.
   - R1 also wrote the same-named test with no shell, so "hard to get right without running it" (line 38) is weak.
   - Fix: correct the range to 17 to 34 s, add "the trial generator also wrote the production guard (+4 lines, 2 files), R1 wrote the test only", and say the 91 s does not separate the two causes.

5. Lines 39-40: "The reviewer's pass-list red-evidence item says the evidence is the orchestrator's to produce". Item 5 of the pass list (done.md on the branch) says "It must be clear from the diff that the new test fails on the base code", so the evidence is read from the diff, not produced by the orchestrator. The "orchestrator runs it" idea comes from the R1 run 1 fix list, not from this item. Fix: "pass-list item 5 asks only that red-on-base be clear from the diff, and the reviewer judged it from reading (advisory 2), so no red run by the Builder is visible."

6. Line 8: `container_allowed: "2026-11-29 Nikos (<employer> OK)"`. This file is the only place in the repo that names the employer; `orchestrator/config.container.example.json:3` has `<who approved>`. Fix: write `"2026-11-29 Nikos (org OK)"` or just "the approval note and its date".

7. Line 89 and line 86, the retro notes.
   - "see watch-for-stalled-agents" points at a private skill or note that is not in the repo.
   - "(80+ minutes idle risk)" and "the notice did not reach me, and the controller had to nudge" are session chatter that a reader cannot check and that the journal contradicts (the run took 3 min 23 s).
   - Line 86 is garbled: "the brief's exact values (config keys, `plan` from the sandbox cwd aside)".
   - The ledger asks for `### Retro notes`, so keep the block, but cut the private reference and the unverifiable idle figure, and rewrite line 86 as: "Went well: the brief's config keys were enough to run without a retry."

8. Line 65: "The board showed the run live and afterwards". Neither screenshot shows it live. Both are post-run ("Idle as of 09:25:39", "PR pushed"). The retro note says the first captures came out identical to the plain page. Fix: "The board shows the finished run" unless a live capture exists. Also add that the panel's Model field comes from the current config.json (the board says so itself under the pipeline), so it is not a journal fact for this run.

## Minor

9. Lines 24 (R1 run 1 "1 min 3 s", R1 run 2 "2 min 26 s"). Their own cited timestamps give 00:58:15Z to 00:59:16Z = 61 s and 18:27:02Z to 18:29:27Z = 145 s. The board in the screenshot shows 1m 01s and 2m 25s for those two runs. The error is inherited from the earlier reports. Fix: write 1 min 1 s and 2 min 25 s in this table, or footnote the old values.

10. Line 85: "journal rc 0 on `preflight`, `gate`, `pushed`". The `pushed` event has no rc field. Fix: "rc 0 on `preflight` and `gate`, `pushed` event present".

11. Line 6: "196 MB" for `specter-box-m2`. `du -sh` now reads 195.4M (MiB), so this mixes units. Fix: "about 195 MiB". Line 6 also says JDK 21.0.13; the image reports 21.0.13.1.

12. `board-run.png` clips the last pipeline step at the right edge, so the PR step is not visible; the caption does not mention it. Fix: widen the viewport for that capture, or note it.

Format: sections follow the earlier reports (title, result, table, what happened, what it shows, what to fix next). The extra "Did the Builder use the shell?" section and the retro notes block are fine; the earlier reports' "Tool denials" section is replaced by a table row, which is acceptable. No private project names (only specter, acme-shop, ORD-152, `specter-acme-m2`, `specter-box-m2`). The word "<employer>" (finding 6) is the only private name.

Not checked: whether `specter-box-m2` was 196 MB before the run (only its current size was readable); the run's real docker flags (not in the journal).

---

# Re-review of 82422cd

Verdict: CLEAN for the 12 findings. Two optional minors remain (R1, R2). "<employer>" appears 0 times in the file (grep -ci = 0). No emails or absolute home paths.

Findings status:
1. Fixed. New "Background on the R1 failures" paragraph states the cause (pass list asked for command output, prompt did not say Bash was unavailable, host allowlist denied Bash). "What it shows" now says #102 fixed the no-shell failure (seen in run 2) and the container did not.
2. Fixed. "What it shows" now lists only what the journal shows. The no-network setting is "README design, not recorded". The Gates rc cell says the same.
3. Fixed. Cache-read tokens are now explicitly "below R1's no-shell generators".
4. Fixed. Range corrected to 17 to 34 s, and the confound (guard +4, 2 files, versus a test-only R1) is stated. The "hard to get right" claim is dropped.
5. Fixed. Item 5 is now quoted correctly ("clear from the diff", judged by the reviewer's reading, advisory 2).
6. Fixed. Now "corporate OK".
7. Fixed. The skill reference and the "80+ minutes" claim are gone, and the garbled line is rewritten. See R2 for the replacement timing claim.
8. Fixed. The text says the board shows the finished run, with the Model-field caveat.
9. Fixed. The table now has 1 min 1 s and 2 min 25 s, matching the journal timestamps and the board.
10. Fixed. Now "rc 0 on `preflight` and `gate`, `pushed` event present".
11. Fixed. "about 195 MiB", JDK 21.0.13.1.
12. Fixed. The re-cropped board-run.png (1500 px wide) shows all seven steps including PR. Both URLs return HTTP 200, and step-panel.png is unchanged.

New or remaining (optional):
- R1 (Minor, "What it shows" first bullet, and the Gates rc row): "The box Maven cache was mounted" is README design, not a journal fact, like the no-network setting. Fix: "is mounted by design (README)" or drop it.
- R2 (Minor, last "Went wrong" retro note): "the controller's nudge came about 07:2x, roughly 40 minutes later" has no time zone and cannot be checked against the journal. Fix: "about 07:2xZ", or drop the clock time and keep "roughly 40 minutes later".
- Format: the board-run bullet in "What it shows" is now one very long line (the Model-field caveat is inline). Cosmetic; move the caveat into the parenthetical.
