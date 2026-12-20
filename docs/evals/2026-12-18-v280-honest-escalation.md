# Eval 2026-12-18: v280 live proof, honest escalation on a scratch copy of specter (#686)

REQ-V280-08 asks for one live run on a scratch copy of specter. The run had to show three things:
- a spec with design Touches for every buildable task;
- a story hold that reaches a seat;
- a cause on every `escalated` and `organize_held` line.

Verdict: met. The picked card went from spec to a filled story PR (closed unmerged after the run, recipe section 5). Spend was $1.62.

On the way the run hit one spurious Board halt. It was caused by two factory defects: one was already fixed on another story (specter#683), and the other is fixed in this story. A forced tip-gate timeout showed both:
- the build-manager seat releasing the close stage, with its reasoning recorded;
- the one-release bound sending the second timeout to the Board with no seat.

## Setup

| Item | Value |
|---|---|
| Orchestrator under test | `583ed70`, the tip of `story/honest-escalation/integration` (tasks 1 to 6a merged). As in v210 and v265, this deviates from recipe section 1 (which runs from `main`), because v280 is not on `main` yet. |
| Scratch copy `main` | the sandbox from `583ed70` (`eeb97fc`), merged `-s ours` over the scratch copy's main and pushed as an admin fast-forward (`74ac5e0`) |
| Card | the card: `kit/docs/pipeline.md:28` and `kit/docs/model-routing.md:31` (line numbers before this story) still said "the orchestrator still stops every halt for the human". It is kit tier. The session picked it on the maintainer's delegation (#76). |
| Prep | the v265 card (the v265 proof's story, final review) was unpicked so the organizer took the new card; its port is on specter#669 |
| Holds at start | four escalation issues of earlier runs (older features), left as they were; none was this card's |
| Runtime | container, `factory` Colima profile, `specter-box:0.2` present |
| Config | the v265 run's: platform repo the scratch copy, bot `nikos-factory`, `gate_cpus` 10, boxes 2 CPU / 4g. `timeout_s` 180 for line-4 and line-5 only (default 2700 otherwise) |

## Controller runs

| Run | rc | Wall | What it did |
|---|---|---|---|
| line-1 | 0 | 201 s | wrote the spec for the card (feature `v281-halt-docs`, 2 tasks), opened the spec PR, waited on spec approval |
| line-2 | 1 | 132 s | task 1: pass list and builder-0, then halted `decision` (cause spec, rung board): the builder's "Decision needed" read "None for the kit text. ..." |
| line-3 | 3 | 1084 s | task 1 rerun: 0 fix rounds, gates green, review clean, the task 1 PR merged at the bar (provenance PASS at `a99719a`). Stage close: tip gate green at `1e476d1` (about 12 min), then STOP (session) before the post |
| line-4 | 0 | 243 s | close with `timeout_s` 180: tip gate timed out, story held, build-manager seat consulted, call `release`, `story_released` |
| line-5 | 1 | 209 s | close again: tip gate timed out, held at the Board with no seat ("a seat released this story stage once") |
| line-6 | 0 | 713 s | close with the default timeout: tip gate green, the story PR filled and waiting on final review (closed unmerged after the run) |

## The three things REQ-V280-08 asks for

| Ask | Seen |
|---|---|
| Design Touches for every buildable task | `design.md` `### Task 1`: "**Touches:** `kit/docs/pipeline.md` (line 28), `kit/docs/model-routing.md` (line 31)". Task 2 (the story PR) has no edits and no Touches bullet, which the check allows. No gates-only task. |
| A story hold reaches a seat | line-4: `organize_held` (cause environment, rung build manager), then `manager_call` (seat build-manager, call release, valid) and `story_released` (stage close), 35 s from hold to release |
| A cause on every `escalated` and `organize_held` line | 3 of 3 (table below) |

| Run | Event | Kind or step | Cause | Rung (journal) | Rung (posted) |
|---|---|---|---|---|---|
| line-2 | `escalated` | `decision` | spec | board | board |
| line-4 | `organize_held` | tip gate timeout | environment | build manager | build manager, seat released it |
| line-5 | `organize_held` | tip gate timeout | environment | build manager | board (release-once) |

The seat's record, as posted on the card (unverified agent text, verbatim; its story #58 is the scratch copy's card, not specter's):

```text
Decision: Rerun the close stage of story #58 once after a gate timeout
The call: Release, so the close stage reruns once from a fresh start with the full gates unchanged.
Why: The story changes two sentences in two kit docs and no code, so a hang in the gates points to the runner, not the change;
the gate output file was not readable from this seat, and a fresh run is the cheapest way to tell a passing fault from a real one.
Door: two-way
```

## Step-ins

| # | What | Why | By whom |
|---|---|---|---|
| 1 | merged the spec PR | the spec merge, the maintainer's step | session on the maintainer's login (#76) |
| 2 | carried specter#683 (inline-code links) on the scratch copy's `main` (`9b5ac44`), merged it into the story base (`b531b48`), and cleared the spurious hold | defect B below; the hold was spurious (defect A) | session in the Board seat |
| 3 | `touch ~/.specter-run/STOP` during line-3's tip gate | the organizer went from task 1 straight to close with the default timeout; a stop lets close rerun with the short one (plan) | session |
| 4 | `timeout_s` 180 for line-4 and line-5, then back to the default; cleared the Board hold on the card | the planned forced timeout; 180 s, not 60 s, because the seat's dispatch shares `timeout_s` | session in the Board seat |

## Factory defects found

| # | Defect | Effect | Fix |
|---|---|---|---|
| A | `escalation.NONE_ANSWER` accepted "None." but not "None for &lt;scope&gt;." | a builder that answered "no decision" halted as a Board decision (cause spec) | fixed in this story (task 6), with a test |
| B | `spec_lint` read link syntax inside inline code as a link | the pass list quoted a line holding a relative link, and G4 went red on `done-1.md` | specter#683 (v265), on `main` since #694; carried on the scratch copy for this run |
| C | the `organize_held` journal line gives the kind's own rung (build manager), while the post gives the routed one (board, release-once) | the journal under-reports a Board hold | follow-up #701 |
| D | a "Tasks held" comment on the card read "task 1: no escalated item found (rung unknown)" after the hold was cleared | noise on the story issue | follow-up #701 |

## Cost and re-gate

- Spend: $1.62 over 9 journals (spec station, pass lists, builders, review, seat).
- Task 1's PR was gated by the factory and merged at the bar. The story tip `1e476d1` was gated green twice in the gate container (line-3, line-6), with every row and no scope.
- The story's kit change (two sentences) is ported to specter in this story's task 6 PR. The scratch copy's spec folder `v281-halt-docs` stays on the scratch copy. Its story PR is closed unmerged (recipe section 5).
