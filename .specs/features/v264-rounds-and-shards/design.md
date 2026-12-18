# v264 Stop doomed fix rounds, balance gate shards by time — Design

## Approach

- **Fingerprint** ([REQ-V264-01]): `escalation.fingerprint(out_text)` is `escalation.evidence(out_text, limit=None)`
  (every error line, else the tail, plus the `GATE FAILED` line) with `RUN_NOISE` masked: an absolute path's folders,
  hex runs of 7 to 40 characters, `:line:col` and `line N`, and timings. A new temp dir, commit, shifted line or timing
  does not make two rounds look different; fewer failing tests, `cancel[1]` against `cancel[2]` or two different
  requirement ids do.
- **Stop** ([REQ-V264-01]): `to_green` keeps the previous red round's fingerprint. A green round clears it, because a
  review round in between changes the code for a different reason. The halt is `Halt(1, ..., kind="gates-repeat")`: a
  kind of its own so the brief doesn't say "after the cap", with the gates kind's evidence, rung (build manager) and the
  last report's Proposed fix. At the last round the cap's own halt fires instead. A red spec check (citations, spec
  lint) is exempt: agents cannot edit the spec, so its planner round exists to write the proposed fix into the
  escalation, and that proposal is what the maintainer acts on.
- **Fixtures** ([REQ-V264-01]): `fx` in `orchestrator/tests/lib.sh` wraps the gate body. When the body fails, check.sh
  prints `attempt $N`, and `$N` grows by one letter each run, kept in a file outside the sandbox. So every existing red
  fixture still fails differently each round and keeps its rounds. A body whose `ERROR` line hides the tail puts `$N` in
  that line (o16d, o22b). `FX_SAME=1` leaves the wrapper out, for the new case. Green fixtures print what they did before.
- **Splitter** ([REQ-V264-02]): `tests/shard.sh`, one awk pass (LPT, O(n²) over about 70 ids) plus the child loop that
  `orchestrator/selftest.sh` had inline. Weights live in each selftest as `id:seconds` lists, and an unlisted id gets a
  default (G6 4 s, G3 1 s). An empty child is skipped, which retires the old "under 4 ids" shortcut.
- **G3 shards** ([REQ-V264-02]): a child gets `SELFTEST_ONLY=<ids>` and pulls in its own DEPS, so a needed section can
  run in two children. G3 sections write only under their own `mktemp` dir, with one exception the shards exposed: 15b
  imported kit modules under `python3 -I`, which ignores `PYTHONDONTWRITEBYTECODE`, and so wrote a `__pycache__` into
  the shared `$KIT/kit/scripts`, which 11e (in another child) then copied and failed on. 15b now sets
  `sys.dont_write_bytecode`, and `tests/selftest.sh` fails when `$KIT/kit` gains a `__pycache__`, so a new writer fails
  every run rather than one in a few.
- **Counts** ([REQ-V264-03]): `tests/gates.sh` computes the CPUs on every run (it did only to decide `GATES_PAR`) and
  exports both counts. With 10 CPUs: G3 3, G6 7, ten children, one per CPU. With 4: G3 2, G6 4.

## Decisions

- The stop compares only the last two red rounds. A gate that alternates between two failures still gets every round.
- Weights are measured by hand: the `[id: Ns]` lines each section already prints are the source. Re-measuring is a
  `shortcut:` with its trigger (one shard at 1.5x another).

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Stop on a repeated fingerprint | one Opus planner round per doomed task, and the escalation comes a round sooner | a fix that changes nothing visible but would pass on the next round stops early; no journal shows one |
| Only run noise masked | timings, temp dirs and line shifts don't hide a repeat | a failure that prints a changing number of its own (a port, a count of retries) never looks repeated, so it keeps its rounds as before |
| Measured weights in the scripts | no state between runs, no file to keep in sync | weights age as sections change; balance degrades, correctness doesn't |
| 3 + 7 shards on 10 CPUs | a full `--docker` run on an idle VM: 91 and 100 s with main's counts, 62 and 63 s with these (4 GiB instead of 2 changed nothing) | G3's output comes per child, DEPS sections run twice, and section times grow about 10% under the load |

## Tests

G6 o4 (the repeated-failure case; the existing red cases keep their rounds), o11, o16d, o19c and o22b unchanged in
intent. G3 34e (`tests/shard.sh`). The full `--docker` run is the evidence for the counts.

## Rollout / rollback

Orchestrator and gates: next run. Rollback: revert the commit. No state, no migration, no config key.

## Tasks

### Task 1
- **Touches:** `orchestrator/escalation.py`, `orchestrator/task.py`, `orchestrator/tests/lib.sh`, `orchestrator/tests/sections/line.sh`, `orchestrator/tests/sections/escalate.sh`, `orchestrator/tests/sections/publish.sh`, `kit/docs/pipeline.md`, `kit/docs/model-routing.md`, `kit/roles/build-manager.md`, `kit/roles/builder.md`, `kit/roles/planner.md`, `docs/ui/SPECTER_UI_BRIEF.md`

### Task 2
- **Touches:** `tests/shard.sh`, `tests/gates.sh`, `tests/selftest.sh`, `orchestrator/selftest.sh`, `tests/sections/quality.sh`, `tests/sections/upgrade.sh`

### Task 3
- **Touches:** `orchestrator/README.md`, `CHANGELOG.md`
