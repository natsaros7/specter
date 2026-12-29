# v540 Gate inspection: each gate's cost against what it caught, read from the run history — Requirements

Status: Proposed 2026-12-29
Tracker: #372 (next story 9: gate inspection), #597 (the seat "Gate inspection (Organizer owns it)"); part of #343, milestone 0.15.0.
Size S: one new kit script and its test, the playbooks' wording, and the first inspection in the ledger. No orchestrator
change, no gate changed, no config key. Task 1 touches `kit/scripts/*` and `tests/*` (the trust tier): built by hand on
deep, reviewed deep. Task PRs go to `main` one by one through the bar, as specter builds now (no story branch).

## Why

`kit/playbooks/gate-inspection.md` asks the Organizer to list every gate with its cost and value and to give each a
verdict the Board decides. Its step 4 says "Until the code lands: the session acting as organizer runs this by hand;
there is no schedule or data yet", and no inspection has run. Working rule 25 in `docs/retro/ledger.md` says a rule that
slows the line without catching real defects "is cut at the next gate inspection (#551)". With no inspection, nothing
is ever cut, and nothing shows which gate earns its time.

The data exists but is scattered:

- `kit/scripts/gates.py#execute` prints `<< <label>: exit <rc> in <n>s` for each row on stderr and keeps nothing; the
  `### Gates` block it prints names each row's result and the commit, without times.
- A factory task run journals a `gate` event per round (`orchestrator/gaterun.py`: rc, round, the output's path), and
  `orchestrator/record.py#keep` copies each round's gate output into `runs/<id>/dispatch/gate-N.out`, capped at `KEEP_MAX`.
- On 2026-12-29 the factory's state folder held 131 journals and 84 kept gate outputs: 81 with a `### Gates` block, 10
  with per-row seconds. They cover four sources: a scratch copy of specter (#727), the sandbox, the pilot repository, and journals
  with no `task_start` (organizer runs).
- No gate record (`kit/playbooks/rule-to-gate.md` step 4: incident, cost, value) exists for any gate.

What that data can and cannot say. It can count, per gate: the runs, the red rounds, a catch, a flake, a held red, and
the wall time where the row printed it. It cannot tell a held red that was a false positive from a real defect (that
needs a person to read the escalation), see a miss, see a run by hand or by the pre-push hook, or put a value on a gate
that prevents mistakes without firing. So the report proposes where to look, and the Board and the maintainer decide
(design.md Q3).

## Requirements

Terms. A **run** of a gate is one gate round of a task run that lists the gate's row. A **catch**: the row is red in a
round and green in a later round of the same task at a different commit. A **flake**: red, then green at the same
commit. A **held** red: red in the task's last gate round, the task halted. A gate's **id** is its label's first word
(`G1`); rows are matched on it, so a reworded label still matches.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V540-01] | **One table per repository, one row per gate.** `kit/scripts/gate_report.py` SHALL read the journals (`<state>/journal/*.jsonl`) and the kept gate outputs (`<state>/runs/<id>/dispatch/gate-N.out`), group the task runs by the repository their `task_start` names, and print per repository a markdown table with, per gate: runs, red, catches, flakes, held, the runs that printed seconds, p50 and total seconds, and a hint. With `--specs DIR` the rows are the current Gates table (`gates.gate_rows`, imported read-only), so a retired row drops out and a row that never ran shows 0; without it, every row the outputs name. Options: `--state DIR` (default `~/.specter-run`), `--specs DIR`, `--repo OWNER/NAME`, `--as LABEL` (the heading for `--repo`'s table, so public text carries an alias), `--since YYYY-MM-DD`. Exit 0; exit 2 with one line on a bad option or a missing state folder. | `python3 -B tests/gate_report_test.py` exits 0, on fixtures with a catch, a flake, a held red, a round with no seconds, a cut output, a row that never ran, a reworded label, two repositories, `--as` and `--since`. |
| [REQ-V540-02] | **Hints, never verdicts** (design.md Q3). Each row SHALL carry one hint, first match wins: `too few runs` under 10 runs; `look: flaky` with a flake; `look: held` with 2 or more held reds and no catch; `keep` with a catch; `never fired` with no red; else `no signal`. A footer SHALL name the window and the journals read, and say what the data cannot see: misses, runs by hand or by the hook, a gate's preventive value. The script SHALL write no file. | The test asserts each hint, the footer, and that a run leaves the fixture folder byte for byte as it was. |
| [REQ-V540-03] | **Read as untrusted text.** Journals and gate outputs come from runs that agents influenced. The script SHALL cap each file it reads, skip a line that is not a JSON object, strip control characters, and escape `\|` in every value it prints. | Fixtures with a non-JSON line, a control character and a `\|` in a label; an oversized output is read up to its cap. |
| [REQ-V540-04] | **The playbooks name the tool.** `kit/playbooks/gate-inspection.md` step 1 SHALL name the report and drop "there is no schedule or data yet"; `kit/playbooks/rule-to-gate.md` step 4 SHALL say Cost and Value come from the report and Incident by hand; `kit/playbooks/organize.md`'s Gate cost row SHALL point to it; the Organizer's card and its roster Seat today SHALL say the report runs by hand. `docs/reference.md`, `kit/docs/upgrading.md` and CHANGELOG SHALL name it. | `sh tests/gates.sh --only G4` exits 0; `! grep -q "no schedule or data yet" kit/playbooks/gate-inspection.md` exits 0. |
| [REQ-V540-05] | **The first inspection lands in the ledger** (design.md Q4 and Q5). `docs/retro/ledger.md` SHALL gain a `## Gate inspection 1` section: the report's tables (each repository under its alias), the Organizer's recommendation per gate of specter's own table, the Board's call recorded with `convene.py` (`kit/playbooks/escalate.md` step 4), and an issue for each change it proposes, a loosening or retirement for the maintainer to merge. No gate changes in this story. | `grep -q "^## Gate inspection 1" docs/retro/ledger.md` exits 0; the Board's record is linked on #372. |
| [REQ-V540-06] | **Everything else stays as it is.** No change to `kit/scripts/gates.py`, `tests/gates.sh`, `tests/shard.sh`, `kit/scripts/guards.py`, `orchestrator/` or any Gates table; no config key, no dependency; Python 3.8, stdlib only. | `git diff --stat <merge>^1 <merge> -- kit/scripts/gates.py tests/gates.sh tests/shard.sh kit/scripts/guards.py orchestrator/ .specs/steering/spec-rules.md` is empty at each task's merge; the full gates exit 0 at every task head, run through `gates.py --head`. |

## Out of scope

- **Changing any gate.** The inspection proposes; a loosening or retirement lands later as its own PR the maintainer
  merges (`kit/playbooks/gate-inspection.md` step 4).
- **A per-row gate log.** Its natural writer is `kit/scripts/gates.py`, which this story leaves alone (design.md Q1).
- **A schedule.** The Organizer runs the report by hand per release or every third wave retro, as the playbook says;
  posting it at story end (`orchestrator/organize.py`) waits until a hand run shows it is worth reading.
- **Tighten and Merge verdicts.** Gate data cannot show a miss or an overlap; they stay the Board's judgement.
