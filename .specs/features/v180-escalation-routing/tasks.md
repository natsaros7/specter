# v180 Escalation routing and release by rung — Tasks

Deploy impact: specter-run. A halt at a manager rung (build, inspection or operations) is answered by that manager's seat,
a deep dispatch with the seat's card. The seat may release the task once, with a decision record on the plan issue, or
send it up to the Board or the maintainer (tasks 1, 2). Tripwire and `guarded-task` still hard-stop. The factory board
leaves released runs out of "Waiting on you" (task 3). Installed into projects on upgrade: the three manager cards, the
roster, the escalate playbook and the org chart (task 4).

## ▶ Resume here (2026-12-07)

- **Goal.** #369: a halt goes to the rung its kind names. A manager-rung halt is answered and released without the
  maintainer, and `tripwire` and `guarded-task` still hard-stop.
- **How.** Story branch `story/escalation-routing/integration`. Tasks 1 to 3 touch guarded `orchestrator/*`, so they
  are delivered by hand on `story/escalation-routing/task-<n>`. Every `.sh` edit (G6 sections, the fake `gh`) is made by
  the session: controller edits by hand (a managed rule). The session merges each task PR into the story branch at the
  bar; the maintainer merges the story PR to `main`.
- **Decisions.** Q1 to Q3 in design.md are open. Tasks 1 and 2 build the recommended options unless the maintainer picks another.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [x] 1 The manager seat answers a manager-rung halt: `kind` and `rung` on the `escalated` line, one deep seat dispatch
  outside `max_dispatches` (journaled as `build-manager` etc.), `escalation.md` added to the work invariant first, a
  strict parse of its call, its record masked in the brief; every call still posts held;
  test first in G6 o22 (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review;
  the session merges into the story branch — [REQ-V180-01] [REQ-V180-02] [REQ-V180-03] [REQ-V180-04] [REQ-V180-05] [REQ-V180-13]
- [x] 2 Release by rung: a valid `release` posts the record on the plan issue with no label and journals `released` and a
  `reset` (row `release`); one release per task, then the Board, lifted by a maintainer reset that resume records on the
  run; `board` and `maintainer` calls post held at that rung;
  tripwire and `guarded-task` unchanged; test first in G6 o23, plus a `gh.failpost` switch in the fake `gh` (controller
  edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the session merges into the
  story branch · after: 1 — [REQ-V180-06] [REQ-V180-07] [REQ-V180-08] [REQ-V180-09] [REQ-V180-13]
- [x] 3 The factory board leaves a released run out of "Waiting on you"; test first in G6's board section (controller edits
  by hand (a managed rule)). Orchestrator (guarded, no trust behaviour); standard build, deep review; the session merges
  into the story branch · after: 2 — [REQ-V180-10] [REQ-V180-13]
- [ ] 4 Say what the code does: the orchestrator README, the escalate playbook, the three manager cards, the roster's
  "Seat today" column and the org chart; the maintainer runs `/writing-for-agents` on the cards and task 1's prompt; G4.
  Kit and docs; standard review; the session merges into the story branch · after: 2 — [REQ-V180-11] [REQ-V180-13]
- [x] 5 Live proof on the dogfood mirror: one manager-rung halt released by the real seat with no maintainer event
  (required: a non-release answer reruns on a fresh fixture task), the bound on its rerun, and a fresh `guarded-task`
  fixture held with no manager dispatch; eval note and a comment on #369. Docs; standard review; the
  session merges into the story branch · after: 2, 3 — [REQ-V180-12]
  Done: `docs/evals/2026-12-09-v180-routing-live.md`.
- [ ] 6 The final story PR to `main`, summary first; the maintainer merges it (#369) · after: 1, 2, 3, 4, 5 — [REQ-V180-13]
