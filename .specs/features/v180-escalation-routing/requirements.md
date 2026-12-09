# v180 Escalation routing and release by rung — Requirements

Status: In progress 2026-12-09 (tasks 1 to 5 done on the story branch; story PR #437 goes to the maintainer; Q1 to Q3 built as recommended)
Tracker: #369 (next story 3 of the operating model, design §8), part of #343. Story branch
`story/escalation-routing/integration`: task PRs merge into it at the bar, and the maintainer merges the final PR to `main`.
Size M: 5 tasks and the story PR. The code tasks touch `orchestrator/*` (guarded), so they are delivered by hand.

## Why

Verified on `main` at `0cb7f23`:

- **Every halt stops for a human.** `orchestrator/escalate.py#escalate` writes `escalation.md`, then posts a labelled
  bot issue (or labels the draft PR) through `Escalate.publish`. Only a listed maintainer can clear that label so the
  next run starts again (`orchestrator/resume.py#quiet_rows` rows 14 and 14a, `Resume.human`). The rung is only text:
  `orchestrator/escalation.py#rung` maps each kind to a rung (v150 task 8), and the brief prints
  `- rung: build manager (until the seat exists: the session acting in it)`.
- **The ladder exists on paper only.** `kit/playbooks/escalate.md` and the three manager cards say "Seat today:
  empty". The decision-rights table in `kit/roles/README.md` gives a station manager the two-way doors inside the
  approved design. Only a split board, a goal change, a reserved item, a tripwire and a `guarded-task` reach the maintainer.
- **Run 2's step-in log** (`docs/evals/2026-12-04-specter-r3-run2.md`, "Session step-ins"): the session stepped in
  three times. It acted as Board twice, both times clearing a `specter:escalated` hold left by run 1 so a task could
  run. It acted as Build manager once, on #10 (gates red after the cap). The Board step-ins were releases of holds that
  a decision had already settled. Once a manager's decision ends in a release, its halt leaves no hold behind. The
  Board seat itself is next story 7 ("the on-demand board"), so in this story a Board-rung item still waits for the
  session acting in that seat. Rollout step 3 orders seats most-used first; the managers come first because the
  maintainer picked #369 next on 2026-12-07 (#76).

## User story

As the maintainer, I want a halt that a station manager can settle to be decided by that manager's seat and released
without me, so that I see only the halts my rung owns (a split board, a goal change, a reserved item, a tripwire, a
`guarded-task`), each with context and up to 3 proposals.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V180-01] | The journal's `escalated` line SHALL carry the halt's `kind` and its `rung`. | G6 o22: a gates halt journals `kind: gates` and `rung: build manager`; a tripwire journals `rung: maintainer`. Red on the base. |
| [REQ-V180-02] | A halt SHALL dispatch its manager's seat once when all of these hold: its rung is a manager rung (build, inspection or operations manager); the platform is configured and the run has claimed its task; the worktrees are set up; nothing was pushed in this run. The seat runs on the deep runner chosen in Q1, with its card as the brief and the escalation brief, the spec and the task line as input. The dispatch is outside `max_dispatches`, is costed, is journaled with the seat stem as its role, and the box mounts only the base (read-only) and its outbox. Any other halt SHALL NOT dispatch a manager. | G6 o22, proved by the journal's dispatch lines (`disp build-manager`, not a fake marker: under Q1 (a) planner-fix shares the runner): a gates halt journals exactly one `build-manager` dispatch with its cost, also when `max_dispatches` is spent. A `decision` halt, a tripwire, a `guarded-task`, a halt before the claim, and a run without a platform config each journal no `build-manager` dispatch. |
| [REQ-V180-03] | The orchestrator SHALL parse the manager's report strictly. It needs exactly one `## Call` whose word is `release`, `board` or `maintainer`, and a `## Decision record` with every field of the escalate playbook's template except `Decided by`, which the orchestrator writes. A `release` needs `Door: two-way` and a quoted record that is neither withheld nor masked ([REQ-V180-04]). A `maintainer` call needs `Reason: goal change` or `Reason: reserved item`, 1 to 3 numbered proposals and a `Recommendation:`. Any other report is invalid. An invalid report leaves the item held at its own rung and adds a fixed note, with no agent words in it. | G6 o22: the parser accepts the three valid shapes and rejects a missing field, a one-way release, an unknown word, two Call sections, 4 proposals, an unlisted reason and a release whose record has a flagged line. A run whose fake manager writes an invalid report posts the labelled item at `build manager` with the fixed note. |
| [REQ-V180-04] | The record that gets posted SHALL be quoted from the manager's report through `escalation.section`: masked, capped, fenced and marked unverified. Only the parsed tokens (call word, door, reason, proposal count) SHALL decide what happens next. | G6 o22: a planted injection line in the record and in the gate output shows as the mask in the post and in `escalation.md`; a release whose record is masked or withheld is invalid and held at its own rung. |
| [REQ-V180-05] | If the manager's dispatch fails (timeout, exit, no report (a runner that exits 0 and answers with a non-empty final result but writes no file is not one: its result becomes the report, journaled `report_from_result`, #458), network, STOP, or any other exception inside the consult), the escalation SHALL stay held at its own rung. If it trips a containment check (a change in the base, the task worktree or the sandbox), the escalation SHALL stay held at rung `maintainer`. The original escalation is never lost: `escalation.md` and the `escalated` line exist before the dispatch starts. | G6 o22: a fake manager without a report and without a result text, and a non-`Halt` exception inside the consult, each journal `manager_failed` and the labelled item says `build manager`; a fake manager that writes into the task worktree journals a tripwire and the item says `maintainer`. G6 o5 (amended by #458, 2026-12-09): a fake that answers without writing a file continues and journals `report_from_result`; one with an empty result still halts "without a report". |
| [REQ-V180-06] | On a valid `release`, the orchestrator SHALL post the escalation (without its Paths section) and the decision record as one bot comment on the plan issue, with no `specter:escalated` label and no new issue. After that it SHALL set the plan row to `released by <rung> (<category>)` and journal `released`, then a `reset` with row `release`. The next run of the task SHALL start fresh with no maintainer action. If the post fails, nothing is released: the escalation is posted held, as today. | G6 o23: the release run exits 1 and prints `released by build manager`. The fake gh holds one plan-issue comment with the escalation marker and the record; `gh.log` holds no `issue create` and no `--add-label`. The rerun journals `reconciled` row 15 (fresh) with nothing seeded. With the release comment's POST failing (`gh.failpost`, scoped to `obj=escalation` bodies), no `released` line is written and the rerun holds. |
| [REQ-V180-07] | A task SHALL be released by a manager at most once since its last `reset` whose row is not `release`. A later manager-rung halt of that task SHALL go to the Board rung without a dispatch. | G6 o23, the real chain: the second gates halt after a release journals no `build-manager` dispatch and `manager_skipped` with reason `released once`, and posts the labelled item at `board`. With a maintainer `unlabeled` event seeded on that item, the rerun journals row 14 (resume records it on the run, since `history` skips the current journal) and its halt dispatches the seat again. |
| [REQ-V180-08] | A valid `board` or `maintainer` call SHALL post the escalation held (labelled, as today) at that rung. The brief's rung line names the new rung, and the post quotes the manager's record. For `maintainer` it also quotes the manager's "Escalation to the maintainer" section: context, what was considered, up to 3 proposals and a recommendation. | G6 o23: a `board` call posts `- rung: board (until the seat exists: the session acting in it)` and the rerun holds at resume row 2. A `maintainer` call posts `- rung: maintainer` with the proposals section. |
| [REQ-V180-09] | `tripwire` and `guarded-task` SHALL still hard-stop: no manager dispatch, a labelled item at rung `maintainer`, and a rerun that holds until a listed maintainer clears it. Resume's maintainer-only rules (rows 2, 8, 8a, 14, 14a) SHALL stay unchanged. | G6 o23: a planted guarded path (tripwire) and a task whose Touches name a guarded path (`guarded-task`) each post a labelled item with no `build-manager` dispatch line, and each rerun journals row 2. G6 o17 passes unedited. |
| [REQ-V180-10] | The factory board SHALL leave a released run out of "Waiting on you". | G6 board section: a journal with `escalated` then `released` counts 0 escalations waiting; one with `escalated` alone counts 1. |
| [REQ-V180-11] | The orchestrator README, the escalate playbook, the three manager cards, the roster's "Seat today" column and the org chart SHALL say what the code now does: which halts a seat answers in a specter-run, and that the session still acts in that seat everywhere else. | G4 green (`org_check.py`, the README check); `git grep -n "Routing by rung is a next story" -- ':!.specs'` finds nothing (this spec quotes it). |
| [REQ-V180-12] | A live run SHALL show one manager-rung halt answered and released by the real seat with no maintainer action, and a fresh `guarded-task` fixture that still hard-stops with no manager dispatch. Both are recorded with their journals and GitHub links. A non-release answer does not satisfy this: step 1 runs again on a fresh fixture task. | The eval note under `docs/evals/` and its comment on #369. |
| [REQ-V180-13] | Behaviour outside these changes is unchanged. | G1 to G4 and G6 green; existing G6 cases pass unedited, except where a task names the case. |

## Out of scope

- The on-demand Board in code (next story 7). A `board` call parks the item for the session acting as Board, as today.
- Integration-branch publishing (#368), the inspector runner split (#370), the organizer (#331), sub-issues (#339).
- Rerunning a released task. The driver (today the session, later the organizer) starts the next run; exit codes stay
  0, 1, 2 and 3.
- Routing a halt raised before the claim or before the worktrees are set up (resume rows, preflight, a failed claim),
  or after a push (a draft PR's stop), and every offline run. These keep today's behaviour.
- A manager that acts: fixing infrastructure, editing the spec or the code. A seat decides; it never writes outside its outbox.
- Releasing a Board-rung or maintainer-rung item through the bot. Resume's maintainer-only release stays as it is.
- Installed projects: they get the updated cards and playbook text only. The routing lives in specter-run.
