# v300 Run report — Design

One move and one widening. **Move** `report_table.py` and its fixture out of the acme example into the kit and the test
tree, unchanged, with section 31 as the safety net. **Widen** what it reads: a run's wall from its run id to its last
journal line, held starts and organizer runs as rows of their own, the `rung`, `cause` and release lines v280 writes, and
deliveries; then pin R3 run 2's numbers on trimmed copies of its four journals. **Point** every report writer at it: the
R3 recipe, the kit's retro playbook and acme's eval README say numbers come only from its output.

Trust: tasks 1 and 2 touch `kit/scripts/*` and `tests/*` (the trust row), task 1 also `examples/acme-shop/eval/` (G5 must
run, once: every acme edit is in task 1) and `.specs/spec-kit.json` (one hygiene key removed: a rules change, on the reserved list): **built by hand on deep,
reviewed deep**. Task 3 touches `tests/live/factory/README.md` (trust row: built by hand and reviewed deep, autonomy.md
Tiers), `kit/playbooks/retro.md` and `CHANGELOG.md`. The factory builds none of it: every task names a
trust path.

## Depends on (by name, not re-specified)

| From | What this story reads | Used by |
|---|---|---|
| `orchestrator/core.py#Journal` | The journal line: `ts` (UTC, 1 s) and `event`, written by every station | task 2 |
| `orchestrator/specter_run.py#main`, `orchestrator/organize.py#main` | The run id: `YYYYMMDDTHHMMSS-<pid>`, UTC, made at process start | task 2 |
| `orchestrator/escalate.py#escalate` | The `escalated` line: `category`, `kind`, `rung`, `cause` (v280) | task 2 |
| `orchestrator/route.py#release`, `orchestrator/organize.py#released` | `released` and `story_released`: a seat let a halt through | task 2 |
| `orchestrator/organize.py#hold` | `organize_held` with `rung` and `cause` | task 2 |
| `orchestrator/resume.py#escalation_row`, `orchestrator/resume.py#resume` | A held start: `reconciled` row 2, then `escalated`, no `task_start`; the other reconcile halts (rows 5, 9, 10, infra) are escalations | task 2 |
| `orchestrator/board_model.py#ts` | The timestamp parser the tool's copy matches | task 2 |
| `kit/scripts/hygiene.py#check` | 160-character lines; the `long_lines` key goes with the old path | task 1 |

## Approach

| Piece | Where | REQs |
|---|---|---|
| The move | `git mv` of the script and `fixtures/report-table/`; section 31's two paths; acme README step 6; the hygiene key | [REQ-V300-01] |
| Rows and wall | `report_table.py` `task` (renamed `row`): kind of journal, start, end | [REQ-V300-02] |
| Rung, cause, deliveries | two columns; the totals block | [REQ-V300-03] |
| R3 pin | four trimmed journals; section 31 cases | [REQ-V300-04] |
| Numbers from the tool | `tests/live/factory/README.md` §6, `kit/playbooks/retro.md`, `examples/acme-shop/eval/README.md`, `docs/reference.md` | [REQ-V300-05] |

### The move ([REQ-V300-01], Q1 a)

`git mv examples/acme-shop/eval/report_table.py kit/scripts/report_table.py` and `git mv
examples/acme-shop/eval/fixtures/report-table tests/fixtures/report-table` (the now-empty `fixtures/` goes). Inside the
script only: the four lines over 160 characters wrapped, the docstring's usage line made `python3
.specs/kit/scripts/report_table.py <state-dir> ...` (state dir: the factory's, `~/.specter-run` by default), and the
`ts`/`num` comment no longer naming `orchestrator/`. Section 31 changes its `RT` and `FX` lines only; every other line of
it passes as it is, which is the characterisation. `.specs/spec-kit.json` loses the `long_lines` key of the old path (a
stale key fails hygiene). acme's eval README step 6 gives `python3 kit/scripts/report_table.py ~/.specter-run <run-id>...`
from specter's root, with the two rules (Numbers from the tool): every acme edit lands in this task, so G5 runs once.

### Rows and wall ([REQ-V300-02], Q2 a, Q4 a)

`row(state, rid)` replaces `task`. Start: `datetime.strptime(rid.split("-")[0], "%Y%m%dT%H%M%S")` in UTC when `rid`
matches `\d{8}T\d{6}-\d+` and parses (a `ValueError`, such as month 13, falls back) to a year in 2000-2100, as `ts()`
bounds it; else `ts` of the first parsed line; end: `ts` of the last parsed line with one; wall = end −
start, `n/a` when either is missing or the wall is negative. The kind decides the label and outcome:

| Kind | Feature task | Outcome |
|---|---|---|
| task run (`task_start`) | `<feature> <n>` | `pushed`, `pushed draft`, `escalated (<category>)`, else `stopped (no end line)` |
| held start (no `task_start`; `escalated` after a `reconciled` line with `row` 2) | `held start (<id>)` | `held (<category>)` |
| reconcile halt (no `task_start`; any other `escalated`) | `<id>` | `escalated (<category>)`, counted as an escalation |
| organizer run (an event starting `organize_`) | `organizer (<id>)` | `released` when `story_released` follows the last `organize_held`, else `held` with an `organize_held` line, else `staged` with an `organize_stage` line, else `idle` with only `organize_skip` lines, else `stopped (no end line)` |
| anything else | `<id>` | `stopped (no end line)` |

`--since` filters on the start, so a held start (no `task_start`) is kept or dropped like any run.

### Rung, cause, deliveries ([REQ-V300-03], Q4 a)

The table becomes `| Feature task | Outcome | Rung | Cause | Tier / human | Ready | Dispatches | Fix rounds | Wall | Cost
(USD) |`. Rung and Cause read the escalation line of the row (its `escalated` line, or its last `organize_held`); ` →
released` follows the rung when a `released` or `story_released` line comes after it; `n/a` for a missing field or no such
line. Every value goes through `clean`. The totals block:

```
**Totals: <D> dispatches, <C> USD exact (sum of the unrounded `usage` costs, not of the rows above), <P> of <A> tasks delivered over <G> goals, <E> escalation(s), <H> hold(s), total wall <W>.**

- by rung: <rung> <count>, ... (sorted by rung; `n/a` for lines without one)
- by cause: <cause> <count>, ...
- released by a seat: <R>
```

Both counts take the singular at 1 (`1 hold`, `2 escalations`), as the tool already does for escalations. A delivered task is a task run with a `pushed` line whose `draft` is not `true`; a goal is a delivered task's feature. The
wall note under it says: from the run's start (the time in its run id, else its first line) to its last journal line; the
process runs a few seconds past its last line, which no journal holds. Splitting `main` into the table, the totals and the
tool-use section keeps each function under hygiene's 80 lines.

### R3 pin and the fixture ([REQ-V300-04], Q3 a)

The four local journals hold the maintainer's home path (`run_setup.config`, `task_start.work`, `pr.path`), gate and
preflight output, commit messages, Bash command lists and egress hosts. The fixture keeps every line, so the last `ts` is
the real one, trimmed to:

| Event | Kept fields |
|---|---|
| every line | `event`, `ts` |
| `task_start` | `feature` (the trim writes R3 run 1's feature as `v130-r3-run1`, the folder v310 renamed), `n` |
| `dispatched` | `role` |
| `usage` | `role`, `total_cost_usd` |
| `commit` | `round` |
| `reconciled` | `row` |
| `tier` | `tier` trimmed to `{tier, human}` |
| `escalated` | `category`, `round`, `reason` (two public strings: the hold text and `gates still red after 2 fix rounds` / `trust path touched: orchestrator/README.md, orchestrator/specter_run.py`) |
| `pushed` | `draft` |
| `tools` | `role`, `dispatch`, `counts`, `denials` as that many `{}` |

The one-off trim runs once, by hand, in the task's PR transcript, with the untrimmed run of the same command beside the
trimmed one: the same table but for the run 1 feature's name. Of the kept fields, only that `task_start.feature` holds the deleted mirror's name (checked at `ae6bc26`). No `runs/` folder is copied, so Ready prints `n/a` and the tool-use rows print `not shown`.
Expected rows and totals (computed at `a6c1f8c` from the local journals):

| Feature task | Outcome | Dispatches | Fix rounds | Wall | Cost (USD) |
|---|---|---|---|---|---|
| held start (20261204T125612-22141) | held (decision needed) | 0 | 0 | 0 min 14 s | 0.000 |
| v110-quality 8 | pushed | 7 | 2 | 42 min 39 s | 5.987 |
| v100-memory 3 | escalated (gates red after the cap) | 4 | 2 | 16 min 34 s | 1.479 |
| v130-r3-run1 4 | escalated (trust or security tripwire) | 2 | 0 | 1 min 55 s | 0.190 |

Totals: 13 dispatches, 7.656 USD, 1 of 3 tasks delivered, 2 escalations, 1 hold, total wall 61 min 22 s; by rung `n/a 3`,
by cause `n/a 3` (pre-v280 lines). The report's 61 min 32 s is the driver's `summary.txt` (17 + 2562 + 996 + 117 s);
the 10 s fall outside the journal's span (driver clock, 1 s resolution): about 1 s of start-up before each run id and
1 to 2 s after each last line. Section 31 pins the full phrase `2 escalations, 1 hold, total wall 61 min 22 s.`

### Numbers from the tool ([REQ-V300-05], Q5 a)

- `tests/live/factory/README.md` §6: the cost one-liner becomes `python3 kit/scripts/report_table.py ~/.specter-run --since
  "$(date -u -r <run>/START +%Y-%m-%dT%H:%M:%SZ)"`, pasted as the report's table and totals; then the two rules.
- `kit/playbooks/retro.md` Inputs: run journals through `python3 .specs/kit/scripts/report_table.py <state-dir> --since <iso>`
  and the two rules (no specter-only path named).
- `examples/acme-shop/eval/README.md` step 6: the kit path and the two rules (task 1, so G5 runs once).
- `docs/reference.md`: one line beside the other kit scripts.

The two rules, in these words: "Type no number the tool does not print. A sentence about a reader or a human names its
source (a timed read, a log line, a comment) or says \"not measured\"."

## Decisions

### Q1 Where does the report tool live?
- a: `kit/scripts/report_table.py` — the issue's title; every lesson ships in the kit; any repo the factory runs on has it at `.specs/kit/scripts/`; it keeps its own `ts`/`num` copy, since a kit script cannot import the orchestrator.
- b: An orchestrator subcommand (`specter_run.py report`) — reuses `board_model.ts` and the state dir; not installed, where the journals are; a guarded path, and the issue asked for the kit.
- c: Leave it in acme and add a specter copy — two copies that drift, the cause of #401.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q2 What is a run's wall time?
- a: From the time in its run id (else its first line) to its last journal line — the whole process as the journal sees it, held starts included; R3 run 2 prints 61 min 22 s, 10 s under the driver's 61 min 32 s.
- b: `task_start` to `pushed` or `escalated` (today) — misses the reconcile, the PR open and every held start: 59 min 54 s.
- c: Read the driver's `summary.txt` — reproduces 61 min 32 s; a hand driver's file, not a journal, absent from organizer runs.
- d: A `run_end` journal line at exit — closes only the tail (1 to 2 s a run), not the ~1 s of start-up before the run id; a guarded orchestrator change, and past journals still need a.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686); #401's "61 min 32 s" acceptance becomes 61 min 22 s with the 10 s explained

### Q3 How are R3 run 2's journals tested?
- a: Trimmed copies under their real ids in `tests/fixtures/report-table/` — the issue's numbers pinned; the run-id start rule exercised; nothing private in git.
- b: Raw copies — home path, gate output, commit messages and egress hosts in a public repo.
- c: Synthetic journals only — no proof the tool reproduces a real run.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q4 What is a hold and what an escalation?
- a: An `escalated` line in a task run is an escalation; a reconcile halt before any `task_start` (rows 5, 9, 10, infra) is one too; a held start (`reconciled` row 2, then `escalated`) and every `organize_held` line are holds — the R3 report's own split (2 escalations, 1 hold); a hold costs no dispatch.
- b: Every `escalated` line is an escalation (today: 3 for R3) — a held start inflates the halt rate.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q5 Where do the "numbers from the tool" rules live?
- a: Where report writers already read: the R3 recipe §6, the kit's retro playbook inputs, acme's eval README — three short edits; the retro playbook carries it to every project.
- b: A new report-writer brief file — one more doc no step loads.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

### Q6 What happens to the Maven red-then-green section in a kit script?
- a: Keep it as is — acme's eval needs it; other stacks print `not shown`, which the section already explains.
- b: Drop it — acme's evals lose their evidence column.
- c: Patterns per stack from config — a new key for a need no run has shown.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #686)

## Choices made here

| Choice | Why |
|---|---|
| Fixture under `tests/fixtures/`, not `kit/` | A test input, not installed; `tests/fixtures/shots` sets the pattern |
| Extend section 31, no new section id | Same tool, same fixture dir; `tests/sections.order` stays |
| Wrap the four long lines, drop the hygiene key | Tightens the rules instead of moving an exception to a new path |
| R3's Ready column `n/a` | `runs/<id>/pr.md` holds local paths; the pin is about totals |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Move to the kit, widen the reads, pin R3** | One command for any run; holds, rungs, causes and deliveries counted; numbers a gate checks | ~60 changed lines in one script; G5 runs once (the move touches acme); 10 s gap to the driver's clock | The tool prints `Unreadable journals:` for a bad file; revert per task PR | — |
| Do nothing | No work | Hand totals in every report; the v1 measurement (#686 item 4) has no source | — | Repeats #158 a third time |
| New script in the orchestrator | Reuses `board_model` | A second tool beside acme's, or acme loses its own | — | Q1 b |
| Read the board model (`board_model.build_run`) | Already parses runs | Its outcome and wall are for a live board (stale, running); a report pins different rules | — | Different questions, different rules |

**Fit:** v1 (#686) item 4, "measurement". Verdict: must: the first real-repo run (#542) is judged by these numbers.

**Reversibility and future look:** two-way door. Reverting task 2 leaves the moved tool with today's rules; reverting
task 1 puts it back in acme. A later `run_end` line (Q2 d) changes only the end rule and closes only the tail. Review minutes per PR (#686) can join
as a column once a journal records them.

## Tests

- `tests/sections/eval.sh` section 31 (G3): today's cases after the move; then the wall, held-start, organizer, rung,
  cause, release, draft and `--since` cases on the synthetic fixture; the R3 pins and the privacy grep on the trimmed one;
  the reconcile row 10 escalation, the organizer `released` and `idle` outcomes, a run id with month 13 (falls
  back to the first line); the hostile-journal cases unchanged, plus a hostile `rung`.
- G1: hygiene on the moved file with no `long_lines` key.
- G5 (`sh tests/acme-build.sh --docker`): mandatory once, task 1 touches `examples/acme-shop/eval/`.
- G4: `tests/org_check.py` (the retro playbook names no specter-only path without "not installed"), `tests/docs_check.py`.

## Rollout / rollback

Projects get `.specs/kit/scripts/report_table.py` on upgrade; nothing runs it unless called. Specter's run reports use it
from the next run (#542). Rollback: revert the task PR.

## Spec and doc impact

`docs/reference.md` (one line), `CHANGELOG.md` (task 3, "Kit, installed on upgrade"), the R3 recipe, the retro playbook,
acme's eval README. #401's Done when is amended to 61 min 22 s in the story PR. No `domains/` file.

## Tasks

Order: 1, 2, 3. The full task text is in tasks.md.

### Task 1
- **Touches:** `kit/scripts/report_table.py` (moved from `examples/acme-shop/eval/report_table.py`),
  `tests/fixtures/report-table/` (moved from `examples/acme-shop/eval/fixtures/report-table/`), `tests/sections/eval.sh`
  (section 31's `RT` and `FX`), `examples/acme-shop/eval/README.md` (step 6: path and rules), `.specs/spec-kit.json` (the
  `long_lines` key), `docs/reference.md` (one line).

### Task 2
- **Touches:** `kit/scripts/report_table.py`, `tests/sections/eval.sh` (section 31), `tests/fixtures/report-table/journal/`
  (rt-c's escalated line gains `kind`, `rung`, `cause` and a `released` line; new `rt-o.jsonl` (organizer: held then released), `rt-i.jsonl`
  (organizer: `organize_skip` only), `rt-r.jsonl` (`reconciled` row 10, then `escalated`); the four trimmed
  `20261204T*.jsonl`).

### Task 3
- **Touches:** `tests/live/factory/README.md` (§6), `kit/playbooks/retro.md` (Inputs), `CHANGELOG.md`.
