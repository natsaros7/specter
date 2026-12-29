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

1. Read `<state>/journal/*.jsonl`, each capped. A task run is one journal with a `task_start`; its group is that event's
   `repo`, or local runs when it names none. Journals with no `task_start` (organizer runs) carry no gate rounds and are
   counted in the footer only. `--since` keeps a run whose `task_start` `ts` (ISO, UTC) is on or after the date; `--repo`
   keeps one group. Task runs with the same (repository, feature, `n`) are one task, ordered by `ts`; a local run is a
   task of its own.
2. For each `gate` event (rounds in journal order; its `round` names `gate-<round>.out`), open the file of that basename
   under `<state>/runs/<id>/dispatch/`, a regular file only (the kept copy; the work folder's copy is gone after cleanup),
   read up to `KEEP_MAX` bytes plus the length of the cut marker `orchestrator/record.py#keep` appends after them (a cap
   of exactly `KEEP_MAX` would never see the marker). A round is unread when the file is missing, carries
   keep's cut marker, or its last `### Gates` block does not end in `- verdict:`, or it is an environment round
   (requirements.md Terms). Otherwise parse that block: each row
   (requirements.md Terms: the shortest label that leaves `pass (`, `FAIL (exit <n>)`, `not run` or `skipped (out of
   scope)`) and the `commit:` line. Seconds: the first `<< <label>: exit <rc> in <n>s` line per label, for a row that
   ran. `kit/scripts/gates.py#execute` prints those as each row ends, and a red row's own output reaches stderr only
   after them, so a line forged inside it comes later and is ignored. A kept `gate-<n>.out` with no `gate` event (a
   timeout) is counted as unread.
3. Per task, per gate id, walk the rounds of all its runs in order, and count at most one of each per task, as the
   Terms say: each red by the first later `pass` (a catch at another commit, a flake at the same one); a red with no
   later `pass` is held when the run of the gate's last read result halted on its gates (its `escalated` kind, or for an
   older journal with no kind its reason), and other otherwise. A gate `not run` or not reached later keeps its last read
   result.
4. Rows: every gate id the group's outputs name, in first-seen order; with `--specs` (and `--repo`), that Gates table's
   rows instead. `gates.py` is loaded by path after `sys.dont_write_bytecode = True`, and a table that raises gives exit 2.
5. Print one `### <group or its --as label>` heading and table per group, then the footer. Every printed value has
   control characters stripped and `|` escaped; no file path is printed.

### Hints, never verdicts ([REQ-V540-02])

| Hint | When (first match) | What the Organizer does |
|---|---|---|
| `too few runs` | under 10 runs | Nothing to judge; say so |
| `look: flaky` | a flake | Read the two rounds; a flake is a Loosen or fix candidate |
| `look: held` | 2 or more tasks in the held column, no catch | Read the escalations: a false positive is a Loosen candidate, a real defect a keep |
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

The session acting as Organizer runs the report once over every journal with `--public` and one `--as` per repository,
so each group's heading is an alias and an unaliased repository stops the run (Q4), and once more with `--public`, `--repo` for the scratch copy of specter and `--specs .specs`, so
specter's current Gates table gives the rows. It writes a recommendation per gate of specter's own table, from the
numbers and from reading each held red's escalation. The Board
meets once on that table (Q5) with `convene.py`; its call, the numbers and the recommendation go into `docs/retro/ledger.md`
as `## Gate inspection 1`, and every proposed change becomes an issue. Before the push and before each issue is filed,
the text is checked against the private repository names in the file `$SPECTER_PRIVATE_NAMES` names (outside the
repository): `test -s` on the list, then `grep -qiF -f` must exit exactly 1, so a missing or empty list fails closed. A loosening or retirement is a later PR the
maintainer merges.

### Everything else stays ([REQ-V540-06])

No edit to `kit/scripts/gates.py`, `tests/gates.sh`, `tests/shard.sh`, `kit/scripts/guards.py`, `orchestrator/` or
specter's own Gates table. The new test runs from a new section `33g` in `tests/sections/track.sh` (101 lines today,
budget 400), listed after `33f` in `tests/sections.order` (the selftest's `sect_ids` check fails an unlisted id); a new
section id takes `tests/shard.sh`'s default weight, so the shard file is unchanged.

## Files each task touches

| Task | Files |
|---|---|
| 1 | `kit/scripts/gate_report.py` (new), `tests/gate_report_test.py` (new), `tests/sections/track.sh` (one section), `tests/sections.order` (its id) |
| 2 | `kit/playbooks/gate-inspection.md`, `kit/playbooks/rule-to-gate.md`, `kit/playbooks/organize.md`, `kit/roles/organizer.md`, `kit/roles/README.md` (Seat today), `kit/docs/org-chart.html` and `docs/img/org-chart.svg` (regenerated by `docs/design/docs_diagrams.py`), `docs/reference.md`, `kit/docs/upgrading.md`, `CHANGELOG.md` |
| 3 | `docs/retro/ledger.md` (the inspection), issues on GitHub |

## Decisions

### Q1 Where does the per-gate data come from?
- a: The journals and the kept gate outputs only — no new writer; runs by hand and by the pre-push hook stay invisible, and only 10 of 84 kept outputs print seconds.
- b: Add a per-row gate log written on every run — full coverage; its natural writer is `kit/scripts/gates.py`, which other sessions own and this story leaves alone, and teeing the hook's stderr is a trust-path change.
- c: Also read the `### Gates` block each merged PR's body carries (`kit/scripts/pr_body.py` fills it) — counts the runs a person or session made at the bar; green heads only, so no catches, and one GitHub read per PR.
- recommended: a
- discussion: reopen b when an inspection says "too few runs" for every gate twice running
- decided: a 2026-12-29 coordinator (its pick, not the maintainer's words, #372); no edit to gates.py; b reopens on the "too few runs" twice trigger

### Q2 Where does the report live?
- a: `kit/scripts/gate_report.py` — installed with the kit, so any project's Organizer runs it; the playbook is a kit playbook.
- b: `orchestrator/gate_report.py` — beside the journals' writer; not installed, so a project's Organizer cannot run it.
- recommended: a
- decided: a 2026-12-29 coordinator (its pick, not the maintainer's words, #372); in the kit, so any project's Organizer runs it

### Q3 Does the report give verdicts?
- a: Fixed verdicts from thresholds (10 runs, 2 held reds) — simple to read; one scale for a 1-second lint and a 60-second build, and a false positive cannot be told from a defect.
- b: Hints only; 10 runs and 2 held reds are the only numbers, and they pick what to read, never a verdict; the Board judges — honest about what the data cannot see; more reading for the Organizer.
- recommended: b
- decided: b 2026-12-29 coordinator (its pick, not the maintainer's words, #372); hints only, the Board judges

### Q4 Which tables does the first inspection cover?
- a: Specter's own table only, from the runs on a scratch copy of specter — the table the organizer acts on; leaves out the local runs (their G5 row is the only `look: held` row in today's data), the pilot repository's timing and the sandbox's acme-shaped table (21 rounds); little timing of its own.
- b: Every repository's table, each under its alias; recommendations for specter's own table only, the pilot repository's rows as the cost baseline — shows all the factory ran; a longer ledger entry.
- recommended: b
- decided: b 2026-12-29 coordinator (its pick, not the maintainer's words, #372); on one condition: report text that leaves the machine (the ledger, an issue, a PR or a comment) passes the private-name check first and carries aliases only, as a SHALL with a test that a repository name with no alias is refused in the output (REQ-V540-01 `--public`, REQ-V540-05)

### Q5 How does the Board decide the first inspection?
- a: One meeting on the Organizer's table: option A accepts every recommendation, B and C (`convene.py` takes 2 or 3) each name a gate to change; 4 of 5 votes is the call, less goes to the maintainer — five agents; a third gate to change cannot get its own option.
- b: One meeting on the gates recommended to keep as they are, plus one meeting per gate recommended for a change — five agents when all are kept; each change gets its own call.
- c: One meeting per gate of specter's table, as the playbook's "one call per gate" — five meetings, twenty-five agents, even for gates the data says to keep.
- recommended: b
- decided: b 2026-12-29 coordinator (its pick, not the maintainer's words, #372)

## Choices made here

- Rows match on the gate id within one group, so a reworded label still counts as the same gate, and another
  repository's `G1` never counts as specter's.
- A task spans its resets: a red that a later run fixed is a catch, not a held red.
- A red is held only when its run halted on its gates (kind `gates` or `gates-repeat`, or an older journal's gate-cap
  reason). A red left by any other stop is other, and an environment round is not read at all, so an infrastructure
  fault never counts against the gate, and a red a later round fixed stays a catch whatever stopped the run.
- The kept copy under `runs/<id>/dispatch/` is read, never the work folder: cleanup removes the latter.
- A round whose output is gone is counted as unread, not as green.
- Private repository names never reach public text: `--as` heads their tables, and the footer prints counts, never paths.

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

- `tests/gate_report_test.py` (task 1), run from section `33g` of `tests/sections/track.sh`: fixture journals and gate
  outputs in a temp state folder, written in the shape `kit/scripts/gates.py` prints (`pass (...)`, `FAIL (exit <n>)`,
  `not run`, `skipped (out of scope)`, the `- verdict:` line). Cases: a catch; a catch across a reset (two journals, one
  task); red, red, green counted as one catch; a flake; a held red (kind `gates`); a held red in an older journal (no kind, reason `gates still red after 2 fix rounds`);
  an other red (a red in round 0, then a `docker` stop raised on round 1's gate output; a `decision` stop; no
  `escalated`); a red in an environment round (reason `environment (gate output, quoted)`, same round) then a green after
  a reset, not a catch; the same with `environment (gate cache miss, quoted)` (kind `infra`), not a catch; a red, a
  `pass` at the same commit, then a `pass` at another commit, one flake and no catch; a held streak of three reds, held
  once and no other; a red fixed in the next round, then an `infra` reviewer crash on that green round, still a catch;
  a gates halt, a reset, then a run that never reaches the gate, held; a red fixed in a later round of a run that then stopped for a decision,
  still a catch; two local runs of the same feature and task, two tasks; a gate red in the last run but `not run`
  in its last round, held; a label holding `: `; `not run` and `skipped` rows not counted as runs; a round with no seconds; a
  missing output; a cut output; an oversized output read up to its cap; a forged `### Gates` block followed by text; a forged `<<` line in a red row's output; a
  kept output with no `gate` event; a row that never ran (`--specs`); a reworded label; two repositories and local runs;
  `--as`, with no raw `OWNER/NAME` printed anywhere, footer included; `--public` with every group aliased, printed; `--public`
  with one repository unaliased, exit 2 with nothing on stdout and no repository name on stderr; `--since`; a non-JSON line, a control character and a `|` in a label; each hint; the footer, with no absolute
  path in any printed line; the fixture folder and `kit/scripts/` unchanged after a run; exit 2 on a missing state
  folder, on `--specs` without `--repo`, and on a Gates table that does not parse.
- Mutants, each run on a copy: a catch counted at the same commit; a held red counted on an environment halt; an
  environment round read as red; an `infra` stop after a green round taken as an environment round; the cache-miss reason not taken as an environment
  round; a red classified by any later `pass` instead of the first; the earlier reds of a held streak counted as other; the `look: held` hint counting red rounds instead of held tasks; a catch dropped because the run later stopped for a decision; an older
  journal's gate-cap halt ignored; local runs merged into one task; a catch
  counted twice for one task; the run threshold off by one; a `not run` row counted as a run; the label split at the
  first `: `; `|` printed unescaped; `--as` ignored; `--public` printing an unaliased group; the last `<<` line per label taken instead of the first. Each turns a
  test red.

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
