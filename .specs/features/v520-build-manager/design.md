# v520 Build manager — Design

The build manager's bar on #597 is mostly met by scripts that already run: batch formation, the memory cut, the fix-round
cap with its early stop, and the routing of a red task to the seat. This spec does not rebuild them. It closes the three
places where the seat's work does not reach the line: its release reaches the rerun's agents, the batch's order-gate hold
names the seat's rung, and the story's retro input lists the tasks that needed the deep fix round.

Trust: tasks 1 and 2 change `orchestrator/*`, which is guarded: built by hand on deep, reviewed deep and adversarially.
Task 1 hands agent text (the seat's record) to the next run's prompts, so it reuses the Board's carry and its digest
check unchanged in shape. Task 3 edits `kit/playbooks/parallel.md`, a trust-layer file by its own last section: built by
hand on deep, reviewed deep, recorded by the Board, named first under "Where to look".

## Done already (cited, not re-specified)

| Bar item or Owns line | What runs | Where |
|---|---|---|
| Splits a wave into disjoint-file batches | Ready tasks in number order whose Touches do not overlap, at most `max_agents`; a task with no path list runs alone | `orchestrator/batch.py#form` (v090 task 14) |
| At most 3 builders per feature team | `max_agents` must be 1 to 3 | `orchestrator/config.py#load_config` |
| A batch the machine can hold | The batch cut to `docker info`'s memory, journaled `batch_cut` | `orchestrator/batch_run.py#fit`, `orchestrator/batch_run.py#batch_of` |
| Assigning each ready task to a builder | One child per member on its own clone at the tip, every exit collected | `orchestrator/batch_run.py#run_batch`, `orchestrator/task_loop.py#run_tasks` (v490) |
| Retries once, then escalates | Builder, Builder retry, Planner fix round; a second red round that fails the same way halts `gates-repeat` before the Planner's round | `orchestrator/dispatch.py#ROUNDS`, `orchestrator/task.py#to_green` |
| A task at the fix-round cap comes to the seat | `gates`, `gates-repeat`, `gate-limit` and `budget-build` start at the build manager | `orchestrator/escalation.py#KINDS` |
| The seat decides, or convenes the Board | One deep dispatch; `release`, `board` (with a question, the five lenses) or `maintainer` | `orchestrator/route.py#consult`, `orchestrator/route.py#route`, `orchestrator/meeting.py#convene` (v180, v480) |
| Unblocking a builder's `decision` | A task's `decision` halt starts at the build manager unless its cause is environment, impossible task or factory defect | `orchestrator/route.py#own` (v480) |
| Picks the tier | By role: the Builder on `runners.builder`, round 2 on `runners.planner`, the seat on a deep model; a planned trust-layer task halts `guarded-task` | `orchestrator/dispatch.py#ROUNDS`, `orchestrator/route.py#tier_error`, `orchestrator/escalation.py#KINDS` |
| The merge order of a batch | Each PR's merge onto a moved tip is gated before the bar | `orchestrator/task_loop.py#bar_merge`, `orchestrator/task_loop.py#order_gate` (v490) |

Missing, and specced here: the release's reach ([REQ-V520-01]), the order gate's rung ([REQ-V520-02]), the
under-specified flag ([REQ-V520-03]). Decided by the coordinator, open to reopening: shell anchors (Q3 a) and a tier picked per task (Q4 a).

## Depends on (by name, not re-specified)

- v180 routing: `orchestrator/route.py` (`parse_call`, `release`, `released_once`), the seat prompt
  `orchestrator/prompts/manager.md`.
- v480: `orchestrator/meeting.py` (`board_release`, `carry`, `second_halt`, `CALL_FILE`), the `{board_call}` field of
  the four task prompts filled by `orchestrator/dispatch.py#Dispatch`, and `orchestrator/resume.py#history`, which
  returns the last reset line with its run and sha256.
- v490: `orchestrator/task_loop.py#order_gate` and `orchestrator/task_loop.py#hold_line`.

## Approach

### A seat's release reaches the rerun ([REQ-V520-01])

**The release.** `route.Route.release` posts a seat's release today with the reset row `{"row": "release"}`. For the
build manager's seat (Q2), it first writes the record: only the quoted decision lines and their `Decided by` line, as `board_release` writes the
Board's record (not the brief's heading or its outbox pointer, a path the rerun's box cannot see), to `release-call.md`
in the run's kept work dir, and the reset row becomes `{"row": "release", "run": <run id>, "sha256": <digest>}`. A file
that cannot be written fails the release closed, as `meeting.Meeting.board_release` does: the caller posts the item
held. `released_once` reads only the row, so the once-per-task bound is unchanged.

**The rerun.** `meeting.Meeting.carry` reads a live Board release today. It also reads a live seat release: the reset line
`released_once` checks, when it holds a sha256. The same checks apply (a run id of word characters, the file's digest
against the row); the text goes into `board_call` under its own label, "The build manager's release on this task (run
<id>, its digest checked; a seat wrote it, unverified)", and the journal gets `release_carried`. A missing file or a
mismatch halts as a tripwire before any dispatch, held at the maintainer. A `release` row without a sha256 (written before this
change, or by the inspection or operations seat, Q2) carries nothing and halts nothing.
A Board call and a seat release are never live together: `orchestrator/resume.py#history` keeps one last reset line.

**The second halt.** `meeting.Meeting.second_halt` sends a halt to the maintainer when the run carried the Board's call.
It must read which carry it was, not only that the prompt field is set: after a seat's release the bound stays
`route.Route.route`'s, the Board with no seat (`NOTE_ONCE`).

**The words.** They are shared by the three task seats, so each change is the build manager's only (Q2 b).
`orchestrator/prompts/manager.md` is one template for all three seats: its `release` line says that when the seat is the
build manager, the rerun's builder, fix, pass-list and inspector agents get its record, so it writes the answer for them,
and that other seats' reruns start fresh; a story stage's release reruns the stage as before. The build manager's release
posts its own note, `route.py`'s `NOTE_CARRIED` (the next run gets its record), and `escalate.py`'s release line says the
same when the release wrote the record; an inspection or operations seat's release keeps `NOTE_RELEASED` and "the next
run starts fresh". `orchestrator/prompts/inspector.md` says a carried release, like the Board's call, settles only the
two-way door it names inside the spec and cannot lower the bar; it is the one prompt that judges the bar, so the pass-list
prompt gets the record with no bar line of its own.

### The order gate's hold names the build manager ([REQ-V520-02])

`order_gate` ends its escalation text with `escalation.RUNG.format(escalation.rung("decision"), "")`, which reads
`board`. It becomes `escalation.RUNG.format(escalation.BUILD, escalation.SEAT)`: no seat is dispatched from the
organizer's loop, so the suffix says the session acting in the seat does it. `hold_line` already reads a
`<word> manager` rung. Nothing else in the hold changes (Q1): a person still closes the PR and deletes its branch from a
listed maintainer's login, the only close `orchestrator/resume.py#closed_gone` takes as a reset.

### The retro hears which task was under-specified ([REQ-V520-03])

`story_pr.StoryPR.retro_input` already groups each task's run journals. A task is under-specified when one of its runs
journaled a `dispatch` event with role `planner`: `orchestrator/core.py#run_role` writes the role it is given, and only
the third round of `ROUNDS` dispatches that role in a task run (a seat journals its seat's name, a Board lens `board`).
One line under the table lists those tasks, or `none`. That line is the card's flag; it credits the builder, as the
card says, and it is the evidence Q4 waits for.

### Everything else stays ([REQ-V520-05])

No new dependency and no config key. Batch formation, the memory cut, the order gate's merge and gate, the Board's
meeting, a seat's `board` and `maintainer` calls, the bar, the trust check and the gate container are reused as they
are. The Board's carry and second-halt rule act on a Board call as before; task 1 only adds the seat's release to them.
`meeting.py` (167 lines) and `route.py` (217) stay well within the 400-line budget.

## Files each task touches

- Task 1: `orchestrator/route.py` (`release`, `NOTE_CARRIED`), `orchestrator/meeting.py` (`carry`, `second_halt`, the
  label), `orchestrator/escalate.py` (the release line), `orchestrator/prompts/manager.md`,
  `orchestrator/prompts/inspector.md`, `orchestrator/tests/meeting_test.py`, `orchestrator/tests/dispatch_test.py`,
  `orchestrator/tests/sections/escalate.sh` (o22 runs release_test.py; o23a's and o23g's release lines),
  `orchestrator/tests/release_test.py`, `orchestrator/README.md` (the `release` bullet).
- Task 2: `orchestrator/task_loop.py` (`order_gate`), `orchestrator/story_pr.py` (`retro_input`),
  `orchestrator/tests/order_gate_test.py`, `orchestrator/tests/inspection_test.py` (a retro input case; o15 already runs
  the file), `orchestrator/README.md` (the order gate and the retro input).
- Task 3: `kit/roles/README.md`, `kit/roles/build-manager.md`, `kit/playbooks/parallel.md`, `kit/playbooks/next-task.md`,
  `kit/playbooks/escalate.md`, `docs/design/docs_diagrams.py`'s outputs (`docs/img/org-chart.svg`, `kit/docs/org-chart.html`),
  `docs/design/src/factory-operating-model.html` and `docs/design/factory-operating-model.html`, `docs/overview/deck/specter-overview.html` (one
  sentence), `docs/guardrails.md` (the prompt row names carried records), `CHANGELOG.md`.

## What each step costs and saves

| Step | Costs | Saves |
|---|---|---|
| The release carried | One file write and one digest check per released task; about 30 lines | A rerun that meets the seat's answered question again, three rounds and a second halt later |
| The order gate's rung | One line | A batch hold that sends the maintainer to the Board for a two-way door |
| The under-specified flag | One line of the retro input, read from journals already read | The card's flag done by hand from journals, or not at all |

## Decisions

### Q1 Who acts on the order gate's hold?
- a: A person or the session acting in the seat, as today; the comment names the build manager — one line; no trust change; a batch hold waits for someone to close the PR and delete its branch.
- b: The bot closes the PR and deletes its branch once per task, and a new resume row accepts that close when the journal holds the order gate's hold; a second hold waits for a person — the bar's "retries once then escalates" for batches; changes resume's human-only rule (`orchestrator/resume.py#closed_gone`), so a trust-layer change the Board records and the maintainer merges; about 60 lines and a resume test.
- c: The organizer dispatches the build manager's seat on the hold, whose release does what b does — the seat decides each retry; b's trust change plus a seat path for a task PR held by the organizer, the most code.
- recommended: a
- discussion: b once the first live batch shows order-gate holds; the maintainer's call, since b and c change the trust layer
- decided: a 2026-12-29 coordinator (its pick, not the maintainer's words, #597); the trust layer stays as it is; b and c change resume's human-only rule, the maintainer's call, and nobody asked for it

### Q2 Whose releases are carried into the rerun?
- a: Every task seat's (build, inspection, operations) — one rule, no condition; an inspection seat's release on a disputed blocker would reach the inspector, a trust question v270's seat never weighed.
- b: The build manager's only — the seat this spec fills; one condition; the other two seats keep "the next run starts fresh" until their own need shows.
- recommended: b
- decided: b 2026-12-29 coordinator (its pick, not the maintainer's words, #597); an inspection seat's release reaching the inspector is unweighed trust. The inspector and pass list get the build manager's record so they judge the rerun against its answer; the inspector's line keeps the bar (REQ-V520-01)

### Q3 What does "handles shell anchors" mean, and does the seat own it?
- a: The session-era practice: builders who cannot write `*.sh` write exact blocks (old line, new line, why), and the dispatching session pastes them (v240 task 4's ANCHOR blocks; "Shell is the controller's" in v255 to v480). The card says a session acting in the seat pastes them; in the factory no code handles a shell block (a writer that asks for a decision halts as a `decision` at the build manager's seat; `box-path` covers only `workspace.py#BOX_REFUSES`), and the box side stays with #894 — no code here; the factory keeps no shell path of its own.
- b: The orchestrator applies a builder's exact block outside the box, then gates and review run as usual — the factory builds shell tasks; it writes past the box account's managed ask rule, which the maintainer chose to honour (#894, cause known since #307): only the maintainer can pick it.
- c: Ask the maintainer what the bar meant before any spec of it — no guess in the card; the seat's docs say nothing about shell until then.
- recommended: a
- decided: a 2026-12-29 coordinator (its pick, not the maintainer's words, #597); the card marks it as the coordinator's reading, open to the maintainer's correction; the factory side stays with #894; the coordinator tells the maintainer so he can override

### Q4 Does the seat pick a tier per task?
- a: No: the ladder stays fixed by role, and REQ-V520-03's list collects the evidence; reopen when a story's retro lists most of its tasks as needing the Planner's round — no code; a hard task still spends two light rounds before the deep one.
- b: A `tier: deep` mark on a task line, written by the spec station, starts that task's build on `runners.planner` — the bar's words; changes the task grammar, the spec prompt and the build round; every marked task pays deep rates from round 0.
- recommended: a
- decided: a 2026-12-29 coordinator (its pick, not the maintainer's words, #597); the retro list (REQ-V520-03) is the evidence for reopening it

## Choices made here

| Choice | Why |
|---|---|
| Reuse the Board's carry for the seat's release | One digest check and one prompt field; the record is agent text either way, quoted masked by `parse_call` |
| `release-call.md`, not the Board's `board-call.md` | The second-halt rule differs (Board for a seat's release, maintainer for the Board's call), so the run must know which it carried |
| A `release` row without a sha256 carries nothing | Rows journaled before this change must not halt a task as a tripwire |
| The flag read from `dispatch` events, not from the review round | A task can reach round 2 through a review blocker as well as a red gate; both mean the Planner's round ran |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Close the three gaps; leave the rest to the live batch** | The seat's answer reaches the builder; batch holds and retro say the seat's name | About 40 orchestrator lines, two prompt lines, docs | `release_carried` journal line; the record in the kept work dir; each task reverts alone | — |
| Do nothing | No cost | A release reruns blind; the seat stays "routed halts only" on paper | — | Seat 3 of #597 stays empty |
| Build the whole bar now (Q1 b, Q3 b, Q4 b) | Every word of the bar in code | A resume trust change, a shell path past the account's rule, a task grammar change, before any batch ran | More rows to debug in resume; three trust reviews | No real run has shown the need (#597, re-read of 12-27) |

**Fit:** milestone 0.15.0, seat 3 of #597, after #332 slice 2 (v490), as the 12-28 order on #597 says. Verdict: prio,
kept small until a live batch shows more.

**Reversibility and future look:** two-way doors. Reverting task 1 puts a release back to "starts fresh"; the files it
wrote are ignored. Q1 b and Q4 b stay open for the first live batch.

## Tests

- `orchestrator/tests/release_test.py` (task 1; `meeting_test.py` is at 318 of its 400 lines, the G1 budget
  `orchestrator/*.py: 400` covers tests), run from o22's line in `orchestrator/tests/sections/escalate.sh`: the seat
  release's file and digest row, the carry and its label, the digest refusal, a pre-change row, the maintainer reset in
  this run and an earlier one, the second halt to the Board after a carried release and to the maintainer after a carried
  Board call; an inspection seat's release writes no file, keeps `NOTE_RELEASED` and has `escalate.py` print "starts
  fresh"; the inspector template's bar line names the build manager's carried release. `meeting_test.py` changes one
  case: a release row with no digest carries nothing.
- `orchestrator/tests/dispatch_test.py` (task 1): the four task prompts hold the carried release.
- `orchestrator/tests/order_gate_test.py` (task 2): the rung line of a conflict and of a red merge; `hold_line` reads it.
- `orchestrator/tests/inspection_test.py` (task 2): `retro_input` with fake journals, each case of [REQ-V520-03].
- No new shell case. One existing case changes: o23g's grep of the release line in
  `orchestrator/tests/sections/escalate.sh` (task 1).

## Rollout / rollback

Projects get the card, the roster row and the three playbooks' wording on upgrade. Specter's factory gets the carried
release and the order gate's rung on the next release. No config key. No installer change. Rollback: revert the task's
PR. What waits for the first live batch on the pilot repository: whether order-gate holds come often enough for Q1 b,
whether the shared Maven volume or the memory cut costs fix rounds (the two `shortcut:` notes in
`orchestrator/batch_run.py#run_batch`), and whether the under-specified list argues for Q4 b.

## Proof ([REQ-V520-04])

G6 with fakes, as v480's factory path: no factory runs on specter, and a seat's release on a real task cannot be
planted. The final PR quotes one carried record from `meeting_test.py`'s fixture as the builder's prompt shows it.

## Spec and doc impact ([REQ-V520-04])

`kit/roles/README.md` (Seat today), `kit/roles/build-manager.md` (seat line; shell blocks per Q3),
`kit/playbooks/parallel.md` and `kit/playbooks/next-task.md` (the "Until the code for that seat lands" line),
`kit/playbooks/escalate.md` (Until the code lands: a release's record reaches the rerun), `orchestrator/README.md`,
`orchestrator/prompts/manager.md`, `orchestrator/prompts/inspector.md`, the org chart (regenerated from the roster), `docs/guardrails.md`, the operating
model page, the overview deck's seat sentence, `CHANGELOG.md`.
