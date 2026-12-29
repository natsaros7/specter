# v540 Gate inspection: each gate's cost against what it caught, read from the run history — Requirements

Status: Approved 2026-12-29 (Q1 a, Q2 a, Q3 b, Q4 b and Q5 b: the coordinator's picks, not the maintainer's words, #372;
see design.md Decisions)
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
  with per-row seconds. 82 journals are task runs: on a scratch copy of specter (#727), the sandbox, the pilot repository,
  and 20 local runs of 2026-11-29 and 11-30 whose `task_start` names no repository; the other 49 have no `task_start`
  (organizer runs).
- No gate record (`kit/playbooks/rule-to-gate.md` step 4: incident, cost, value) exists for any gate.

What that data can and cannot say. It can count, per gate: the runs, the red rounds, a catch, a flake, a held red, and
the wall time where the row printed it. It cannot tell a held red that was a false positive from a real defect (that
needs a person to read the escalation), see a miss, see a run by hand or by the pre-push hook, or put a value on a gate
that prevents mistakes without firing. So the report proposes where to look, and the Board and the maintainer decide
(design.md Q3).

## Requirements

Terms. A **task** is one (repository, feature, task number) across all its task runs, in `task_start` time order: a
reset reruns the same task in a new journal. Task numbers are taken as stable, as no real run has shown them change. A
local run (below) is a task of its own: each ran on its own throwaway sandbox. A gate's **row** in a gate round's
`### Gates` block is a line `- <label>: <result>` whose result is `pass (...)`, `FAIL (exit <n>)`, `not run` or
`skipped (out of scope)`, read with the shortest label that leaves one of those four (a label may itself hold `: `). A
**run** of a gate is a round whose row is `pass` or `FAIL`; `not run` and `skipped` are not runs. A task run **halted on
its gates** when its `escalated` event has kind `gates` or `gates-repeat` (`orchestrator/escalation.py#KINDS`), or has no
kind and a reason that starts `gates still red after` (journals from before the kind was written,
`orchestrator/task.py#to_green`). Each red (`FAIL`) of a gate in a task is put in exactly one column, by the first
`pass` of that gate after it, in the same run or across a reset, whatever later stopped the run:

- a **catch**: that first later `pass` is at a different commit;
- a **flake**: it is at the same commit;
- a **held** red: no later `pass`, and the run that produced the gate's last read result in the task halted on its gates;
- **other**: no later `pass`, and that run ended another way (an operator or timeout stop, a decision, a review cap, or
  no halt).

The red column counts red rounds; each of the four columns counts tasks, a task at most once per column.

An **environment round** is a gate round whose own output stopped its run for an environment cause: the run's
`escalated` event has that round's number and a reason that starts `environment (gate` (the two raises
`orchestrator/gaterun.py` makes on a gate output, kinds `docker` and `infra`; an `infra` stop raised after a green gate
round, by a reviewer, a push or the platform, carries another reason and leaves the round read). Its rows are not read: the round counts as unread, so its reds open no catch and count against no gate.

A gate's **id** is its label's first word (`G1`); rows are matched on it within one group, so a reworded label still
matches. **Local runs** are task runs whose `task_start` names no repository; they form their own group, `local`.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V540-01] | **One table per repository, one row per gate.** `kit/scripts/gate_report.py` SHALL read the journals (`<state>/journal/*.jsonl`) and, for each `gate` event, the kept output of the same basename under `<state>/runs/<id>/dispatch/` (only a regular file named `gate-<n>.out`), group the tasks by the repository their `task_start` names (local runs as one group), and print per group a markdown table with, per gate: runs, red, catches, flakes, held, other, the runs that printed seconds, p50 and total seconds, and a hint. Rows are every gate id the group's outputs name; `--specs DIR` (only with `--repo`, since a Gates table belongs to one repository) makes them that table's rows (`gates.gate_rows`, imported read-only), so a retired row drops out and a row that never ran shows 0. Seconds come from the first `<< <label>: exit <rc> in <n>s` line per label, for a row that ran. Options: `--state DIR` (default `~/.specter-run`), `--repo OWNER/NAME` (`local` for local runs), `--specs DIR`, `--as OWNER/NAME=LABEL` (repeatable: the heading for that group, so public text carries an alias), `--since YYYY-MM-DD` (on `task_start`'s `ts`), `--public` (for text that leaves the machine: the script SHALL print nothing and exit 2 when a group it would print, `local` aside, has no `--as` alias, and its one-line refusal on stderr SHALL give the count of such groups, never their names). Exit 0; exit 2 with one line on a bad option, `--specs` without `--repo`, a Gates table that does not parse, a missing state folder, or (with `--public`) a group with no alias. | `python3 -B tests/gate_report_test.py` exits 0, on fixtures with a catch, a catch across a reset, a flake, a held red, a held red in an older journal with no kind, an `other` red, two local runs of one task number, an environment round followed by a green after a reset, an `infra` stop after a green round, a cache-miss environment round, a held streak of three reds, a red fixed in a run that then stopped for a decision, a gate red whose last round reads `not run`, a label holding `: `, `not run` and `skipped` rows, a round with no seconds, a missing output, a cut output, a row that never ran, a reworded label, two repositories and local runs, `--as`, `--since`, `--public` with every group aliased (printed) and with one repository unaliased (exit 2, nothing on stdout, no repository name on stderr), and each exit 2 case. |
| [REQ-V540-02] | **Hints, never verdicts** (design.md Q3). Each row SHALL carry one hint, first match wins: `too few runs` under 10 runs; `look: flaky` with a flake; `look: held` with 2 or more tasks in the held column and no catch; `keep` with a catch; `never fired` with no red; else `no signal`. A footer SHALL name the window and count the journals read, the task runs per group (each under its `--as` label), the rounds left unread (no output, a cut output, no block, an environment round, or a kept output with no `gate` event), and say what the data cannot see: misses, runs by hand or by the hook, a gate's preventive value. It SHALL print no file path, and no `OWNER/NAME` that an `--as` maps. The script SHALL write no file, `__pycache__` included. | The test asserts each hint (one held streak of three reds in 10 or more runs with no catch gives `no signal`, two held tasks give `look: held`) and the footer, that no printed line holds the fixture's absolute path or a mapped `OWNER/NAME`, and that a run leaves the fixture folder and `kit/scripts/` byte for byte as they were. |
| [REQ-V540-03] | **Read as untrusted text.** Journals and gate outputs come from runs that agents influenced. The script SHALL cap each file it reads; skip a line that is not a JSON object; treat a round as unread when its output carries the cut marker `orchestrator/record.py#keep` writes or its last `### Gates` block does not end in the `- verdict:` line; strip control characters; and escape `\|` in every value it prints. | Fixtures with a non-JSON line, a control character and a `\|` in a label, a cut output, a forged `### Gates` block followed by text, a forged `<<` line inside a red row's output, and an oversized output read up to its cap. |
| [REQ-V540-04] | **The playbooks name the tool.** `kit/playbooks/gate-inspection.md` step 1 SHALL name the report as the source of each gate's runs and time, and step 4 SHALL drop "there is no schedule or data yet"; `kit/playbooks/rule-to-gate.md` step 4 SHALL say Cost and Value come from the report and Incident by hand; `kit/playbooks/organize.md`'s Gate cost row SHALL point to it; the Organizer's card and its roster Seat today SHALL say the report runs by hand. `docs/reference.md`, `kit/docs/upgrading.md` and CHANGELOG SHALL name it. | `sh tests/gates.sh --only G4` exits 0; `! grep -q "no schedule or data yet" kit/playbooks/gate-inspection.md` exits 0. |
| [REQ-V540-05] | **The first inspection lands in the ledger** (design.md Q4 and Q5). `docs/retro/ledger.md` SHALL gain a `## Gate inspection 1` section: the report's tables (each repository under its alias), the Organizer's recommendation per gate of specter's own table, the Board's call recorded with `convene.py` (`kit/playbooks/escalate.md` step 4), and an issue for each change it proposes, a loosening or retirement for the maintainer to merge. Every report text that leaves the machine (the ledger, an issue, a PR or a comment) SHALL come from a `--public` run and SHALL pass a check against the private repository names before it is posted: the list is the file `$SPECTER_PRIVATE_NAMES` names, outside the repository, and the check fails closed, so a missing or empty list stops the post (design.md Q4). No gate changes in this story. | `grep -q "^## Gate inspection 1" docs/retro/ledger.md` exits 0; `test -s "$SPECTER_PRIVATE_NAMES"` exits 0, then `grep -qiF -f "$SPECTER_PRIVATE_NAMES" <file>` exits exactly 1 (no hit) on the ledger entry before the push, and on each issue body, each Board record posted on #372 and task 3's PR body before it is posted; the Board's record is linked on #372. |
| [REQ-V540-06] | **Everything else stays as it is.** No change to `kit/scripts/gates.py`, `tests/gates.sh`, `tests/shard.sh`, `kit/scripts/guards.py`, `orchestrator/` or specter's own Gates table (`.specs/steering/spec-rules.md`); no config key, no dependency; Python 3.8, stdlib only. | `git diff --stat <merge>^1 <merge> -- kit/scripts/gates.py tests/gates.sh tests/shard.sh kit/scripts/guards.py orchestrator/ .specs/steering/spec-rules.md` is empty at each task's merge; the full gates exit 0 at every task head, run through `gates.py --head`. |

## Out of scope

- **Changing any gate.** The inspection proposes; a loosening or retirement lands later as its own PR the maintainer
  merges (`kit/playbooks/gate-inspection.md` step 4).
- **A per-row gate log.** Its natural writer is `kit/scripts/gates.py`, which this story leaves alone (design.md Q1).
- **A schedule.** The Organizer runs the report by hand per release or every third wave retro, as the playbook says;
  posting it at story end (`orchestrator/organize.py`) waits until a hand run shows it is worth reading.
- **Tighten and Merge verdicts.** Gate data cannot show a miss or an overlap; they stay the Board's judgement.
