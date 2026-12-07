# v180 Escalation routing and release by rung — Requirements

Status: Proposed 2026-12-07 (spec for the maintainer's review; open questions Q1 to Q3 at the end of design.md)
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
  session acting in that seat.

## User story

As the maintainer, I want a halt that a station manager can settle to be decided by that manager's seat and released
without me, so that I see only the halts my rung owns (a split board, a goal change, a reserved item, a tripwire, a
`guarded-task`), each with context and up to 3 proposals.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V180-01] | The journal's `escalated` line SHALL carry the halt's `kind` and its `rung`. | G6 o22: a gates halt journals `kind: gates` and `rung: build manager`; a tripwire journals `rung: maintainer`. Red on the base. |
| [REQ-V180-02] | A halt SHALL dispatch its manager's seat once when all of these hold: its rung is a manager rung (build, inspection or operations manager); the platform is configured and the run has claimed its task; the worktrees are set up; nothing was pushed in this run. The seat runs on the deep runner chosen in Q1, with its card as the brief and the escalation brief as input. The dispatch is outside `max_dispatches`, is costed, and the box mounts only the base (read-only) and its outbox. Any other halt SHALL NOT dispatch a manager. | G6 o22: a gates halt dispatches `build-manager` once and journals it with its cost, also when `max_dispatches` is spent. A `decision` halt, a tripwire, a `guarded-task`, a halt before the claim and an offline run dispatch none: the fake manager's marker file is absent. |
| [REQ-V180-03] | The orchestrator SHALL parse the manager's report strictly. It needs exactly one `## Call` whose word is `release`, `board` or `maintainer`, and a `## Decision record` with every field of the escalate playbook's template except `Decided by`, which the orchestrator writes. A `release` needs `Door: two-way`. A `maintainer` call needs `Reason: goal change` or `Reason: reserved item`, 1 to 3 numbered proposals and a `Recommendation:`. Any other report is invalid. An invalid report leaves the item held at its own rung and adds a fixed note, with no agent words in it. | G6 o22: the parser accepts the three valid shapes and rejects a missing field, a one-way release, an unknown word, two Call sections, 4 proposals and an unlisted reason. A run whose fake manager writes an invalid report posts the labelled item at `build manager` with the fixed note. |
| [REQ-V180-04] | The record that gets posted SHALL be quoted from the manager's report through `escalation.section`: masked, capped, fenced and marked unverified. Only the parsed tokens (call word, door, reason, proposal count) SHALL decide what happens next. | G6 o22: a planted injection line in the record shows as the mask in the post and in `escalation.md`; a release still needs the parsed `Door: two-way`. |
| [REQ-V180-05] | If the manager's dispatch fails (timeout, exit, no report, network, STOP), the escalation SHALL stay held at its own rung. If it trips a containment check (a change in the base, the task worktree or the sandbox), the escalation SHALL stay held at rung `maintainer`. The original escalation is never lost: `escalation.md` and the `escalated` line exist before the dispatch starts. | G6 o22: a fake manager without a report journals `manager_failed` and the labelled item says `build manager`; a fake manager that writes into the task worktree journals a tripwire and the item says `maintainer`. |
| [REQ-V180-06] | On a valid `release`, the orchestrator SHALL post the escalation (without its Paths section) and the decision record as one bot comment on the plan issue, with no `specter:escalated` label and no new issue. After that it SHALL set the plan row to `released by <seat> (<category>)` and journal `released`, then a `reset` with row `release`. The next run of the task SHALL start fresh with no maintainer action. If the post fails, nothing is released: the escalation is posted held, as today. | G6 o23: the release run exits 1 and prints `released by build manager`. The fake gh holds one plan-issue comment with the escalation marker and the record, and no labelled item. The rerun journals `reconciled` row 15 (fresh), and the fake gh's events hold no maintainer action. With a failing comment post, no `released` line is written and the rerun holds. |
| [REQ-V180-07] | A task SHALL be released by a manager at most once since its last `reset` whose row is not `release`. A later manager-rung halt of that task SHALL go to the Board rung without a dispatch. | G6 o23: the second gates halt after a release dispatches no manager, journals `manager_skipped` with reason `released once`, and posts the labelled item at `board`. After a seeded maintainer reset (row 14), the next halt dispatches the manager again. |
| [REQ-V180-08] | A valid `board` or `maintainer` call SHALL post the escalation held (labelled, as today) at that rung. The brief's rung line names the new rung, and the post quotes the manager's record. For `maintainer` it also quotes the manager's "Escalation to the maintainer" section: context, what was considered, up to 3 proposals and a recommendation. | G6 o23: a `board` call posts `- rung: board (until the seat exists: the session acting in it)` and the rerun holds at resume row 2. A `maintainer` call posts `- rung: maintainer` with the proposals section. |
| [REQ-V180-09] | `tripwire` and `guarded-task` SHALL still hard-stop: no manager dispatch, a labelled item at rung `maintainer`, and a rerun that holds until a listed maintainer clears it. Resume's maintainer-only rules (rows 2, 8, 8a, 14, 14a) SHALL stay unchanged. | G6 o23: a planted guarded path (tripwire) and a task whose Touches name a guarded path (`guarded-task`) each post a labelled item with no manager dispatch, and each rerun journals row 2. G6 o17 passes unedited. |
| [REQ-V180-10] | The factory board SHALL leave a released run out of "Waiting on you". | G6 board section: a journal with `escalated` then `released` counts 0 escalations waiting; one with `escalated` alone counts 1. |
| [REQ-V180-11] | The orchestrator README, the escalate playbook, the three manager cards, the roster's "Seat today" column and the org chart SHALL say what the code now does: which halts a seat answers in a specter-run, and that the session still acts in that seat everywhere else. | G4 green (`org_check.py`, the README check); `git grep -n "Routing by rung is a next story"` finds nothing. |
| [REQ-V180-12] | A live run SHALL show one manager-rung halt answered and released by the real seat with no maintainer action, and a `guarded-task` that still hard-stops. Both are recorded with their journals and GitHub links. | The eval note under `docs/evals/` and its comment on #369. |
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
