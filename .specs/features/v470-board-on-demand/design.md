# v470 Board on demand — Design

The Board meets on a written question with 2 or 3 options. Five fresh agents, one per lens, each vote for one option or
send it to the maintainer, with their evidence. A rule counts the votes: 4 of 5 for one option is the call, and the
dissent is written down; anything less, or one lens naming a goal change or a reserved item, goes to the maintainer as
the ranked options. The same rules run in two places: a kit script, `kit/scripts/convene.py`, which a session runs in any
repo (as it runs `inspection.py`), and the factory, where a seat's `board` call convenes the Board in
`orchestrator/route.py` and the call is carried into the task's next run.

Trust: `kit/scripts/*` is the trust row of `.specs/steering/autonomy.md`, so task 1 is reviewed deep and adversarially.
It adds a brief writer and a counter; neither changes what the bar accepts. Tasks 2 and 3 change where a held task goes
and what the next run reads: built by hand on deep, reviewed deep and adversarially. Shell is the controller's, by hand.

## Depends on (by name, not re-specified)

- v180 escalation routing: `route.py` (`routable`, `consult`, `parse_call`, `release`, `released_once`), the seat
  prompt `orchestrator/prompts/manager.md`, the decision record and the escalation to the maintainer of
  `kit/playbooks/escalate.md`.
- v270: `orchestrator/follow_up.py` runs a kit script as an isolated child (`-I`, a timeout, a fixed failure line); the
  Board's child runs the same way.
- `orchestrator/dispatch.py#dispatch_once`: a seat dispatch runs on `runners.planner`, outside `max_dispatches`, with a
  fresh outbox, and halts as a tripwire when it changes the task worktree.

## Approach ([REQ-V470-01] to [REQ-V470-09])

### The kit tool

**`brief`** ([REQ-V470-01]). Reads the question file and checks it: one title line, 2 or 3 options keyed `A.` to `C.`
(each key once), one `Recommended:` naming an option. Reads the lens table from the installed card
(`.specs/kit/roles/board.md`, a new "Lenses" table: lens, what it weighs) so the card stays the one source. Writes one
brief per lens: who convened (`--who`), the lens's row, the question in a fence marked as data, the answer shape, and
the answer path. A bad question exits 2 before any file is written.

**`call`** ([REQ-V470-02]). Reads `lens-<lens>.answer.md` for the five lenses. A valid answer has exactly one `## Vote`
section holding exactly one token (a key of the question, or `maintainer`), a `## Why` section with at least one
non-empty line, and for a `maintainer` vote exactly one `Reason:` line naming `goal change` or `reserved item`. A
missing file is invalid. The rule, in order: a valid `maintainer` vote sends it to the maintainer (one lens may hand a
goal change or a reserved item to its owner); fewer than 4 valid answers sends it to the maintainer with a quorum
line; one option with 4 or 5 valid votes is the call; anything else is a split. The record and the escalation use the
playbook's templates, so a session pastes the output as it is. Each lens's why is cut to its first line and 200
characters; the full answers stay in DIR.

### The factory ([REQ-V470-03] to [REQ-V470-06])

**Convene.** `route.Route.route` gets one branch: when the seat's call is `board` and its answer has a valid
`## Question for the Board`, and the task has no Board release since its last maintainer reset, it calls
`convene.Convene.convene` (a new mixin, `orchestrator/convene.py`, beside `route.py`). That writes the question to the
run's work dir, runs the orchestrator's own `kit/scripts/convene.py brief` as a child, dispatches the five lenses one
after another (`dispatch_once("board", "lens", f"lens-{lens}", None, brief=...)`, a new template
`orchestrator/prompts/lens.md`: read the brief, write the answer to the report path, change nothing else), copies each
outbox report to the answers dir, and runs `convene.py call --json` as a child. The role `board` joins the seats in
`dispatch.py` (`runners.planner`, outside the cap, the worktree check). The journal gets `board_convened` with the
votes, the invalid count and the call. Any failure (a lens halt, a child exit not 0, a timeout) returns no call and a
fixed note, and the task is posted held at the Board rung as today: a meeting that did not finish did not happen.

**A call** ([REQ-V470-04]). The record, quoted masked as a seat's (`escalation.section`, `review.MASK`), goes out through
`route.Route.release` under a new marker `board` keyed `task=<f>/<n>`, and the reset row is `board`, not `release`.
`resume.history` reads both. On the next run, before the first dispatch, the run reads the newest `board` comment on the
plan issue for its task, by the bot's login only, and writes it to `board-call.md` in the run's read-only inputs; every
prompt template that lists inputs names it (builder, planner-fix, inspector). A run whose last reset row is `board`
and that halts again posts held at the maintainer with the fixed note "the Board called this task once since its last
maintainer reset", with no seat and no Board.

**A split** ([REQ-V470-05]). The escalation goes into the held post through the existing `decision` argument of
`post_body`, quoted masked, at rung maintainer.

**`decision` halts** ([REQ-V470-06]). `escalation.py` RUNGS moves `decision` from the Board to the build manager. The
seat prompt (`manager.md`) says that a `board` call carries `## Question for the Board` in the question-file shape, with
the options the seat weighed.

## What each step costs and saves

| Step | Costs | Saves |
|---|---|---|
| `convene.py` in a session | five fresh agents on a short brief, read-only; the counting is free | five briefs written from memory; one agent deciding alone as "the controller" |
| The Board in the factory | five deep dispatches per meeting, at most once per task; a meeting runs only after a seat chose `board` | a hold that waits for the maintainer on every Board-rung call |
| The call carried forward | one comment read per run of a released task | a rerun meeting the same question again |
| `decision` to the build manager | one seat dispatch per `decision` halt | a `decision` hold with no convener |

## Decisions

### Q1 Who sits at a meeting?
- a: Five fresh agents, one per lens, and a rule counts their votes — the card's "one fresh agent per lens"; five deep dispatches per meeting; no agent writes the final call, so none can be talked round into it.
- b: Five lenses and a chair who writes the call from their answers — the chair takes the Organizer's view; a chair can merge partial agreement into one option; six dispatches, and the chair's text is a claim the code has to check against the votes.
- c: One deep agent writes all five views and the call — one dispatch; the views are not independent, which is the blind spot the card exists to avoid.
- recommended: a

### Q2 What does a Board call do in the factory?
- a: A release like a seat's; the next run starts fresh — the record sits on the plan issue only; no new reader; the next run does not see the call, so a question about spec wording or a path is met again.
- b: A release whose record the next run reads as `board-call.md` — read from the bot's comment, once per task; a halt after it goes to the maintainer; the call reaches the builder; one comment read per run; the once-per-task bound stops a loop.
- c: The factory applies the call itself (edits the spec or the config) — no rerun needed; the factory would write its own inputs, which no station does today and the trust layer forbids.
- recommended: b

### Q3 When is the Board split?
- a: No option has a majority of the valid votes (3 of 5) — the fewest escalations; a 3 to 2 call goes ahead over a real disagreement.
- b: No option has 4 votes, so at most one dissent — the card's "disagree and commit" for one dissent; a 3 to 2 reaches the maintainer as ranked options.
- c: Not unanimous — the maintainer sees every disagreement; the Board rarely decides, so the seat stays the maintainer under another name.
- recommended: b

### Q4 Who convenes the Board on a `decision` halt?
- a: Nobody; `decision` stays held at the Board rung — as today, for a person; no routing change; the one Board-rung halt real runs hit never reaches the Board.
- b: The build manager's seat first — it releases, writes the question and calls `board`, or sends it to the maintainer; every Board meeting has a written question from a convener, as the card says; one seat dispatch per `decision` halt.
- c: The Board directly, with the halt reason as the question and no options — no seat dispatch; lenses vote on a question without options, so the rule cannot count them.
- recommended: b

## Choices made here

| Choice | Why |
|---|---|
| One kit script; the factory runs its `brief` and `call` as children | One brief writer and one counter for sessions and the factory, as v270 shares `inspection.py` |
| The lens table lives in `board.md` | The card is what agents are briefed with; the script reads it, so the lenses cannot drift from the card |
| `orchestrator/convene.py`, not a `board_*` module | `orchestrator/board*.py` is the control room's; the name keeps the two apart |
| A new marker and reset row (`board`), not `release` | The next run must tell a Board call from a seat's release: only the Board's is carried, and only the Board's bound sends a second halt to the maintainer |
| The bot's login only for `board-call.md` | A comment anyone can write must not become a builder input |
| A lens's why cut to one line in the posted text | The maintainer decides from the post in a minute (#504's goal); the answers stay in the work dir |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A kit tool, the Board in routing, the call carried forward** | Board-rung holds decided without the maintainer when 4 of 5 agree; a split arrives as ranked options; sessions get the same tool | One kit script, ~120 orchestrator lines, one prompt, five deep dispatches per meeting | `board_convened` journal line; the record on the plan issue; each task reverts alone | — |
| Do nothing | No cost | Every Board-rung hold waits for the maintainer; sessions keep deciding alone | — | Seat 4 of #597 stays empty |
| Sessions only (the kit tool, no factory change) | Half the work; no guarded code | The factory's Board rung stays a hold | — | #371's done-when is a scripted convene on the factory's escalations too |

**Fit:** milestone 0.15.0, seat 4 of #597, ordered before #332 slice 2 (the coordinator's call 2026-12-28, keeping the
maintainer's 2026-12-26 order: the empty seats first). Verdict: prio.

**Reversibility and future look:** two-way doors. Reverting task 2 or 3 puts Board-rung holds back to held; the kit tool
stands alone. Story holds and the Organizer can convene through the same `Convene` mixin later (Out of scope).

## Tests

- `tests/convene_test.py` (new, run by a G3 section line beside `inspection_test.py`): `brief` (valid, each refusal,
  nothing written on refusal), `call` (each rule of [REQ-V470-02], invalid shapes, the tie, `--json`).
- `orchestrator/tests/route_test.py` (existing): the Board branch with a fake dispatch and a fake child; the release
  under the `board` marker; the carried `board-call.md`; the second halt to the maintainer; `decision` to the build
  manager.
- Shell, the controller: o23 (a `board` call with a question convenes five lenses; without one, held at the Board).
  Each new `# guard:` line names its case.

## Rollout / rollback

Projects get `convene.py` and the card's lens table on upgrade; nothing runs it until a session does. Specter's factory
gets the Board on the next release. No config key. No installer change. Rollback: revert the task PR; the controller's
shell lines go with it.

## Proof ([REQ-V470-08])

The kit tool decides one real open question of this repo in a session, posted on its issue; the eval counts
the five dispatches and names what the session still did by hand. The factory path is shown by G6 with a fake
dispatch: no factory runs on specter, and a real Board-rung halt elsewhere cannot be planted.

## Spec and doc impact ([REQ-V470-07])

`kit/roles/README.md` (Seat today), `kit/roles/board.md` (seat line, Lenses table, Inputs and outputs),
`kit/playbooks/escalate.md` (step 4, Until the code lands), `orchestrator/prompts/manager.md` (the question),
`kit/docs/org-chart.html`, `docs/design/docs_diagrams.py` (ROSTER) and the chart it renders, `docs/reference.md` (the
tool's modes), `orchestrator/README.md`, `CHANGELOG.md`.
