# v540 Gate inspection — Design

One new kit script reads what the factory already keeps and prints, per repository, each gate's runs, reds, catches and
time, with a hint for the Organizer. The playbooks name it, and the first inspection lands in the ledger with the Board's
call. Nothing about a gate changes here.

## Done already (cited, not re-specified)

- The playbook and its verdicts: `kit/playbooks/gate-inspection.md` (Keep, Tighten, Loosen, Merge, Retire; the Board
  decides; decision A for any change), `kit/playbooks/rule-to-gate.md` (the gate record), `kit/playbooks/organize.md`
  (the Gate cost row of the scoreboard).
- The data: `orchestrator/gaterun.py` journals `gate` (rc, round, output); `orchestrator/record.py#keep` copies each
  round's gate output to `runs/<id>/dispatch/gate-N.out`; `orchestrator/record.py#mark_start` writes `task_start` with the
  repository; `kit/scripts/gates.py` prints the `### Gates` block (row results, `commit:`) and `<< <label>: exit <rc> in <n>s`.
- The Board in a session: `kit/scripts/convene.py` (v480), as `kit/playbooks/escalate.md` step 4 runs it.

## Depends on (by name, not re-specified)

- `kit/scripts/gates.py#gate_rows`: the Gates table's rows, imported read-only by path, as `gates.py` loads its siblings.
- The read discipline of `examples/acme-shop/eval/report_table.py` (capped reads, control characters stripped): copied
  as a practice, not imported.

## Approach

### The report ([REQ-V540-01], [REQ-V540-03])

`kit/scripts/gate_report.py`, stdlib, at most 300 lines (the hygiene budget for `kit/scripts/*.py` is 500).

1. Read `<state>/journal/*.jsonl`, each capped. A task run is one journal with a `task_start`; its repository is that
   event's `repo`. Journals with no `task_start` (organizer runs) carry no gate rounds and are counted in the footer only.
   `--since` keeps a run whose `task_start` time is on or after the date; `--repo` keeps one repository.
2. For each `gate` event, open the output it names under `<state>/runs/<id>/dispatch/` (the kept copy; the work folder's
   copy is gone after cleanup), capped at the same `KEEP_MAX` bytes `orchestrator/record.py#keep` keeps. Parse the last
   `### Gates` block: each `- <label>: pass|fail (...)` line and the `commit:` line. Parse each `<< <label>: exit <rc> in
   <n>s` line for seconds. A round whose output is missing or has no block counts as a run of no row and goes to the
   footer as unread.
3. Per task, per gate id, walk the rounds in order: red then green at another commit is a catch; red then green at the
   same commit a flake; red in the last round of a task that halted (an `escalated` event, or no `pushed`) a held red.
4. Rows: with `--specs`, the current Gates table; else every id the outputs name, in first-seen order.
5. Print one `### <repository or --as label>` heading and table per repository, then the footer. Every printed value has
   control characters stripped and `|` escaped.

### Hints, never verdicts ([REQ-V540-02])

| Hint | When (first match) | What the Organizer does |
|---|---|---|
| `too few runs` | under 10 runs | Nothing to judge; say so |
| `look: flaky` | a flake | Read the two rounds; a flake is a Loosen or fix candidate |
| `look: held` | 2 or more held reds, no catch | Read the escalations: a false positive is a Loosen candidate, a real defect a keep |
| `keep` | a catch | It earned its time at least once |
| `never fired` | no red | A Retire candidate only if its problem is gone; preventive value is unknown |
| `no signal` | otherwise | Nothing the data can say |

Tighten and Merge are not hinted: the data shows neither a miss nor an overlap.

### The playbooks ([REQ-V540-04])

`gate-inspection.md` step 1 names the report as the source of each gate's runs, reds and time, and step 4's "Until the
code lands" keeps only what is still by hand: the Organizer runs the report, the Board decides, a person reads each held
red. `rule-to-gate.md` step 4: Cost and Value come from the report, Incident is written by hand. `organize.md`'s Gate cost
row points to the report. The Organizer's card and its roster Seat today add the report, by hand.

### The first inspection ([REQ-V540-05])

The session acting as Organizer runs the report over every journal, one table per repository (Q4), each under its alias,
and writes a recommendation per gate of specter's own table, from the numbers and from reading each held red. The Board
meets once on that table (Q5) with `convene.py`; its call, the numbers and the recommendation go into `docs/retro/ledger.md`
as `## Gate inspection 1`, and every proposed change becomes an issue. A loosening or retirement is a later PR the
maintainer merges.

### Everything else stays ([REQ-V540-06])

No edit to `kit/scripts/gates.py`, `tests/gates.sh`, `tests/shard.sh`, `kit/scripts/guards.py`, `orchestrator/` or any
Gates table. The new test runs from a new section in `tests/sections/track.sh` (101 lines today, budget 400); a new
section id takes `tests/shard.sh`'s default weight, so the shard file is unchanged.

## Files each task touches

| Task | Files |
|---|---|
| 1 | `kit/scripts/gate_report.py` (new), `tests/gate_report_test.py` (new), `tests/sections/track.sh` (one section) |
| 2 | `kit/playbooks/gate-inspection.md`, `kit/playbooks/rule-to-gate.md`, `kit/playbooks/organize.md`, `kit/roles/organizer.md`, `kit/roles/README.md` (Seat today), `kit/docs/org-chart.html` and `docs/img/org-chart.svg` (regenerated by `docs/design/docs_diagrams.py`), `docs/reference.md`, `kit/docs/upgrading.md`, `CHANGELOG.md` |
| 3 | `docs/retro/ledger.md` (the inspection), issues on GitHub |

## Decisions

### Q1 Where does the per-gate data come from?
- a: The journals and the kept gate outputs only — no new writer; runs by hand and by the pre-push hook stay invisible, and only 10 of 84 kept outputs print seconds.
- b: Add a per-row gate log written on every run — full coverage; its natural writer is `kit/scripts/gates.py`, which other sessions own and this story leaves alone, and teeing the hook's stderr is a trust-path change.
- recommended: a
- discussion: reopen b when an inspection says "too few runs" for every gate twice running

### Q2 Where does the report live?
- a: `kit/scripts/gate_report.py` — installed with the kit, so any project's Organizer runs it; the playbook is a kit playbook.
- b: `orchestrator/gate_report.py` — beside the journals' writer; not installed, so a project's Organizer cannot run it.
- recommended: a

### Q3 Does the report give verdicts?
- a: Fixed verdicts from thresholds (10 runs, 2 held reds) — simple to read; one scale for a 1-second lint and a 60-second build, and a false positive cannot be told from a defect.
- b: Hints only, with 10 runs as the one number; the Board judges — honest about what the data cannot see; more reading for the Organizer.
- recommended: b

### Q4 Which tables does the first inspection cover?
- a: Specter's own table only, from the runs on a scratch copy of specter — the only table with held reds to discuss; little timing.
- b: Every repository's table, each under its alias; recommendations for specter's own table only, the pilot repository's rows as the cost baseline — shows all the factory ran; a longer ledger entry.
- recommended: b

### Q5 How does the Board decide the first inspection?
- a: One meeting on the Organizer's table: option A accepts every recommendation, the others name the gates they change — five agents; a lens that disagrees on one gate votes for the option that names it.
- b: One meeting per gate of specter's table, as the playbook's "one call per gate" — five meetings, twenty-five agents, for a table the data says to keep.
- recommended: a

## Choices made here

- Rows match on the gate id, so a reworded label still counts as the same gate.
- The kept copy under `runs/<id>/dispatch/` is read, never the work folder: cleanup removes the latter.
- A round whose output is gone is counted as unread, not as green.
- Private repository names never reach public text: `--as` heads their tables.

## Trade-offs

| Option | Pros | Cons | Ops impact | Why not |
|---|---|---|---|---|
| A per-row log in `gates.py` (Q1 b) | Every run counted, hook runs too | Edits a file other sessions own; a trust-path change | One more file to rotate | Not needed to meet #372's done-when |
| Post the report at story end | No one forgets it | An orchestrator change before a hand run shows value | One more digest section | The playbook runs it per release |
| Verdicts from thresholds (Q3 a) | Less reading | Wrong on false positives | A wrong "retire" costs a gate | The data cannot see a false positive |

**Fit:** milestone 0.15.0, the seat after the build manager on #597, as the coordinator's order says. Verdict: prio,
kept to a report and one inspection.

**Reversibility and future look:** two-way doors. The script reports only; deleting it undoes the story. Q1 b and a story-end
post stay open for later inspections.

## Tests

- `tests/gate_report_test.py` (task 1), run from a new section in `tests/sections/track.sh`: fixture journals and gate
  outputs in a temp state folder for a catch, a flake, a held red, a round with no seconds, a cut output, a missing
  output, a row that never ran, a reworded label, two repositories, `--as`, `--since`, a non-JSON line, a control
  character and a `|` in a label; each hint; the footer; no file written; exit 2 on a missing state folder.
- Mutants, each run on a copy: a catch counted at the same commit, a held red counted without a halt, the run threshold
  off by one, `|` printed unescaped, `--as` ignored. Each turns a test red.

## Rollout / rollback

Projects get the script and the playbooks' wording on upgrade. No config key, no installer change. Rollback: revert the
task's PR. What the first inspection decides lands later, each change as its own PR.

## Proof ([REQ-V540-05])

The first inspection itself: the report run on the real journals, pasted into the ledger with the Board's call. Task 1's
PR quotes one table from a fixture run.

## Spec and doc impact ([REQ-V540-04])

`kit/playbooks/gate-inspection.md`, `kit/playbooks/rule-to-gate.md`, `kit/playbooks/organize.md`, `kit/roles/organizer.md`,
the roster in `kit/roles/README.md` and the org chart regenerated from it, `docs/reference.md`, `kit/docs/upgrading.md`,
`CHANGELOG.md`, and `docs/retro/ledger.md` (task 3).
