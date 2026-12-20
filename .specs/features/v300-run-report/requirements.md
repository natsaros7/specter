# v300 Run report: every run's table and totals come from its journals, through one kit script — Requirements

Status: Proposed 2026-12-20 (Q1 to Q6 decided by the planner on the maintainer's delegation, #686; see design.md Decisions)
Tracker: #401 (run report totals from the journals for every run; retro 4, pain 4, repeating retro 2's #158). Part of v1
(#686), its item 4: "Measurement #401 (run totals: delivered/attempted, $ and minutes, halts by cause)." Its
first-real-repo item measures "delivered/attempted, review minutes per PR and halts by cause".
Branch `spec/v300-run-report`; story branch `story/run-report/integration`, cut from `main` at `a6c1f8c` or later.
Size S: one script moved into the kit and taught four journal shapes, one trimmed fixture, three doc edits.

## In short

| | Today (`a6c1f8c`) | After v300 |
|---|---|---|
| Where the tool is | `examples/acme-shop/eval/report_table.py`, documented for acme runs only | `kit/scripts/report_table.py`, installed in every project as `.specs/kit/scripts/report_table.py` |
| Wall time | `task_start` to `pushed` or `escalated`: misses the reconcile before, the PR open after, and a held start (n/a) | the run's start (the time in its run id) to its last journal line |
| A held start | counted as an escalation | a row of its own, counted as a hold |
| An organizer run | a row named by its run id, "stopped" | a row named `organizer`, its spec-station dispatches and cost in the totals, its holds counted |
| Rungs and causes | not shown | a Rung and a Cause column; totals by rung and by cause; a seat's release shown |
| R3 run 2 | totals typed by hand (a wrong 62 min 29 s, fixed to 61 min 32 s in review) | `13 dispatches, 7.656 USD exact`, `2 escalations, 1 hold`, `total wall 61 min 22 s`, printed and pinned |
| Run recipe and report brief | an inline Python cost sum; nothing says where numbers come from | one command; "type no number the tool does not print"; a reader claim names its source or says "not measured" |

## Why

Read at `a6c1f8c` (main, 2026-12-20).

- **The tool exists but only for acme.** `examples/acme-shop/eval/report_table.py` (198 lines at `a6c1f8c`, moved by this
  feature) prints a per-task table and exact totals from `<state>/journal/<id>.jsonl`, with capped reads, no execution and
  control characters stripped. Only `examples/acme-shop/eval/README.md` (step 6) tells anyone to run it; the R3 recipe
  (`tests/live/factory/README.md` since v310, section 6 "After the run") sums cost with an inline `python3 -c` and says nothing of
  wall time, dispatches or escalations.
- **Hand totals were wrong.** The R3 run 2 report (`docs/evals/2026-12-04-specter-r3-run2.md`) first summed the wall to
  62 min 29 s, which no source holds; review fixed it to 61 min 32 s (commit `407c92e`, #394). The same review found two
  reader claims no timed read backed (#401).
- **Run on R3 run 2's four journals today, the tool disagrees with the report.** `report_table.py ~/.specter-run
  20261204T125612-22141 20261204T125711-22914 20261204T134342-67082 20261204T140919-92667` prints 13 dispatches and
  7.656 USD (the report's numbers), but 3 escalations (the report: 2 escalations and 1 hold) and a total wall of
  59 min 54 s with the held start at n/a: `task` (in the moved file, lines 99-125 at `a6c1f8c`) times `task_start` to the
  first `pushed` or `escalated` line, and a held start has no `task_start`.
- **The report's 61 min 32 s is the driver's clock, not the journal's.** The R3 driver (`one.sh`, local) wrote each
  process's wall to `summary.txt`: 17, 2562, 996 and 117 s. The journals hold the process start (the run id is
  `YYYYMMDDTHHMMSS-pid` in UTC, `orchestrator/specter_run.py#main`, `orchestrator/organize.py#main`) and each line's
  `ts` (`orchestrator/core.py#Journal`). From the run id to the last line they give 14, 2559, 994 and 115 s, so 61 min
  22 s. The other 10 s fall outside the journal's span (driver clock, 1 s resolution): about 1 s of interpreter start-up
  before `main` makes the run id, and 1 to 2 s after the last line, per process.
- **The journals now say more than the tool reads.** v280 writes `kind`, `rung` and `cause` on every `escalated` line
  (`orchestrator/escalate.py#escalate`); a seat's release writes `released` (`orchestrator/route.py#release`); the organizer
  writes `organize_held` with `rung` and `cause` (`orchestrator/organize.py#hold`) and `story_released`
  (`orchestrator/organize.py#released`), and its spec station writes `dispatched` and `usage` lines into the organizer's own
  journal (local journals `20261218T140443-35677`, `20261218T143257-87320`). A held start is reconcile row 2
  (`orchestrator/resume.py#escalation_row`): a `reconciled` line with `row` 2, then `escalated`, and no `task_start`. Other
  halts at reconcile (rows 5, 9 and 10, an infra error; `orchestrator/resume.py#resume`) also leave an `escalated` line
  with no `task_start`, and they are escalations, not holds. The tool reads none of these fields: it counts an
  organizer run's cost but labels it by its run id as "stopped", and misses its holds and its seat's release.

## User story

As the maintainer, I want one command that prints any factory run's per-task table and totals (dispatches, cost, wall
time, deliveries, escalations, holds, rungs and causes) from its journals, so that a run report states numbers, not
claims, and I can judge whether the factory is efficient.

## Requirements

Terms: **a journal** is `<state>/journal/<id>.jsonl`, one per process. **A task run** is a journal with a `task_start`
line; **a held start** is a journal with no `task_start` whose `escalated` line follows a
`reconciled` line with `row` 2; **an organizer run** is a journal with
an `organize_` line (and no `task_start`). **A run's start** is the UTC time in its id when the id is
`YYYYMMDDTHHMMSS-<pid>`, else its first parsed line's `ts`; **its end** is its last parsed line's `ts`. **An escalation** is
any other `escalated` line (a task run's, or a reconcile halt's before any `task_start`); **a hold** is a held start's `escalated` line or an `organize_held` line.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V300-01] | **The report tool ships in the kit.** `report_table.py` SHALL move with `git mv` to `kit/scripts/report_table.py` and its fixture to `tests/fixtures/report-table/`, stdlib only, Python 3.8 clean, with today's untrusted-data rules (reads capped, nothing executed, a run id refused unless it matches its pattern, control and bidi characters stripped from every printed value). It SHALL name no repo path outside the kit and fit hygiene with no `long_lines` entry; `examples/acme-shop/eval/README.md` SHALL point at the kit copy. | G3 section 31 passes with only its `RT` and `FX` paths changed (task 1 diff); its hostile-journal cases pass unchanged through task 2; `git grep -n "eval/report_table"` outside dated records (`.specs/features/`, `docs/retro/`, `docs/evals/`, `docs/reviews/`, `CHANGELOG.md`) prints nothing; `sh tests/gates.sh --docker --only G1` exits 0 with the `examples/acme-shop/eval/report_table.py` key gone from `.specs/spec-kit.json`; `sh tests/acme-build.sh --docker` exits 0. |
| [REQ-V300-02] | **Every journal is a row, and wall time spans the whole run.** The tool SHALL print one row per journal given: a task run as `<feature> <n>`, a held start as `held start (<id>)` with outcome `held (<category>)`, any other journal with an `escalated` line and no `task_start` as `<id>` with outcome `escalated (<category>)`, an organizer run as `organizer (<id>)` with outcome `released` (a `story_released` line after its last `organize_held`), `held`, `staged`, `idle` (only `organize_skip` lines) or `stopped (no end line)`. Each row's wall SHALL be its end minus its start, and its dispatches (`dispatched` lines) and cost (`usage` costs) SHALL count in the totals whatever kind of run wrote them. `--since` SHALL compare a run's start. | G3 section 31: the acme-shaped fixture's rows print the walls from run start to last line; a held-start journal (`reconciled` row 2, then `escalated`) prints `held start (<id>)`, `held (decision needed)` and a wall; a journal with `reconciled` row 10, then `escalated`, and no `task_start` prints `escalated (<category>)` and counts as an escalation, not a hold; an organizer journal with `organize_held` then `story_released` prints `released`, one with only `organize_skip` lines prints `idle`; an organizer journal with one `dispatched` and one `usage` line prints its row and adds 1 dispatch and its cost to the totals; `--since` keeps a held start newer than the given time. |
| [REQ-V300-03] | **Escalations, holds, rungs and causes are counted, deliveries too.** Each row SHALL show a Rung (the `rung` of its `escalated` or last `organize_held` line, followed by ` → released` when a `released` or `story_released` line follows it) and a Cause (the line's `cause`), `n/a` when the field is absent. The totals SHALL say `<P> of <A> tasks delivered` (A: task runs; P: task runs with a `pushed` line whose `draft` is not true), `<E> escalation(s), <H> hold(s)`, both nouns singular at 1, the escalations and holds counted by rung and by cause, and how many a seat released. Every printed field goes through the same stripping. | G3 section 31: an escalated line with `rung` and `cause` and a later `released` line prints `build manager → released` and `spec`; an organizer hold prints its rung and cause; a draft push is not delivered; the by-rung and by-cause lines add up to E + H; a rung holding an ESC byte or a bidi override prints neither. |
| [REQ-V300-04] | **R3 run 2 is reproduced from its journals and pinned.** Trimmed copies of the four R3 run 2 journals SHALL sit in `tests/fixtures/report-table/journal/` under their real ids, each line keeping only `event`, `ts` and the fields the tool reads (design.md Fixture). Run on them, the tool SHALL print `13 dispatches, 7.656 USD exact`, `1 of 3 tasks delivered`, `2 escalations, 1 hold, total wall 61 min 22 s.`, and rows `held start (20261204T125612-22141)` (0 min 14 s), `v110-quality 8` (42 min 39 s, 5.987), `v100-memory 3` (16 min 34 s, 1.479) and `v130-r3-run1 4` (1 min 55 s, 0.190). | G3 section 31 pins each string, and runs the privacy grep below on the trimmed journals: it prints nothing; the same command on the untrimmed local journals prints the same table but for the run 1 feature's name (PR transcript). |
| [REQ-V300-05] | **Numbers in a run report come only from the tool.** The R3 recipe's section 6, the kit's retro playbook (its inputs) and acme's eval README SHALL give the command (`--since` the run's `START` time for the recipe) and say: type no number the tool does not print; a sentence about a reader or a human names its source (a timed read, a log line) or says "not measured". The recipe's inline cost sum SHALL go. `docs/reference.md` SHALL list the script. | `git grep -n "total_cost_usd" tests/live/factory/README.md` prints nothing; `git grep -n "not measured"` finds the three files; `python3 tests/org_check.py --root . --config orchestrator/config.example.json` and `python3 tests/docs_check.py` exit 0 (no specter-only path in a kit paragraph without "not installed"). |

The privacy grep of REQ-V300-04 (plain `|` in ERE; a table cell's `\|` would match nothing and pass vacuously):

```sh
grep -rE '/Users/|/home/|"(output|cmd|message|bash|work|config|path)"' tests/fixtures/report-table/journal/2026*
```

## Out of scope

- **The driver's extra seconds.** A `run_end` journal line at exit would close only the tail (1 to 2 s a process); the
  ~1 s of start-up before the run id stays outside any journal. A guarded orchestrator change for a 0.3 percent gap
  (design.md Q2); past journals would still need this rule.
- **Halt causes on pre-v280 journals.** R3 run 2's lines have no `rung`, `kind` or `cause`: those rows print `n/a`, and
  the rungs in its report stay what its issues said.
- **Red-then-green for other test runners.** The tool-use section keeps its Maven patterns; other stacks print
  `not shown` (design.md Q6).
- **Review minutes per PR and a halt-cause field on stops** (#686 items 3 and 4): review minutes are not in any journal;
  `stopped` lines carry no cause today.
- **Rewriting past reports.** `docs/evals/2026-12-04-specter-r3-run2.md` stays as written; the next report is seeded from
  the tool.

## Open decisions

None. Q1 to Q6 in design.md were decided on the maintainer's delegation (#686).
