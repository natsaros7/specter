# Maintainer lens

Window 2026-12-04T17:42Z to 2026-12-11T13:00Z. All times UTC. Sources: #76 comments and body, PR timestamps (`gh pr view`),
#440/#446/#508 comments, `docs/evals/2026-12-09-specter-r3-run3.md`, `retro5-inputs.md`.

## Went well

- **The sprint's four process gates mostly landed, and the first three on the maintainer's own pain.** #335 and #400 closed 12-07 20:44Z (v170, #416), #339 closed 12-08 09:10Z (#441); `track.py --audit` went from rc=1 (10 mismatches) to rc=0 (0 among 328 issues). Evidence: `gh issue view 335 400 339`; inputs section 2.
- **A rule complaint became a PR in minutes.** The maintainer wrote "this is unacceptable. at any point the handover should be durable" at 12-08 10:59Z (#76); #446 (rule 22) was opened 11:02Z and was review-clean and gate-green at 11:13Z (#446 comments).
- **Escalations that carried a recommended option got a one-line answer.** 12-08 08:22Z four AskUserQuestion choices answered at once; 12-10 08:42Z "accept the recommended options, go on" (v200 Q1 to Q3); 12-10 14:34Z to 14:37Z v230 Q1 to Q3 defaults, plus two feature adds and approval in three messages (#76).
- **Steering changes were absorbed the same day into the durable record.** 12-09 13:52Z "need me only when something major needs my attention" and 12-11 10:41Z "finish up a story ... than juggle 3-4 open ended fronts" both appear in the #76 body (Micro header: "WIP: one story to its story PR at a time") and the #343 Roadmap section.
- **The merge bar and `--match-head-commit` kept the maintainer's merges safe.** The bar refused #549 on a missing "In one line" and Evidence (controller transcript, inputs section 5); #482 was merged "pinned to d91166a after provenance PASS" (#76 12-09 12:54Z).

## Went wrong

- **Status reached the maintainer only when he asked; he asked 19 times.** 12-09 alone: 07:18Z, 08:41Z, 09:14Z, 09:25Z, 09:31Z, 09:37Z, 10:45Z, 11:52Z, 12:54Z (inputs section 3). Between 08:56Z and 09:42Z he sent 7 messages to get a stop ("in the nearest checkpoint ... commit and push" to "ok stop"), including "is #460 merged?" and "is it committed?". Root cause: no push cadence; the controller reports at landings and answers questions, and nothing says "N min since the last line to you".
- **Docs PRs to main waited a day on a ping he never saw.** #440 was "ready to merge ... Pinged the maintainer" at 12-08 09:31Z, merged 12-09 07:32:44Z (22 h); #446 ready 12-08 11:13Z, merged 07:32:48Z (20 h), the same seconds as "Merge #440 and #446 - what are you waiting for then. ... i approve" (#76 07:32:29Z). Root cause: the bar refuses PRs into `main` (#76 step 5), so even a docs-only PR needs his word, and the ask was a PR comment, not a line where he is reading (#440, #446 comments).
- **The #76 resume body is stale in the places a fresh session reads first.** The R3 row says "run 3 stopped at task 4 on #477 ... 7 so far"; the run report says 7 of 7 delivered, reruns done, "R3 count 14 of 20" (`docs/evals/2026-12-09-specter-r3-run3.md` Result). The vision table's last activity is 12-03/12-04 for #330 and #343 although #330 got 9 comments and v150 to v230 shipped. "Local state" lists `~/.specter-run/wt/v180-story`, `v180-live-run`, `r3run3`, `rule20`: `ls` finds none of them. Root cause: the body is rewritten at "every landing" for the Micro block only; the Macro and Local state blocks have no owner or check.
- **Asks to the maintainer were not executable as written.** 12-11 11:33Z his reply to the controller's ask list: "run writing-for-agents - give me exact command on that. label one dogfood-mirror issue specter:pick ... do it please i dont know how to do it manually / your Colima profile (#438) - what about it? / ... show it to me". #76 still carries "Asked of Nikos: run `/writing-for-agents` on the three v210 files" at 12:52Z, and step 4 notes docker "prompts the maintainer". Root cause: asks name a task, not the exact command or a default the controller will apply if he is silent.
- **The retro cycle slipped and the gate that would force it is not built.** The #76 Order item 1 reads "Retro (overdue since 12-04)"; #330 is still open in milestone 1.0 with 9 comments, all retro inputs; #508 (the umbrella) is in `later` with 0 of 10 boxes ticked; `### Retro notes` in 15 of 60 PR bodies, none after #449 (12-08 12:04Z) (inputs sections 1, 4). The maintainer had to ask on 12-11 12:25Z "retros? self improving? how are we doing". Root cause: the retro was a written rule (#330's whole point) and notes had an inbox but no owner or trigger.
- **Four stories were open at once on 12-10 to 12-11, and stalls were silent.** v200, v210, v220, v230 (inputs section 2) until he wrote at 10:41Z that he wants one finished at a time. Three builders sat idle about 7 h unnoticed (#508 12-10 16:18Z: "nothing arrived, so the controller did not notice"); v210 and v220 are still open stories. Root cause: no heartbeat and no WIP check at story start; the WIP rule was only written after his message.

## Improve

- Make "ready for the maintainer" one place: a single line per item in #76 or the chat ("#N ready, gates rc 0 at SHA, review CLEAN, say merge"), and let the bar merge docs-only and spec-only PRs to `main` at the same bar as task PRs, leaving only code/rule/release PRs to him. Evidence: #440/#446 above; #76 Working rules "controller merges docs, specs, prompts" versus step 5 "bar refuses main".
- Push a checkpoint line every 30 minutes while he is in the session (what merged, what is running, what waits on him). Evidence: 19 status questions; the 12-09 stop took 46 min.
- Give every ask a default and a command: "I will do X at HH:MM unless you say otherwise; command: ...". Evidence: 12-11 11:33Z reply.
- Run a stale check over `#76` itself at each landing: grep it for any worktree path that no longer exists, any date older than the last retro, any row contradicted by the newest eval. Evidence: the stale items above.
- Store verbatim quotes with the comment's own timestamp and strip home paths before posting. Evidence: next section.

## Proposed actions

1. **Maintainer status and asks go out on a clock, in one shape** | the maintainer asked for status 19 times in 7 days and spent 46 min and 7 messages to get a stop on 12-09; the 12-11 ask list needed a second round to become doable | he asks fewer than 5 status questions the next sprint (count the quotes on #76), and every ask in the next sprint carries a command and a default | S
2. **Docs, spec and prompt PRs to `main` merge at the bar without his word** | #440 and #446 sat 20 to 22 h "ready, pinged" and merged the second he complained; the #76 "Facts" block already gives docs and specs to the controller, only the bar's main-refusal blocks it | median ready-to-merge for non-code PRs to main under 1 h; no "what are you waiting for" in #76 | M
3. **A #76 freshness check in `track.py --audit` (or the retro gate #330)** | R3 row, vision table and Local state contradict the repo and the run report; a fresh session following it is told run 3 stopped at task 4 and given four worktrees that do not exist | `--audit` fails on a #76 body that names a missing path or a date older than the last ledger retro; a cold session resumes with no corrections | M

## Not on the record

- The 12-09 quotes carry a stated time later than the comment's own timestamp (for example "10:22Z" in a comment posted at 09:42Z), so the log's times are the controller's guesses, not evidence (#76 comment 7546869835 posted 09:42:21Z, quote stamped 10:22Z; inputs section 3).
- Two verbatim quotes put a local home path on the public #76 (12-09 12:29Z, 12-11 11:23Z). The text was edited to `~/` on 12-11, but GitHub's edit history keeps the original.
- `mergedBy` is the maintainer's account on all 14 PRs to `main`, controller-driven merges included (`gh pr view N --json mergedBy`), so no one can tell from GitHub which merges he did himself and which ran on his word. #76 comments are the only trace.
- The #545 story PR was open 51 min (11:24Z to 12:16Z) before he merged it, and the #76 log holds no controller line to him in that window; whether it was told in chat is not recoverable.
