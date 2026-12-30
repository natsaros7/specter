# v520 Build manager: the seat's answer reaches the builder, the batch's holds name it, the retro hears from it — Requirements

Status: Done 2026-12-29 (task PRs #937, #939 and #941 to main; Q1 a, Q2 b, Q3 a and Q4 a: the coordinator's picks, not the maintainer's words, #597; see
design.md Decisions)
Tracker: #597 seat 3 (fill the org chart's seats), #332 (parallel builders); part of #343, milestone 0.15.0.
Related, not folded in: #894 (a box account that asks before a `.sh` edit), the pilot repository's first batch run (#332).
Size S to M: most of the seat's bar already runs in code (design.md "Done already"). Three small changes in
`orchestrator/*` and the seat's docs. Tasks 1 and 2 touch `orchestrator/*` (guarded): delivered by hand. Task PRs go to
`main` one by one through the bar, as specter builds now (no story branch).

## Why

The bar on #597 for this seat is: "Splits a wave into disjoint-file batches, picks the tier, retries once then escalates,
handles shell anchors". Most of it is in code, as scripts that decide without the seat:

- **Batches.** `orchestrator/batch.py#form` picks ready tasks whose Touches do not overlap, at most `max_agents`
  (`orchestrator/config.py#load_config` keeps it from 1 to 3); `orchestrator/batch_run.py#batch_of` cuts the batch to the
  Docker VM's memory and `orchestrator/batch_run.py#run_batch` runs one child per member (v090 task 14, v490).
- **Retry once, then escalate.** `orchestrator/task.py#to_green` runs the rounds of `orchestrator/dispatch.py#ROUNDS`
  (Builder, Builder, Planner) and halts `gates` after the cap, or `gates-repeat` when two red rounds fail the same way;
  `orchestrator/escalation.py#KINDS` sends both to the build manager, and `orchestrator/route.py#consult` dispatches the
  seat once (v180). A task's `decision` halt starts there too (`orchestrator/route.py#own`, v480).
- **The tier.** Fixed by role: the Builder on `runners.builder`, the deep fix round on `runners.planner`, a seat on a
  deep model (`orchestrator/route.py#tier_error`); a planned trust-layer task halts `guarded-task` and is built by hand.

What is left is where the seat's work does not reach the line:

- **A seat's release reaches nobody.** The seat's job is "answering a question the design already answers"
  (`kit/roles/build-manager.md`, Owns). Its `release` posts the record on the plan issue and the next run "starts fresh"
  (`orchestrator/route.py#release`, its note `NOTE_RELEASED`). No prompt of the rerun holds the answer, so the builder
  meets the same question again. v480 fixed this for the Board's call only (`orchestrator/meeting.py#carry`), and kept a
  seat's release unchanged (v480's requirement "Everything else stays as it is").
- **The batch's own stop names the wrong rung.** v490's order gate holds a PR whose merge onto a moved tip conflicts or
  is red, and its comment says `rung: board` (`orchestrator/task_loop.py#order_gate`, through `escalation.rung("decision")`).
  Rerunning a task on the new tip is a two-way door inside the approved design: the build manager's call by the
  decision rights (`kit/roles/README.md`), as a task's `decision` halt already is since v480.
- **The retro never hears which task was under-specified.** The card owns "Flagging a task that needed the deep fix
  round as under-specified, for the retro", and the Builder's card says "the retro records it as under-specified"
  (`kit/roles/builder.md`). The story's retro input counts fix rounds per task, not which one reached the Planner's
  round (`orchestrator/story_pr.py#retro_input`).

What waits for a live batch: in the factory's first real project (8 task runs, 12-21 to 12-24) no manager seat was ever
consulted (#597, re-read of 12-27), and no batch has run on a real repository yet (v490's Out of scope). Whether the
order gate's hold should retry by itself, and whether a task needs its own tier, is left to that run (design.md
Decisions Q1 and Q4).

## Requirements

Terms: a **seat's release** is a valid `release` call of the build manager's seat in a task run
(`orchestrator/route.py#parse_call`); its **record** is the quoted decision record that the release posts; a task has a
**live seat release** when its last reset row in the earlier runs' journals is `release` and this run wrote no reset of
its own, the check `orchestrator/route.py#released_once` makes.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V520-01] | **A seat's release reaches the rerun** (design.md Q2). When the build manager's seat releases a task, the factory SHALL write the record (the quoted decision lines and their `Decided by` line, without the brief's heading or outbox pointer) to `release-call.md` in the run's kept work dir before the comment, and the `reset` row `release` SHALL carry the run id and the file's sha256. A run of that task with a live seat release SHALL read that file after the claim and before any dispatch, check the digest, and give the record inline, fenced and labelled as the build manager's release, to the builder, planner-fix, pass-list and inspector prompts (the existing `{board_call}` field); a missing file or a mismatch SHALL halt that run before any dispatch (kind `tripwire`), held at the maintainer. A `release` row with no sha256 (written before this change, or by the inspection or operations seat) SHALL carry nothing, as today. A halt in a run that carried a seat's release SHALL keep today's bound: to the Board with no seat (`NOTE_ONCE`), not to the maintainer. The seat prompt (one template for all three seats) SHALL say that after the build manager's release the rerun's agents get its record, and that the other seats' reruns start fresh; the build manager's release SHALL post its own note and `escalate.py` SHALL print that the next run gets its record, while an inspection or operations seat's release keeps `NOTE_RELEASED` and "the next run starts fresh"; the inspector's template SHALL say that a carried release of the build manager, like the Board's call, settles only the two-way door it names inside the spec and cannot lower the bar. | `orchestrator/tests/release_test.py` (split from `meeting_test.py`, which has no room under its 400 lines; o22 runs it): a build seat's release writes `release-call.md` and the reset row with run and digest; the next run carries the record and `orchestrator/tests/dispatch_test.py`'s builder, planner-fix, pass-list and inspector prompts hold it under the build manager's label; an edited file halts the next run before any dispatch as a tripwire; a release row with no digest carries nothing and halts nothing; an inspection seat's release writes no file, carries nothing, still posts `NOTE_RELEASED` and has `escalate.py` print "the next run starts fresh"; the inspector template's bar line names the build manager's carried release; o23g in `orchestrator/tests/sections/escalate.sh` reads the new release line; a halt after a carried release goes to the Board with no seat dispatch; a maintainer reset in this run or a newer one in an earlier run carries nothing; a carried Board call still sends a halt to the maintainer. |
| [REQ-V520-02] | **The order gate's hold names the build manager** (design.md Q1). The escalation comment `orchestrator/task_loop.py#order_gate` writes on a conflict or a red merge SHALL say `rung: build manager` with the seat suffix the escalation brief uses for a rung with no seat in this path, and the holds comment SHALL list it at that rung. Its To do line, the label and the rerun after a person closes the PR and deletes its branch are unchanged; the close and the delete count as a reset only from a listed maintainer's login (`orchestrator/resume.py#closed_gone`), which the session acting in the seat uses. | `orchestrator/tests/order_gate_test.py`: a conflict and a red merge each post a comment whose rung line is the build manager's; `hold_line` reads `build manager` from it; no `rung: board` line is written. |
| [REQ-V520-03] | **The retro hears which task was under-specified.** The story's retro input SHALL list, under its table, every task whose runs dispatched the Planner's fix round (a `dispatch` event with role `planner` in a task run's journal), as `- under-specified (needed the Planner's fix round): tasks <n>, ...`, or `none`. It decides nothing, as the rest of the comment. | A test of `orchestrator/story_pr.py#retro_input` with fake journals: a task with a planner dispatch is listed, a task with two builder rounds only is not, a seat's or a Board lens's dispatch on `runners.planner` is not, and no such task prints `none`. |
| [REQ-V520-04] | **The seat is filled on paper too, and the proof names what waits.** The roster's Seat today and `kit/roles/build-manager.md`'s seat line SHALL say what runs in code (batches, the fix-round cap, routed halts, a release that reaches the rerun) and what a session still does by hand. `kit/playbooks/parallel.md` and `kit/playbooks/next-task.md` SHALL stop saying the seat has no code, and name the code that runs their factory part. `kit/playbooks/escalate.md`'s "Until the code lands", `orchestrator/README.md`, the org chart (regenerated from the roster), `docs/guardrails.md`'s prompt row (it names carried records) and CHANGELOG SHALL say what this spec built. The card's shell line SHALL be marked as the coordinator's reading of the bar, open to the maintainer's correction (design.md Q3). The CHANGELOG entry SHALL name what waits for the first live batch (design.md Rollout). No config key is added, so `docs/factory-config.md` is unchanged. | `sh tests/gates.sh --only G4` exits 0; `! grep -q "routed halts only" kit/roles/README.md kit/roles/build-manager.md` exits 0; `grep -q "open to the maintainer's correction" kit/roles/build-manager.md` exits 0; G6 green with every test above in its section. |
| [REQ-V520-05] | **Everything else stays as it is.** No new dependency, no config key; orchestrator files stay within 400 lines; the bar, the trust check, the gate container, batch formation, the order gate's merge and gate, the Board's meeting, and a seat's `board` and `maintainer` calls are reused, not changed; the Board's carry and second-halt rule act on a Board call as before (task 1 extends them for a seat's release). | `git diff --stat <merge>^1 <merge> -- kit/scripts/ orchestrator/build.py orchestrator/gatebox.py orchestrator/batch.py orchestrator/batch_run.py` is empty at each task's merge; the full gates exit 0 at every task head, run through `gates.py --head`. |

## Out of scope

- **The order gate retrying by itself.** Closing the PR and deleting its branch is a human-only signal today: resume
  takes a closed, deleted PR as a reset only when a listed maintainer did both (`orchestrator/resume.py#closed_gone`).
  A bot retry changes that trust rule (design.md Q1, option b). It waits for a live batch to show how often the hold
  happens.
- **A tier picked per task.** Every task starts on the Builder's model (design.md Q4). REQ-V520-03's list is the evidence
  that would justify one.
- **Shell anchors.** The bar's term is not defined for this seat (v240's design defines ANCHOR blocks for its own task);
  the closest match is the session-era practice of builders writing shell edits as exact blocks that the dispatching
  session pastes (design.md Q3). The card states that reading as the coordinator's, open to the maintainer's correction.
  The factory's side is #894.
- **Releases of the inspection and operations seats.** They keep "the next run starts fresh" (design.md Q2).
- **A release carried across machines.** As for the Board's call, the record is read from the local work dir; a run on
  another machine finds no file and halts to the maintainer.
- **A live batch on a real repository.** It is #332's follow-up on the pilot repository; the factory does not run on
  specter.
