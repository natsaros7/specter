# v180 Escalation routing and release by rung — Design

Trust-layer work. Tasks 1 and 2 change who can release a held task. Today only a listed maintainer can; after this, a
manager seat can too, for its own rung. They add a new agent seat, inside the box, whose answer the orchestrator acts on.
Tasks 1 to 3 touch `orchestrator/*`, which is guarded (`orchestrator/workspace.py` `GUARD_EXTRA`). **The factory cannot
deliver them.** Each one is built by hand on `story/escalation-routing/task-<n>`, as a PR into
`story/escalation-routing/integration`.

| Task | Layer | Build tier | Review |
|---|---|---|---|
| 1 Manager seat answers | **trust layer** | deep | deep, adversarial |
| 2 Release by rung | **trust layer** | deep | deep, adversarial |
| 3 Board leaves released runs out | orchestrator (guarded, no trust behaviour) | standard | deep |
| 4 Docs, cards, playbook | kit and docs | standard | standard |
| 5 Live proof | docs (eval note) | session | standard |

**`.sh` files.** The G6 sections (`orchestrator/tests/sections/*.sh`) and the fake `gh` (`orchestrator/fakes/gh`) are shell
files, and the account's managed rule refuses agents' `.sh` edits (v160 task 10). Every step that edits one is marked
**controller edits by hand (a managed rule)**. The session writes those red tests first, and the builder never opens a
`.sh` file. Everything a builder writes is `.py` or `.md`. The new fake manager is a Python fake for that reason.

Merge split (#343, decision A): the session merges each task PR into the story branch at the bar (gates at head, a clean
review at head, `merge-at-bar.sh`). The maintainer merges the story PR to `main`.

## Approach ([REQ-V180-01] to [REQ-V180-13]; [REQ-V180-13]: everything else unchanged, every gate green)

| Where | What |
|---|---|
| `orchestrator/route.py` (new), `orchestrator/prompts/manager.md` (new), `orchestrator/dispatch.py`, `orchestrator/escalate.py`, `orchestrator/escalation.py` | The manager seat: when to dispatch, the strict parse of its answer, its record in the brief ([REQ-V180-01] [REQ-V180-02] [REQ-V180-03] [REQ-V180-04] [REQ-V180-05]) |
| `orchestrator/route.py`, `orchestrator/escalate.py`, `orchestrator/resume.py#history` | Release by rung: the plan-issue record, the `released` and `reset` lines, one release per task, the climb to the Board ([REQ-V180-06] [REQ-V180-07] [REQ-V180-08] [REQ-V180-09]) |
| `orchestrator/board_model.py` | A released run leaves "Waiting on you" ([REQ-V180-10]) |
| `orchestrator/README.md`, `kit/playbooks/escalate.md`, three manager cards, `kit/roles/README.md`, `kit/docs/org-chart.html` | Say what the code does ([REQ-V180-11]) |
| `docs/evals/` (new note) | The live proof ([REQ-V180-12]) |

### The flow after this story

```
Halt(1, kind)  ──►  escalated line (+ kind, rung)  ──►  escalation.md (as today)
                                │
            routable? (manager rung, claimed, worktrees set up, nothing pushed, not released once)
               │ no                                        │ yes
               ▼                                           ▼
       post held at its rung (today)          dispatch the seat once (deep runner, card + brief)
                                                           │
                       ┌──────────────┬────────────────────┼─────────────────┬─────────────────────┐
                    release        board            maintainer          invalid / failed       containment trip
                       │              │                   │                    │                     │
           plan-issue comment,   held, rung board   held, rung maintainer  held at own rung,   held, rung maintainer
           no label; released    (session acts as   with up to 3           fixed note
           + reset(row release)  Board until #7)    proposals
```

"Held" means today's post: a labelled bot issue, or a label on the draft PR. Releasing never removes a label, because a
released escalation never gets one.

### Which halts are routed

| Kinds | Rung | Routed? |
|---|---|---|
| `gates`, `gate-limit` | build manager | yes, after the claim and setup and before a push |
| `review`, `review-shape` | inspection manager | yes, same conditions |
| `infra`, `docker`, `preflight`, `unexpected` | operations manager | yes, same conditions. `preflight` and a failed claim come before setup, so in practice they are not routed |
| `decision` | board | no: the session acts as Board until next story 7 |
| `tripwire`, `guarded-task` | maintainer | never ([REQ-V180-09]) |

### The manager's answer (the contract `orchestrator/prompts/manager.md` asks for)

```
## Call
release | board | maintainer

## Decision record
Decision: <short title>
Question: <what had to be decided>
Options weighed: <each option, with its pros, cons and ops impact>
The call: <the option chosen>
Why: <the reason>
Door: two-way | one-way

## Escalation to the maintainer          (only with `maintainer`)
Reason: goal change | reserved item
Context: <three lines>
What was considered: <...>
Proposals:
1. <proposal, cost, risk>
2. <...>
Recommendation: <which, why>
```

The template is the escalate playbook's own. The orchestrator writes `Decided by: <seat> (rung <rung>), run <id>` itself,
so an answer cannot claim to be the Board. A seat never sees the Paths section.

### Trust analysis

- **What an agent can steer.** The brief quotes builder and planner reports (masked), so the manager's input is partly
  agent-written. The most a steered manager can do is `release` a manager-rung item once. That only lets the next run
  start fresh, and that run has every gate, review, ratchet and tripwire as before. A release merges nothing, removes
  no label, touches no maintainer-rung item, and cannot repeat ([REQ-V180-07]).
- **What decides.** Only parsed tokens decide: the call word, `Door`, `Reason` and the proposal count. Agent prose is
  only quoted, masked by `escalation.section`. The orchestrator writes `Decided by`. A `release` whose quoted record is
  withheld (None) or holds a mask line is invalid: a decision with no readable record did not happen (escalate playbook).
- **The seat's box.** Its cwd is its outbox. Container mode mounts the base read-only and the outbox read-write
  (`orchestrator/dispatch.py#box` for a cwd that is the outbox). Before the snapshot, `consult` adds `escalation.md` to
  `self.inv["work"]`: the work dir's entry list is a fixed invariant (`prepare.py` records it, `review.py` extends it the
  same way for `review`), and escalate wrote that file before the seat runs. After the dispatch, `Workspace.verify` runs
  with every invariant, and the task worktree's status must not change, as for the inspector. A trip leaves the item at
  `maintainer` ([REQ-V180-05]).
- **Unmasked input.** The brief also carries the Halt reason and the gate evidence (test output a builder controls,
  `clean()`ed but not scanned), and a trust check that crashed (kind `infra`) or an internal error (`unexpected`) reaches
  the operations seat. The once-per-task bound is the real control: whatever steers the seat buys one fresh run.
- **Fail closed.** No answer, a malformed answer, a failed post or a crash between the post and the `reset` line all
  leave the task held. The crash case: the next run finds the escalated state with no item, and resume row 13 reposts
  `escalation.md` as a labelled item.
- **Unchanged.** Resume's rows and the maintainer-only release of a labelled item stay as they are. So do the
  platform's write routes: the release comment is a `POST issues/<n>/comments`, already open in `Platform.api`.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each code task is test first: the named G6 case is red on
the base and green after. No task changes `orchestrator/specter_run.py` (448 lines, pinned) or `orchestrator/board_view.py`
(423, pinned). New lines stay at or under 160 characters. New trust lines carry a `# guard: ORCH_SELFTEST_ONLY=<id>`
comment, so `guards.py` reruns their case when they change.

### Task 1: the manager seat answers a manager-rung halt (trust layer)

- **Touches:** `orchestrator/route.py` (new: `Route` mixin, `parse_call`, `SEATS`), `orchestrator/prompts/manager.md` (new),
  `orchestrator/fakes/manager.py` (new), `orchestrator/escalate.py` (`escalate`, `Escalate.post_escalation`),
  `orchestrator/escalation.py` (`brief`, `safe_brief`, `post_text`: a rung override and the record section),
  `orchestrator/dispatch.py` (`Dispatch.dispatch_once`: the seat's runner, outside the cap, the task-worktree check),
  `orchestrator/task.py` (`TaskRun` mixes in `Route`), `orchestrator/tests/sections/escalate.sh` (o22: controller edits by hand (a managed rule)),
  `orchestrator/tests/sections.order` (o22 after o21).
- **Journal:** the `escalated` line gains `kind` and `rung` ([REQ-V180-01]).
- **`route.py`:**
  - `SEATS` maps each manager rung to its card stem (`build-manager`, `inspection-manager`, `operations-manager`).
  - `Route.routable(h)` checks the conditions of [REQ-V180-02]: `self.plat`, `self.claimed`, `self.inv` set, no push
    journaled in this run, and a manager rung.
  - `Route.consult(h, brief)` first adds `escalation.md` to `self.inv["work"]` (a `# guard: ORCH_SELFTEST_ONLY=o22` line),
    as `review.py` adds `review`; without it every seat dispatch would trip `verify`'s `work` check. It then dispatches
    the seat through `dispatch_once` with the `manager` template: the card as `{role}`, the brief (no Paths) as
    `{brief}`, and the `{spec}`, `{task}` and `{report}` fields `dispatch_once` already fills. It returns
    `parse_call(report)` or None, and journals `manager_call` (call, valid, rung after) or `manager_failed` (kind or
    exception type, fixed reason). It catches every `Exception` (`# noqa: BLE001`, with the reason): nothing escapes from
    inside `escalate`. A `Halt(3)` or `Stop` ends the consult, and the held post's own STOP check then exits 3, as today.
  - `parse_call(text)` follows [REQ-V180-03]: strict, fail closed, no exceptions out of it.
- **`dispatch_once`:** a seat role uses the runner chosen in Q1 (recommended: `runners.planner`) at every runner lookup:
  `run_role`'s runner argument, `usage()` and the box name. It journals the role as the seat stem (`build-manager`), so the
  journal's dispatch lines name the seat. It skips the `max_dispatches` check (at most one seat dispatch per run), keeps the
  usage and cost lines, and treats a changed task-worktree status as a tripwire, as for the inspector.
- **`escalate`:** after `escalation.md` is written, a routable halt is consulted. The brief is rebuilt with the rung the
  answer names and a `## Manager's decision (the seat's record, unverified)` section, quoted through
  `escalation.section`. `escalation.md` is rewritten. Then the item is posted held, as today. In this task every call,
  `release` included, still posts held: task 2 adds the release.
- **The prompt:** `manager.md` opens with the goal and the seat's authority: decide two-way doors inside the approved
  design, never write outside the outbox. It carries the card, the brief, the spec and the task line (`{role}`,
  `{brief}`, `{spec}`, `{task}`), a `REPORT: {report}` line, and the answer template above. It is agent-facing text, so the
  maintainer runs `/writing-for-agents` on it once, together with task 4's cards (a planned touch).
- **Fake:** `fakes/manager.py <mode>` reads `REPORT:` from its prompt like the shell fakes do. It writes no marker: the
  proof that a seat ran is the journal's dispatch line with role `build-manager` (lib.sh `disp build-manager`), because
  under Q1 (a) the same runner also serves planner-fix. The controller passes it as `/usr/bin/env python3 $F/manager.py
  <mode>` (cfg4 runs a relative fake with `sh`). Modes: `release`, `board`, `maintainer`, `invalid`, `oneway`, `inject`,
  `masked` (a release whose record has a flagged line), `none` (no report), `plant` (writes into the task worktree).
- **Test first, G6 o22 (controller edits by hand (a managed rule)):**
  - `parse_call` accepts the three valid shapes and rejects the six invalid ones of [REQ-V180-03].
  - Platform-mode run with the fake gh and the fail builder: a gates halt journals `kind`/`rung`, `disp build-manager` is 1,
    also with `max_dispatches` spent, and the post is held with the record section. `inject` plants the line in the report
    and in the gate output: the record shows the mask.
  - `disp build-manager` is 0 for a `decision` halt (`decide.sh`), a tripwire (`decide.sh plant`) and an offline run.
  - `none` journals `manager_failed` and posts at `build manager`. A non-`Halt` exception inside the consult (injected in a
    unit call) journals `manager_failed` and still posts held. `plant` posts at `maintainer`: a real change still trips
    after the `escalation.md` entry is added.
  - Existing platform gates halts now reach a seat: o15 "red" and o16d (their planner runner answers invalid, so held with
    the fixed note; o16d's STOP still exits 3). Each is checked on purpose and edited only if its brief assertions change.
  - Red on the base.

**Trade-offs (task 1):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Consult the seat inside `escalate`, after `escalation.md`** | The halt and its decision come from one process. The brief is already built. The escalation is on disk before any agent runs | One deep dispatch per routed halt (about 1 USD) | `manager_call` / `manager_failed` in the journal. Revert the PR to undo | — |
| A separate `specter_run.py decide` command run later | No change to `escalate` | Needs a driver to call it, `specter_run.py` is at its pin, and the line stops until someone runs it | Two processes to correlate | Production would still stop at each halt |
| No agent: a scripted table of releasable reasons | Cheap, deterministic | It decides nothing the table did not foresee. That is not a manager | — | The goal is a seat that weighs the case |

**Fit:** the first seat in code (#369's goal) · verdict: must.
**Reversibility:** two-way door. With no seat routable (revert), behaviour is today's. Fitness: run 3's share of
manager-rung halts answered by a seat (target: all routable ones).

### Task 2: release by rung (trust layer)

- **Touches:** `orchestrator/route.py` (`Route.release`, the once-per-task bound), `orchestrator/escalate.py` (`escalate`:
  the release branch, the rung override on the held post), `orchestrator/resume.py` (`history`: also return the row of the
  `reset` it cuts at; `resume`: record the row it reset on the run, `run.reset_row = d["row"]`), `orchestrator/fakes/gh` (a `gh.failpost` switch that fails only a comment POST whose body has `obj=escalation`: controller edits by hand (a managed rule)),
  `orchestrator/tests/sections/escalate.sh` (o23: controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o23 after o22).
- **Release:** on a valid `release`, `Route.release` posts the brief without Paths plus the record. It posts one comment on
  `plat.issue` with the escalation marker (`obj=escalation task=<f>/<n> run=<id>`, `Platform.post_comment`). Then it sets
  the plan row (`released by <rung> (<category>)`, e.g. `released by build manager`), journals `released` (seat, rung,
  call), then `reset` (feature, n, repo, row `release`). It prints `released by <rung>: the next run starts fresh` and
  returns 1. A `Stop` behaves as in today's post. Any other failure of the comment journals `release_failed`, and the
  escalation is posted held. A failed plan row after the comment is a soft row (`soft_row`): the comment is the record.
- **Bound ([REQ-V180-07]):** `routable` refuses, with `manager_skipped` and reason `released once`, when the last `reset`
  of this task in earlier journals has row `release` and this run has no `reset_row`. `history` skips the current run's
  file, so a maintainer reset (rows 8, 14) that resume just wrote in this run is seen through `run.reset_row`: it is newer
  and lifts the bound. A skipped halt is posted held at rung `board`. Read through `resume.history`; no second journal parser.
- **Board and maintainer calls ([REQ-V180-08]):** posted held at the called rung. The `maintainer` call adds a
  `## Escalation to the maintainer (the seat's proposals, unverified)` section from the report.
- **Resume is not changed otherwise.** After a release, `history` cuts at the new `reset`. Row 2 finds no labelled
  item, so row 15 (fresh) holds.
- **Test first, G6 o23 (controller edits by hand (a managed rule)):** the cases of [REQ-V180-06] to [REQ-V180-09]:
  - release, then the rerun at row 15 with nothing seeded; `gh.log` holds no `issue create` and no `--add-label`, and
    `gh.issues` has no labelled item;
  - `gh.failpost` (fails only a comment POST whose body has `obj=escalation`, so the claim still works): no `released`
    line, and the rerun holds;
  - the real chain: release; the second halt is held at `board` with `disp build-manager` 0; a maintainer `unlabeled`
    event is seeded on that item; the rerun journals row 14; its halt dispatches the seat again (`disp build-manager` 1);
  - a `board` call, then a rerun at row 2;
  - a `maintainer` call with proposals;
  - `trust.sh` on a task whose Touches do not name the steering file (tripwire) and on one whose Touches do (`guarded-task`): each held with `disp build-manager` 0 and a rerun at row 2.
  - G6 o17 unedited. Red on the base.

**Trade-offs (task 2):** where a released escalation is recorded is Q2 below. The bound is Q3.

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Never label a released escalation; journal a `reset` with row `release`** | Resume needs no new row, and the maintainer-only release stays intact | A crash between the comment and the `reset` leaves a labelled repost for the session (fail closed) | `released` and `reset` lines; the plan row says who released | — |
| Label, then let the bot remove the label | GitHub shows the hold's history | A new write (remove label), a fake gh change, and resume rows 14/14a must accept a bot unlabel: the trust check itself changes | More states to reconcile | Widens the trust surface for a timeline nicety |
| Change resume to read a release from the journal while the label stays | No platform change | The label lies on GitHub, and row 2 grows a journal exception | A hold that is not a hold | Misleading to every reader |

**Fit:** "done when" of #369 · verdict: must.
**Reversibility:** two-way door. Revert: halts post held again, and journals with `released` read as runs that ended in
a reset. Fitness: run 3's count of maintainer step-ins on manager-rung halts (target 0) and of second halts after a
release (watch: a high count means the seats release too easily).

### Task 3: a released run leaves "Waiting on you"

- **Touches:** `orchestrator/board_model.py` (the event handlers, `summarize`), `orchestrator/tests/sections/board.sh`
  (a case in its board section: controller edits by hand (a managed rule)).
- A run whose journal has `released` after `escalated` keeps its "escalated" outcome in the run list but is not counted or
  listed under "Waiting on you". `board_view.py` is not touched (pinned).
- **Test first:** two seeded journals, one with `released` and one without. "Waiting on you" counts 1 and lists only the
  second. Red on the base.

**Fit:** the maintainer's top bar must not show what was settled without him · verdict: prio.
**Reversibility:** two-way. `shortcut: a released run still reads "Escalated" in the run list, add a "Released" status when board_view.py's pin is next raised.`

### Task 4: docs, cards and playbook

- **Touches:** `orchestrator/README.md` (the escalation paragraph and rung table: routing, the `released` line, the release
  comment), `kit/playbooks/escalate.md` ("Until the code lands"), `kit/roles/build-manager.md`,
  `kit/roles/inspection-manager.md`, `kit/roles/operations-manager.md` ("Seat today"), `kit/roles/README.md` (roster column
  "Seat today" and the note under it), `kit/docs/org-chart.html` (the three manager nodes go from empty to partial).
- Wording: "Seat today: in code for routed halts in a specter-run (v180); elsewhere the session acting in this seat
  follows this card and logs every step-in." The README replaces "Routing by rung is a next story" with the table of
  routed kinds and the release rule.
- Agent-facing text (the cards and task 1's prompt): the maintainer runs `/writing-for-agents` on them once, before the
  story PR.
- **Test:** G4 (`org_check.py`, `readme_check.py`) and the `git grep` of [REQ-V180-11].

### Task 5: live proof (no code)

- **Touches:** `docs/evals/2026-12-<dd>-v180-routing-live.md` (new), a comment on #369.
- Run on a scratch copy of specter with the container runtime (Colima up only for the run), the real Opus seat and the bot:
  1. **Release.** A fixture task in a throwaway feature on the scratch copy. Its gate floods its output (`gate-limit`, rung build
     manager, right after round 0). Its design says a flood on this task is a known fixture fault and a release is the
     two-way call; the seat reads that through `{spec}`. Expected: one dispatch with role `build-manager`, a release
     comment on the plan issue, no `specter:escalated` label for that run, and a rerun journaled at row 15 with no
     maintainer write on the scratch copy in between.
  2. **Bound.** The rerun floods again. Expected: no manager dispatch, held at `board`.
  3. **Hard stop.** A fresh fixture task in the same throwaway feature whose Touches name a guarded path (for example
     `orchestrator/README.md`), so it halts as `guarded-task` after its builder runs. Expected: no manager dispatch, held at
     `maintainer`, a rerun at row 2. The scratch copy's held escalation issue (v130 4) is left as it is: the maintainer is not asked to clear it.
- The tripwire stays proven by G6 o23 only, because a live tripwire needs a misbehaving agent.
- Task 5 is done only with a live release. If the real seat answers `board` or `maintainer` in step 1, the note records
  that answer, the fixture's spec or brief is corrected, and step 1 runs again on a fresh copy of the fixture task (a new
  task number, so no hold needs clearing).

### Task 6: the story PR

The final PR to `main`, summary first ("PR summary first"). The maintainer merges it. Under "Where to look":
`orchestrator/route.py` (release and bound), `orchestrator/escalate.py`, and the `dispatch_once` seat branch.

## Trade-offs

Per task above, and Q1 to Q3 below. For the story:

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Seats for the three manager rungs only; Board and maintainer rungs unchanged** | Meets "done when" with one new dispatch kind; the hard stops and resume's maintainer-only rows stay as they are | The Board rung still waits for the session until next story 7 | Escalations by rung in the journal; one revert per task | — |
| Seats plus an on-demand Board in this story | Run 2's most-used seat (the Board) in code too | Twice the size; a multi-agent meeting in code before one seat has run live | Many dispatches per decision to trace | It is next story 7; its step-ins were releases that this story makes unnecessary for manager rungs |
| Do nothing until the organizer (#331) exists | No work now | Every halt keeps stopping for the maintainer | — | Rule 4 of #343: production does not stop |

**Fit:** #369 is the maintainer's next pick (2026-12-07) · verdict: must (1, 2), prio (3, 4, 5).

**Reversibility and future look:** two-way doors. Next story 7 plugs the Board into the `board` call's branch. Per-seat
runners (Q1 b) and a rerun by the organizer (Q3) slot in without changing the answer contract.

## Proof

| Claim | Fake run (gate) | Live run |
|---|---|---|
| A manager-rung halt is answered by its seat | G6 o22: `disp build-manager` is 1, record in the post | Task 5 step 1 |
| …and released without the maintainer | G6 o23: plan-issue comment, no `issue create` or `--add-label` in `gh.log`, `released` + `reset`, rerun at row 15 with nothing seeded | Task 5 step 1: rerun at row 15, no maintainer write on the scratch copy in between |
| A release cannot loop | G6 o23: second halt held at `board`, no manager dispatch; a maintainer reset (row 14) lifts the bound | Task 5 step 2 |
| `tripwire` still hard-stops | G6 o23: no manager dispatch, labelled at `maintainer`, rerun at row 2 | not live (needs a misbehaving agent) |
| `guarded-task` still hard-stops | G6 o23 (`trust.sh`, the path declared in Touches): same | Task 5 step 3 (a fresh fixture task) |
| The seat cannot escape its box | G6 o22 `plant`: held at `maintainer` | — |

## Tests

- Task 1: G6 o22 (parser, dispatch conditions, cap bypass, record masking, failure and trip).
- Task 2: G6 o23 (release, failed post, bound, board and maintainer calls, both hard stops); o17 unedited.
- Task 3: G6 board section case. Task 4: G4. Task 5: the live run, by hand, not a gate.
- Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One section first:
  `ORCH_SELFTEST_ONLY=o22 sh orchestrator/selftest.sh`.

## Rollout / rollback

The routing stays in specter-run. Projects get the card, playbook and org-chart text on upgrade. The first factory run
after the merge (R3 run 3) is the first production use. Its plan lists the expected seat dispatches, and its report
counts escalations by rung (the scoreboard metric in design §2 of the operating model). Rollback: revert the story merge;
every halt then posts held, as before.

## Spec and doc impact

- `orchestrator/README.md` (task 4); `kit/playbooks/escalate.md`, the three manager cards, `kit/roles/README.md`,
  `kit/docs/org-chart.html` (task 4); a new eval note (task 5).
- The operating-model design's inventory row 1 ("code: next story") is history and is not edited. The story PR links it.

## Review notes (spec review, 2026-12-07)

The blockers and advisories A1, A2, A8, A9 and A10 are folded into the tasks above. The rest are notes for the builder
and the deep review of tasks 1 to 3:

- A3: every runner lookup a seat role touches uses the Q1 runner (`run_role`, `usage()`, the box name); the journal names the seat stem.
- A4 (task 3): a seat's `dispatch` line after `escalated` must not become a phantom Build step on the board, and a run counts
  as released only when its `reset` row `release` follows `released` (a crash in between leaves a held repost that must show).
- A5, A16: the unmasked input and routed trust-check crashes are in the trust analysis; the bound is the control.
- A6: on the host runtime a seat can write the state dir and forge a journal line (for example a row 14 `reset`). Either route
  only when `runtime` is `container`, or mark it `shortcut: host-mode seat can forge journal lines, route only in container
  when a host run releases`. The task 1 review picks one.
- A7: the parser requires exactly one `## Decision record`, reads fields only inside their own section (the one quoted),
  matches whole lines after `clean()`, rejects a `Decided by:` line from the seat, and tolerates a `### Retro notes`
  section (ledger working rule 9). The maintainer template adds `Reason:` and drops the playbook's `Needed by:`: task 4
  updates the playbook template to match.
- A11: the new `brief`, `safe_brief` and `post_text` parameters are keyword-only (`safe_brief` reads its tail as `rest[-1]`,
  and o9 calls it positionally).
- A12: o15 "red" and o16d now reach a seat (task 1 names them).
- A13: o22 and o23 sit in `escalate.sh`, which runs before `platform.sh`, so they set up their own platform (copy `fakes/gh`,
  `GL`, `mkremote`, `tok.out`), as `platform.sh` and `publish.sh` do.
- A14: under Q1 (a) the seat runs on whatever `runners.planner` names; consult journals `manager_failed` and does not
  dispatch when that model's `FAMILY_TIER` is not deep.
- A15: a failed plan row after the release comment is a soft row (task 2).
- A17: the managers come before the Board, against rollout step 3's most-used-first order, because the maintainer picked
  #369 next on 2026-12-07 and the Board's two step-ins were releases a manager release now makes unnecessary.
- A18: the fake runs as `/usr/bin/env python3 $F/manager.py <mode>`; `manager.md` has a `REPORT: {report}` line (task 1).
- A19: the bound lives in local journals: another state dir or machine, or a deleted journal, lifts it. `route.py` carries
  `shortcut: the release bound reads local journals only, also read the plan issue's release comments when runs span
  machines`.

## Open questions

| # | Question | Options | Recommendation | Why |
|---|---|---|---|---|
| Q1 | Which runner does a manager seat run on? | (a) `runners.planner`, the deep runner every config already has, with the seat's card as the brief; (b) optional per-seat runners `runners.build-manager`, `runners.inspection-manager`, `runners.operations-manager` (`load_config` learns optional roles, and each example config gains 3 blocks); (c) one `runners.manager` (`org_check.py` would have to accept a key that is not a roster role) | (a) | No config change, and `org_check` already passes it. The card, not the runner, makes the seat. (b) only pays when a seat needs another model or tools: mark it `shortcut: seats share runners.planner, add per-seat runners when a seat needs its own model or tools`. (c) breaks the "runner keys are roster roles" check |
| Q2 | Where is a released escalation recorded? | (a) one bot comment on the plan issue, with no label and no new issue; (b) a bot issue without the label, one per released halt; (c) a labelled issue whose label the bot removes | (a) | (a) writes the decision where the run's plan lives and opens nothing. (b) adds an open issue per settled halt, the tracker sprawl the operating model set out to end (96 open issues). (c) needs a new platform write and a change to resume's maintainer-only rows 14/14a, which is the trust check itself |
| Q3 | What bounds a release, and who reruns? | (a) one release per task since the last maintainer reset; the driver reruns; (b) as (a), and the orchestrator reruns once in-process right after the release; (c) no bound: the seat decides each time | (a) | (a) cannot loop, costs at most one extra seat dispatch per task, and keeps the run's caps meaningful. (b) puts a loop into `run_task` and doubles a call's worst-case cost before any driver sees it. (c) lets a steered seat release forever at about 1 USD a time |
