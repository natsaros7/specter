# Eval 2026-12-18: v265 live proof, a docs-only task gated by what it changed (#669)

REQ-V265-08 asks for a factory run of a docs-only task on the dogfood mirror that gates each round with the scoped set, the
rounds' rows and times against run 9's 13.5 min, the scope line of every task PR of this story, the first scoped merge's
transcript, and the story tip's full block.

**Verdict: met.** The mirror's card (dogfood#52, feature `v266-docs-relative-links`, 2 docs tasks) ran 2 task rounds of 5 s each,
on 2 of 5 rows, 0 fix rounds, against run 9's 62 min and three 13.5 min rounds. Both task PRs merged at the bar with provenance
`scoped: 2 of 5 rows`. The story tip gated every row, unscoped, green: `- verdict: ready (5 passed)`, no `- scope:` line.
The live run found two faults, both fixed in this story before the proof closed: #681 (inline code read as a link, #683) and
the own-table sweep failing on an installed copy's `.claude/` files (#685).

## Setup

| Item | Value |
|---|---|
| Orchestrator under test | `story/gates-by-impact/integration`: `f875f64` for runs 1 to 3 (tasks 1 to 4, 6, v263), `12c9d77` (with task 7, #685) for run 4 |
| Mirror `main` | `bd59866` (runs 1, 2), `404f436` (run 3, rebuilt from `f875f64`), `530e5e6` (run 4, rebuilt from `12c9d77`); each pushed with a `-s ours` merge over the last main |
| Mirror story branch | `orch/v266-docs-relative-links/integration`: main merged in before run 3 (`f21d601`) and run 4 (`8678f90`) so the base holds the fixed kit |
| Card | dogfood#52: broken relative links in `docs/retro/...` and `docs/design/factory-v2/...`; story PR dogfood#54, spec PR dogfood#53 |
| Runtime | container, `factory` Colima profile (10 CPUs, 18 GiB); `gate_cpus` 10, boxes 2 CPUs and 4g, lean runners (v263) |
| Config | `~/.specter-run/v265-live/config.json`; spend cap 10 USD |
| Holds at start | dogfood#10, #11, #14, #15 (other features, left as they are) |

## Controller runs

| Run | rc | Wall | What it did |
|---|---|---|---|
| line-1 | 0 | 172 s | picked #52; the spec station wrote spec PR dogfood#53 (3 tasks: 2 docs, 1 story task); the session merged it on the maintainer's login |
| line-2 | 1 | 129 s | task 1: the round was 5 s, on 2 of 5 rows, then G4 red: `spec_lint` read a link inside the Inspector's inline code as broken (#681). Then the Builder said the pass list was not its to edit and wrote "Decision needed: None for this task.", which the parser took as a decision (#673): held at the board rung, dogfood#55 |
| line-3 | 1 | 1006 s | after #683 and a rebuilt mirror (hold #55 cleared): tasks 1 and 2 merged at the bar (table below); the story-end tip gate at `a4172f9` was red on G3 (#685); held at the build rung, dogfood#52 |
| line-4 | 0 | 762 s | after #685, a rebuilt mirror and the hold cleared: the story end alone, the tip gate at `8678f90` green, the story PR dogfood#54 waiting on final review |

## Rounds

| Task | Run | Fix rounds | Gate round | Scope line | Verdict | Task run | Cost |
|---|---|---|---|---|---|---|---|
| mirror task 1 (PR dogfood#56) | line-3 | 0 | 5 s | `3 changed paths since f21d601; 2 of 5 rows` | ready (2 passed, 3 out of scope) | 2 min 14 s | 0.29 USD |
| mirror task 2 (PR dogfood#57) | line-3 | 0 | 5 s | `3 changed paths since 7116a33; 2 of 5 rows` | ready (2 passed, 3 out of scope) | 2 min 12 s | 0.31 USD |
| run 9, v260 dogfood#42 task 2 (docs-only, the baseline, #653) | | 2 and a Planner | 3 rounds of 13.5 min | none | escalated | 62 min | 0.86 USD |

G1 and G4 ran in the container (1 s and 0 s of the 5 s); G2, G3 and G6 were skipped. The first gate round of line-2 was also 5 s,
on the same 2 rows (G4 red for #681). Total spend of the story's runs: 1.13 USD (the local journals since `START`).

## The story's own task PRs

| Task PR | Gated with | Scope line | Merged at the bar, provenance |
|---|---|---|---|
| #671 (1) | no `--scope` (the bar could not read one yet) | none | PASS |
| #674 (2) | no `--scope` | none | PASS |
| #675 (3, the column in the rules) | `--scope` the story tip | `every row (rules change .specs/steering/spec-rules.md)` | `scoped: 5 of 5 rows` |
| #676 (4) | `--scope` the story tip | `12 changed paths since e21107d; 4 of 5 rows` (G2 skipped) | `scoped: 4 of 5 rows` |
| #683 (6, #681) | `--scope` the story tip | `every row (rules change kit/scripts/spec_lint.py)` | PASS |
| #685 (7, #669) | `--scope` the story tip | `3 changed paths since f875f64; 4 of 5 rows` (G2 skipped) | PASS |

The first scoped merge, #676, at the bar:

```text
provenance: PASS #676: reviewed and gated at the head 40c1736216fb25b51dd6a82741d91c816415ada9; scoped: 4 of 5 rows; merge it with: gh pr merge 676 --match-head-commit 40c1736216fb25b51dd6a82741d91c816415ada9
merge_bar: merged #676 at 40c1736216fb25b51dd6a82741d91c816415ada9 into story/gates-by-impact/integration
merge_bar: deleted the remote branch story/gates-by-impact/task-4
```

## The mirror's story tip (unscoped, REQ-V265-04)

The factory's tip gate, in the gate container, on a fresh export of the tip:

| Tip | G1 | G2 | G4 | G3 | G6 | Result |
|---|---|---|---|---|---|---|
| `a4172f9` (line-3) | 0 s | 0 s | 1 s | red after 15 s: own-table sweep, 4 tracked `.claude/` files unclaimed | 628 s | not ready; #685 |
| `8678f90` (line-4) | 0 s | 0 s | 1 s | 107 s | 700 s | `- verdict: ready (5 passed)`, no `- scope:` line |

```text
### Gates
- G1 Shell syntax of every shell file, and hygiene: pass (G1 rc=0)
- G2 Example specs lint and citations: pass (G2 rc=0)
- G3 Selftest: pass (G3 rc=0)
- G4 Specter's own specs and README: pass (G4 rc=0)
- G6 Orchestrator selftest: pass (G6 rc=0)
- started at: 8678f90
- commit: 8678f90
- verdict: ready (5 passed)
```

The tip gate ran every row on purpose: scoping stops at the task PR. The specter story tip's own full block is on the story PR.

## Step-ins

| What | Why | By whom |
|---|---|---|
| picked #52 and merged spec PR dogfood#53 | the maintainer's seats | session, on the maintainer's login (#76) |
| #681 fixed (#683); mirror rebuilt, main merged into the story branch, hold dogfood#55 cleared | line-2 held on a spec_lint false positive | session at the board rung |
| #685 merged; mirror rebuilt, main merged into the story branch (`8678f90`), `specter:escalated` removed from dogfood#52 with a why-comment | line-3's tip gate was red on the own-table sweep | session at the board rung |

The story's own fixes are findings the live run paid for; no orchestrator code was changed during a run.

## Findings

1. **The scope pays off where the round was the cost.** A docs-only task's gate round is 5 s on 2 rows, against 13.5 min on 5. The
   task run is 2 min 13 s end to end.
2. **The story tip is now the slow step.** G6 took 628 s and 700 s in the factory's tip-gate container; the same rows by hand
   through `gates.py --head` took about 107 to 160 s (v265 notes). Not caused by this story; a lead for #656.
3. **An inline code span quoting a link read as a link** (#681, fixed in #683): the Inspector quoted `[R1 run 1](...)` in inline
   code. `spec_lint.broken_links` now strips inline code as it strips fenced blocks.
4. **The own-table sweep assumed specter's tree** (#685): an installed copy tracks the installer's `.claude/` files, which no
   Runs-on glob claims. They are now an intended fallback by prefix and still run every row.
5. **"Decision needed: None for this task." is read as a decision** (#673): filed as #673, not fixed in v265; it cost the board-rung step-in
   after line-2.

## Evidence

Journals in `~/.specter-run/journal/`: `20261218T090129-63547` (line-2, task 1), `20261218T094532-19592` (line-3, task 1 and
the tip gate), `20261218T094826-22392` (task 2), `20261218T105710-13009` (line-4: tip_gates, story_end). Run summaries and the
notes in `~/.specter-run/v265-live/` (`summary.txt`, `notes.md`); the tip gate output of line-4 is
`~/.specter-run/work/20261218T105710-13009/gates-8678f9030eac.out`. The step-by-step log is on specter#669.
