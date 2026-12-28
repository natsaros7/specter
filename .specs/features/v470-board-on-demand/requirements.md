# v470 Board on demand: a written question, five lenses, one call or up to three options — Requirements

Status: Proposed 2026-12-28 (Q1 to Q4 open, see design.md Decisions)
Tracker: #371 (the on-demand board), seat 4 of #597 (fill the org chart's seats); part of #343, milestone 0.15.0.
Related, not folded in: #504 (escalation follow-ups: the analyst brief for every maintainer escalation), #332 (slice 2).
Size M to L: one kit script with two modes, the Board in the factory's routing, the call carried into the next run, the
seat's docs, and a proof. Tasks 2 and 3 touch `orchestrator/*` (guarded): delivered by hand. Task PRs go to `main` one
by one through the bar, as specter builds now (no story branch).

## Why

The Board's card (`kit/roles/board.md`) says any manager or the Organizer convenes it on a written question, one fresh
agent per lens weighs it, and it returns one call, or up to 3 options to the maintainer when the lenses split. None of
that runs in code. Its seat today is "retros only".

- **In the factory, every Board-rung hold waits for a person.** A seat's `board` call, a second halt after a seat's
  release, and every `decision` halt are posted held with `rung: board` (`orchestrator/route.py#route`,
  `orchestrator/escalation.py` RUNGS: `decision` goes straight to the Board). Nothing convenes the lenses, so the rung
  is the maintainer under another name. The one manager-tier rung a real run reached was a `decision` (#597 re-read,
  2026-12-27).
- **A release does not carry its reason.** A seat's release posts its record on the plan issue and the next run "starts
  fresh" (`route.py#release`); no dispatch of the next run reads the record. A decision on spec wording or a sandbox
  path would meet the same question again.
- **In sessions, the Board is hand-run every time.** Specter's own open questions were decided "by the controller on the
  maintainer's delegation" (v265, v270): one agent, no lenses, no tally. The escalate playbook's meeting (step 4) has no
  tool: the session writes five briefs from memory and reads five answers to find the call.

## Requirements

Terms: a **question file** is the convener's written question: a title line, the question in a few lines (what must be
decided, why now, what is at stake), the evidence, and 2 or 3 options, each `A.`, `B.` or `C.` on its own line with its
cost and risk, and one `Recommended: <key>` line. A **lens** is one of five views, in this order: planner, build,
inspection, operations, maintainer. A **vote** is one lens's answer: `## Vote` holding one option key or `maintainer`,
and `## Why` with its evidence; a `maintainer` vote also holds `Reason: goal change` or `Reason: reserved item`.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V470-01] | **A convene brief per lens.** `convene.py brief --question FILE --out DIR` SHALL write `DIR/lens-<lens>.md` for the five lenses: the Board's purpose, that lens's view (its row of the card's lens table), the question file quoted in a fence as data, the answer shape (`## Vote`, `## Why`, and `Reason:` for a `maintainer` vote), and the path its answer goes to (`DIR/lens-<lens>.answer.md`). A question file with fewer than 2 or more than 3 options, a repeated or unknown key, or no `Recommended:` line naming one of them SHALL exit 2 with one line and write nothing. | `tests/convene_test.py`: a valid question gives five briefs, each quoting the question and naming its answer path; 1 option, 4 options, a repeated key and a missing or unknown `Recommended:` each exit 2 and leave DIR empty. |
| [REQ-V470-02] | **The call is counted, not written.** `convene.py call --question FILE --answers DIR [--json]` SHALL read the five answers strictly (one `## Vote` with one key of the question or `maintainer`, a non-empty `## Why`, a listed `Reason:` on a `maintainer` vote; anything else is invalid) and decide by rule (design.md Q3): any valid `maintainer` vote, or fewer than 4 valid answers, or no option with 4 votes, goes to the maintainer; else the option with 4 or 5 votes is the call. It SHALL print the escalate playbook's decision record (Decided by: the Board, with the votes; Options weighed with each option's votes; The call; Why: each lens's one-line why, the dissent marked with its lens) or the escalation to the maintainer (the options ranked by votes, the convener's `Recommended:` breaking a tie, each lens's vote and why, the reason when a lens voted `maintainer`, and a quorum line when answers were invalid). `--json` SHALL print `call` (the key, or `maintainer`), `votes`, `invalid`, `reason` and the text. Exit 0 either way; exit 2 on a bad question file or a missing DIR. | `tests/convene_test.py`: 5 votes for A give the record with call A; 4 for A and 1 for B give call A and B's lens as dissent; 3 to 2 gives the escalation with A first; one `maintainer` vote with `Reason: reserved item` gives the escalation whatever the rest; 2 invalid answers give the escalation with the quorum line; a tie ranks the recommended option first; a `## Vote` holding two keys, an empty Why or a `maintainer` vote without a listed reason counts as invalid. |
| [REQ-V470-03] | **A seat convenes the Board with a written question.** In the factory, a seat's valid `board` call SHALL also carry `## Question for the Board` in the question-file shape. Where a seat can be consulted today (`route.py#routable`), the factory SHALL then run the five lenses, one dispatch each on `runners.planner` (deep, read-only, outside `max_dispatches`, as a seat is), and decide with the orchestrator's own `kit/scripts/convene.py call --json` run as an isolated child. A `board` call with no valid question, a lens dispatch that fails, or a child that fails SHALL post held at the Board rung as today, with a fixed note. The Board convenes at most once per task until a maintainer reset. | `orchestrator/tests/route_test.py` with a fake dispatch: a `board` call with a question dispatches five lenses and runs the child; a `board` call without one dispatches no lens and posts held at the Board; a second Board-rung halt of the same task dispatches no lens; the journal has `board_convened` with the votes and the call. G6 o23 (the controller) checks the dispatch count and the held post. |
| [REQ-V470-04] | **A Board call is carried into the next run** (design.md Q2). When the call is an option, the factory SHALL release the task as a seat's release does (the record as one bot comment on the plan issue, the plan row, `released` and a `reset` row `release`), with the record quoted masked as `escalation.section` quotes a seat's. The next run of that task SHALL give every dispatch the Board's record as a read-only input (`board-call.md`), read from that bot comment. A task released by the Board that halts again SHALL go to the maintainer with no seat and no Board. | `orchestrator/tests/route_test.py`: a Board call posts the release comment and writes the reset row; the next run's builder prompt names `board-call.md`, whose text is the posted record; a halt after a Board release posts held at the maintainer with no dispatch; a comment not by the bot is not read. |
| [REQ-V470-05] | **A split reaches the maintainer as up to 3 options** (#371's "3-options brief"). When the call is `maintainer`, the factory SHALL post held at the maintainer rung with the escalation `convene.py call` printed, quoted masked, under the existing held post. | `orchestrator/tests/route_test.py`: a 3 to 2 vote posts held at the maintainer, and the post quotes the ranked options and the recommendation. |
| [REQ-V470-06] | **`decision` halts get a convener** (design.md Q4). A `decision` halt SHALL go to the build manager's seat first (`escalation.py` RUNGS), which releases it, convenes the Board with a question, or sends it to the maintainer, as any seat call does. | `orchestrator/tests/route_test.py`: a `decision` halt dispatches the build manager seat; its `board` call with a question convenes the Board. o23 (the controller) checks the seat dispatch. |
| [REQ-V470-07] | **The seat is filled on paper too.** The roster's Seat today, `kit/roles/board.md`'s seat line and Inputs and outputs (the question file, the vote, the record), `kit/playbooks/escalate.md` step 4 and its "Until the code lands", the org chart and its generator SHALL say: convened by a seat in the factory and by `convene.py` in a session; retros as before. | `sh tests/gates.sh --only G4` exits 0; `grep -c "retros only" kit/roles/README.md` prints 0. |
| [REQ-V470-08] | **Proof.** The kit tool SHALL decide one real open question of this repo end to end in a session: a question file, five fresh lens agents, `convene.py call`, and the record or escalation posted on its issue. The factory path SHALL be shown by G6 with a fake dispatch. | `docs/evals/` gets a dated eval: the question, the five votes, the call, the issue link, the cost of the five dispatches, and what the session still did by hand. |
| [REQ-V470-09] | **Everything else stays as it is.** No new dependency; kit scripts stay Python 3.8 clean; the bar, the trust check and the gate container are reused, not changed; a seat's own `release` and `maintainer` calls are unchanged; every gate green. | `git diff --stat origin/main -- kit/scripts/pr_body.py kit/scripts/merge_bar.py kit/scripts/provenance.py orchestrator/build.py orchestrator/gatebox.py` is empty at each task's merge; the full gates exit 0 at every task head, run through `gates.py --head`. |

## Out of scope

- **Story holds at the Board rung.** A story stage held twice, or a story over budget, stays held for the maintainer as
  today. The Board deciding to go over a story budget needs a raised cap in code; that is a later story.
- **The Organizer convening the Board** (retros, ordering). Retros keep the retro board brief, by hand.
- **The analyst brief for every maintainer escalation** (#125 layer 2, in #504). Only a Board split gets the 3 options here.
- **Lenses that run tools or read the repo beyond their brief.** A lens reads the question and the evidence it quotes,
  as a seat reads its brief.
