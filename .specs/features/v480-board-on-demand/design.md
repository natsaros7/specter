# v480 Board on demand — Design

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
  Board's children run the same way, but with `core.child_env()`: they read local files only and need no token.
- `orchestrator/dispatch.py#dispatch_once`: a seat dispatch runs on `runners.planner`, outside `max_dispatches`, with a
  fresh outbox, and halts as a tripwire when it changes the task worktree.
- `orchestrator/resume.py#history`: it returns a task's last reset row that is not automatic, from the earlier runs'
  journals only; this run's own reset (a maintainer's, rows 8 and 14) is `run.reset_row`, which is why `released_once`
  checks both. A `board` row also needs its run id and sha256, so `history` returns the row's line, not only its name.

## Approach ([REQ-V480-01] to [REQ-V480-09])

### The kit tool

**`brief`** ([REQ-V480-01]). Reads the question file and checks it: a plain title line, 2 or 3 options keyed `A.` to
`C.` (each key once), one `Recommended:` naming an option. Reads the Lenses table (lens, what it weighs) from `--card`, so
the card stays the one source; a session's default is the installed card, the factory passes the base's. Writes one brief
per lens: who convened (`--who`), the lens's row, the question in a fence marked as data, the answer shape, and the
answer path (`--answer-path`, `{lens}` replaced). A bad question or a card without the five lenses exits 2 before any
file is written.

**`call`** ([REQ-V480-02]). Reads the five answers from the same answer paths. A valid answer has exactly one `## Vote`
section holding exactly one token (a key of the question, or `maintainer`), a `## Why` section with at least one
non-empty line, and for a `maintainer` vote at least one `Reason:` line naming `goal change` or `reserved item`, each
listed reason recorded once (amended in task 2: the round 3 reviewer's suggestion on #915, the coordinator's OK of
2026-12-28; with exactly one, a vote naming both reasons was void and four votes decided a reserved item). The rule,
in order: a valid `maintainer` vote sends it to the maintainer (one lens may hand a goal change or a reserved item to its
owner); fewer than 4 valid answers sends it to the maintainer with a quorum line; one option with 4 or 5 valid votes is
the call; anything else is a split. A call on an option marked `(maintainer)` is a hand-off: the record is written and
`handoff` is true, so the convener sends it to the maintainer with the Board's reasoning instead of rerunning. The
record and the escalation use the playbook's templates, so a session pastes the output as it is. Each lens's why is cut
to its first line and 200 characters, and the question to 300, at a word boundary with `...` (task 2: a mid-word cut
read as a mistake in the proof); the full answers stay where they were written.

### The factory ([REQ-V480-03] to [REQ-V480-06])

**Convene** ([REQ-V480-03]). `parse_call` returns the seat's `## Question for the Board` section as `question` and
leaves validity as it is; story seats (`StorySeat`, `organize.py`) ignore the key. `route.Route.route` gets one branch:
in a task run, a valid `board` call with a question, and no live Board release (below), calls
`meeting.Meeting.convene` (a new mixin, `orchestrator/meeting.py`, beside `route.py`; renamed in task 2 from
`convene.py`, because kitload puts `kit/scripts/` first on `sys.path`, where the kit's `convene.py` would shadow a
module of that name, as `follow_up.py` found). It writes the question to the run's
work dir, runs `convene.py brief` (the base's `board.md`, read with `at_base`, as `--card`; each lens's outbox report as
its answer path), dispatches the five lenses one after another (`dispatch_once("board", "lens", f"lens-{lens}", None,
brief=...)`, a new template `orchestrator/prompts/lens.md`: read the brief, write the answer to the report path, change
nothing else), then runs `convene.py call --json`. The role `board` joins a dispatch-side set of read-only roles in
`dispatch.py`, read at every seat check there (the runner `runners.planner`, outside the cap, the worktree check, the
usage count), not `route.SEATS`, and `convene` repeats
`consult`'s deep-tier check. The journal gets `board_convened` with the votes, the invalid count, the call, and the
meeting's USD (the five lenses' usage) and seconds. Any failure returns no call and a fixed note naming it (a lens halt,
a child exit, a timeout, a card with no Lenses table), and the task is posted held at the Board rung: a meeting that did
not finish did not happen. A lens tripwire is posted held at the maintainer, as a seat's trip is (v180's containment rule).

**Bounds.** Per run: one seat and five lenses, all outside `max_dispatches`, one after another, so the worst case is six
times `timeout_s`. Per task: one meeting until a maintainer reset. `route.py`'s docstring and `dispatch.py`'s seat
comment say so.

**A call** ([REQ-V480-04]). The record section alone, quoted masked as a seat's (`escalation.section`, `review.MASK`),
with a cost line (`- cost: <usd> USD, <seconds> s`, or `unknown` when no lens reported cost), goes out through
`meeting.Meeting.board_release` and `route.Route.release`, which takes the marker, the note, the rung and the reset row
as arguments: the Board's are `board`, "released by the Board: the next run gets its call", `board`, and the row `board`
with the run id and the file's sha256; the key is a seat's, `task=<f>/<n> run=<id>` (task 3 dropped the key argument:
both write the same one). A masked, withheld or cut record is no call, as `parse_call` treats a seat's. The record is
written to `board-call.md` in the run's kept work dir before the comment. `resume.history` returns the last reset line
itself (row, run, sha256), and `released_once` reads only a line whose row is `release`, so a seat's bound is unchanged.
The record's Door is the chosen option's: an option line may end in `(one-way)`, else it is two-way. The Board decides
one-way doors within its rights (the card), so the door is recorded, not checked.

**A live Board release** is one where the task's last reset row in the earlier journals is `board` and this run wrote
no reset of its own (`run.reset_row is None`), the check `released_once` makes for a seat (`route.Route.board_line`
returns that line). A maintainer's reset in this run, or a newer one in an earlier run, ends it. The carry and the
meeting bound read it; the second-halt rule reads the carried call.

**The next run.** After the claim and before its first dispatch, a run with a live Board release reads that run's
`board-call.md`, checks the digest, and keeps the text. A missing file or a mismatch halts the run before any dispatch
(kind `tripwire`, so the kinds table is unchanged), held at the maintainer with a fixed note: the factory never hands a
builder a call it cannot prove is the Board's. The text goes inline, fenced and labelled as the Board's call (agent
text, the bar unchanged), into the builder, planner-fix, pass-list and inspector prompts as `{board_call}` (empty when
there is none), since only the reviewer's box mounts the read-only inputs; the pass list is where many `decision` halts
start. The inspector's template adds that the Board's call cannot lower the bar (`board.md`, Rules that bind). The
second-halt rule (`meeting.Meeting.second_halt`) sits in `escalate`, before `routable`, so it sees every halt after the
carry: a run that carried the Board's call (never an offline run, which has no platform and carries nothing) and halts
again posts held at the maintainer with the fixed note "the Board called this task once since its last maintainer
reset", with no seat and no Board. A halt the maintainer already takes, such as the digest tripwire or a hold for the
maintainer's review, keeps its own note.

**A split or a hand-off** ([REQ-V480-05]). The escalation, or the hand-off's record, goes into the held post through the
existing `decision` argument of `post_body`, quoted masked, with the cost line, at rung maintainer.

**`decision` halts** ([REQ-V480-06]). The kinds table is unchanged. `Route` gets `own(h)`, the rung a halt starts at:
for a task run, a `decision` halt whose cause is none of environment, impossible task or factory defect starts at the
build manager; `StorySeat` keeps `escalation.rung(h.kind)`. Every place where a seat acts reads `own(h)`: `routable`,
`consult`, `route` and `release` in `route.py`, and the release line `escalate.py` prints. The rung `escalate.py` posts
and journals stays the routed one, else the kinds table's, for halts no seat takes (a draft stop after a push, halts
before the claim, offline runs). The seat prompt
(`manager.md`) says that a `board` call carries `## Question for the Board` in the question-file shape, with the options
the seat weighed, and that an option only a person can carry out ends in `(maintainer)`.

## What each step costs and saves

| Step | Costs | Saves |
|---|---|---|
| `convene.py` in a session | five fresh agents on a short brief, read-only; the counting is free | five briefs written from memory; one agent deciding alone as "the controller" |
| The Board in the factory | five deep dispatches per meeting, at most once per task; a meeting runs only after a seat chose `board` | a hold that waits for the maintainer on every Board-rung call |
| The call carried forward | one file read and digest check per run of a released task | a rerun meeting the same question again |
| `decision` to the build manager | one seat dispatch per task `decision` halt a seat can act on | a `decision` hold with no convener |

## Decisions

### Q1 Who sits at a meeting?
- a: Five fresh agents, one per lens, and a rule counts their votes — the card's "one fresh agent per lens"; five deep dispatches per meeting; no agent writes the final call, so none can be talked round into it.
- b: Five lenses and a chair who writes the call from their answers — the chair takes the Organizer's view; a chair can merge partial agreement into one option; six dispatches, and the chair's text is a claim the code has to check against the votes.
- c: One deep agent writes all five views and the call — one dispatch; the views are not independent, which is the blind spot the card exists to avoid.
- recommended: a
- decided: a 2026-12-28 coordinator (the maintainer's delegation, #76); the coordinator's condition: every meeting's record shows its USD and seconds, and the proof
  reports them; a meeting that costs more than the hold it saves goes on #597, not into this story

### Q2 What does a Board call do in the factory?
- a: A release like a seat's; the next run starts fresh — the record sits on the plan issue only; no new reader; the next run does not see the call, so a question about spec wording or a path is met again.
- b: A release whose record the next run reads as `board-call.md` — read from the bot's comment, once per task; a halt after it goes to the maintainer; the call reaches the builder; one comment read per run; the once-per-task bound stops a loop.
- c: The factory applies the call itself (edits the spec or the config) — no rerun needed; the factory would write its own inputs, which no station does today and the trust layer forbids.
- recommended: b
- decided: b 2026-12-28 coordinator (the maintainer's delegation, #76); amended at the spec review: the record is read from the local work dir with
  its digest, not from the comment (any writer can edit a comment), and a call only a person can carry out is a
  hand-off, sent to the maintainer with no rerun

### Q3 When is the Board split?
- a: No option has a majority of the valid votes (3 of 5) — the fewest escalations; a 3 to 2 call goes ahead over a real disagreement.
- b: No option has 4 votes, so at most one dissent — the card's "disagree and commit" for one dissent; a 3 to 2 reaches the maintainer as ranked options.
- c: Not unanimous — the maintainer sees every disagreement; the Board rarely decides, so the seat stays the maintainer under another name.
- recommended: b
- decided: b 2026-12-28 coordinator (the maintainer's delegation, #76)

### Q4 Who convenes the Board on a `decision` halt?
- a: Nobody; `decision` stays held at the Board rung — as today, for a person; no routing change; the one Board-rung halt real runs hit never reaches the Board.
- b: The build manager's seat first — it releases, writes the question and calls `board`, or sends it to the maintainer; every Board meeting has a written question from a convener, as the card says; one seat dispatch per `decision` halt.
- c: The Board directly, with the halt reason as the question and no options — no seat dispatch; lenses vote on a question without options, so the rule cannot count them.
- recommended: b
- decided: b 2026-12-28 coordinator (the maintainer's delegation, #76); amended at the spec review: task runs only (story holds keep their rung), and
  only a cause a seat can act on (not environment, not impossible task)

## Choices made here

| Choice | Why |
|---|---|
| One kit script; the factory runs its `brief` and `call` as children | One brief writer and one counter for sessions and the factory, as v270 shares `inspection.py` |
| The lens table lives in `board.md` | The card is what agents are briefed with; the script reads it, so the lenses cannot drift from the card |
| `orchestrator/meeting.py`, not a `board_*` module nor `convene.py` | `orchestrator/board*.py` is the control room's; `kit/scripts/convene.py` comes first on `sys.path` once kitload runs |
| A new marker and reset row (`board`), not `release` | The next run must tell a Board call from a seat's release: only the Board's is carried, and only the Board's bound sends a second halt to the maintainer |
| `board-call.md` from the kept work dir, checked by its sha256 on the reset row | Anyone with write access can edit a bot's comment; the local record and its digest are what the run wrote |
| The record inline in the prompts, not a mounted file | Only the reviewer's box mounts the read-only inputs; a file the builder cannot open is no input |
| Hand-off options | A call that needs a spec, config or sandbox change cannot be carried out by a rerun; sending it on saves one wasted run |
| A lens's why cut to one line in the posted text | The maintainer decides from the post in a minute (#504's goal); the answers stay in the work dir |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A kit tool, the Board in routing, the call carried forward** | Board-rung holds decided without the maintainer when 4 of 5 agree; a split arrives as ranked options; sessions get the same tool | One kit script, ~180 orchestrator lines, one prompt, five deep dispatches per meeting | `board_convened` journal line; the record on the plan issue; each task reverts alone | — |
| Do nothing | No cost | Every Board-rung hold waits for the maintainer; sessions keep deciding alone | — | Seat 4 of #597 stays empty |
| Sessions only (the kit tool, no factory change) | Half the work; no guarded code | The factory's Board rung stays a hold | — | #371's done-when is a scripted convene on the factory's escalations too |

**Fit:** milestone 0.15.0, seat 4 of #597, ordered before #332 slice 2 (the coordinator's call 2026-12-28, keeping the
maintainer's 2026-12-26 order: the empty seats first). Verdict: prio.

**Reversibility and future look:** two-way doors. Reverting task 2 or 3 puts Board-rung holds back to held; the kit tool
stands alone. Story holds and the Organizer can convene through the same `Meeting` mixin later (Out of scope).

## Tests

- `tests/convene_test.py` (new, run by a G3 section line beside `inspection_test.py`): `brief` (valid, `--card`,
  `--answer-path`, each refusal, nothing written on refusal), `call` (each rule of [REQ-V480-02], invalid shapes, the
  tie, the hand-off, `--json`).
- `orchestrator/tests/meeting_test.py` (new, task 2): the Board branch with a fake dispatch and a fake child (five
  lenses, each failure note, the lens trip); task 3: the release under the `board` marker with the file and digest; a
  masked, withheld or cut record held at the Board; the carry and the digest refusal; a maintainer reset in this run and
  in an earlier one; the second halt to the maintainer; a build seat's dispatch on a task `decision` halt.
- `orchestrator/tests/route_test.py` (existing): `parse_call`'s `question`; `own(h)` for a task's and a story's
  `decision`; the release bound read from the reset line. `resume_test.py`: `history` returns the line with the Board's
  run and digest. `dispatch_test.py`: the four task prompts get `{board_call}`.
- Shell, the controller: o23 (f: a `board` call with a question convenes five lenses and is released; the rerun carries
  the call and its halt goes to the maintainer; g: a task `decision` halt dispatches the build manager).
  Each new `# guard:` line names its case.

## Rollout / rollback

Projects get `convene.py` and the card's lens table on upgrade; nothing runs it until a session does. Specter's factory
gets the Board on the next release. No config key. No installer change. Rollback: revert the task PR; the controller's
shell lines go with it.

## Proof ([REQ-V480-08])

The kit tool decides one real open question of this repo in a session, posted on its issue; the eval counts
the five dispatches and names what the session still did by hand. The factory path is shown by G6 with a fake
dispatch: no factory runs on specter, and a real Board-rung halt elsewhere cannot be planted.

## Spec and doc impact ([REQ-V480-07])

`kit/roles/README.md` (Seat today), `kit/roles/board.md` (seat line, Lenses table, Inputs and outputs),
`kit/playbooks/escalate.md` (step 4, Until the code lands), `orchestrator/prompts/manager.md` (the question, hand-off
options), `orchestrator/prompts/builder.md`, `planner-fix.md`, `passlist.md` and `inspector.md` (`{board_call}`),
`kit/docs/org-chart.html`, `docs/design/docs_diagrams.py` (ROSTER) and the chart it renders, `docs/reference.md` (the
tool's modes), `orchestrator/README.md`, `CHANGELOG.md`.
