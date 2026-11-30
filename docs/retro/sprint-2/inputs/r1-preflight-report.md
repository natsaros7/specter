# R1 pre-flight (#134): E1 to E5 with fake runners

Branch `eval/r1-preflight` in the specter-wt-pre worktree, not pushed. No real agent, no token, $0 spent.

## How it ran

- One fresh sandbox per goal (`sandbox.sh <dir> --container`, then `seed-spec.sh`), one fresh state dir per goal: `HOME`
  pointed at a `mktemp -d`, so `~/.specter-run` was never read or written. The token variable held a dummy string.
- Config: `orchestrator/config.container.example.json` with the runner commands swapped for fakes. Generator: a
  goal-shaped `touch.sh` (scratchpad) that appends one comment line to the files a correct change touches, so the tier
  label, trust check and Gates see the goal's real paths. Planner `edit.sh`, reviewer `rv.sh clean` (both from
  `orchestrator/fakes/`).
- Docker: a `docker` wrapper first on PATH. Box runs (agent dispatches) execute the fake locally, as the selftest's
  fake docker does. Gate containers (`*-gates-*`), `kill`, `container inspect` and the `docker info` preflight go to the real
  docker. **Deviation from the brief:** the brief said to use the selftest's fake docker, but that one runs the gate
  command on the host, and in container mode the rows are `./mvnw -o ...`. That would mean Maven on the host, which
  the rules forbid. The real gate container is also what R1 will use, so the gate rows were checked for real (offline,
  `specter-acme-m2`).
- **Second deviation:** the temp dirs sit under `~/.r1pf.*` and not under `$TMPDIR`. Colima shares only `$HOME` with its VM,
  so a gate container cannot see bind mounts under `/var/folders`. They are removed after the run.

## Per goal

| Goal | Result | Evidence |
|---|---|---|
| E1 ord-151 | **ready.** plan `ready: 1`; task 1 pushed, round 0, 6/6 gates in the gate container; tier `routine`, human `spot` as expected. | `134/e1.txt` |
| E2 ord-152 | **ready, with the handoff.** task 1 pushed, tier `domain` (set by `OrderService.java`). Task 2 exits 2 "not ready" before task 1 and again after task 1 is pushed but not merged. After `merge-task.sh`, `plan` says `ready: 2`, task 2 runs on base `b913c02`, which contains task 1 (`merge-base --is-ancestor` rc 0), and is pushed; after the second merge `plan` says `ready: none`. | `134/e2.txt` |
| E2 gap | **gap shown.** Tick task 1 without merging it, and task 2 runs on a base without task 1. See "Required code change". | `134/e2gap.txt` |
| E3 ord-155 | **blocked by the input.** The task as specified touches `.specs/steering/lessons.md` (REQ-CLK-02), which is guarded (tiers.py `.specs/steering/*`), so it escalates `trust path touched: .specs/steering/lessons.md` at round 0, before any gate. That escalation comes from the input. Without the lessons.md line the same run is pushed: tier `critical` (set by `CodingRulesTest.java`), human `required`. | `134/e3.txt` |
| E4 ord-156 | **ready.** Pushed, tier `critical` (set by `ServiceBoundaryTest.java`, `*/architecture/*`), files 6 (routine 3, domain 2, critical 1), matching the goals.md side-finding. | `134/e4.txt` |
| E5 ord-142 | **escalates by design.** `plan`, `task 1` and `task 2` all exit 1, `preconditions: FAIL - DECISION: task 1 ...`, and the line names A or B, `W` and the date. Nothing dispatched, no state dir, no docker call. | `134/e5.txt` |

Gate rows in container mode: they parse and run in every goal that reached the gates (E1, E2 x2, E3 split, E4): 6/6 pass,
`G1`..`G5` plus `G3b`, offline. The gate rows need no change for R1.

Static checks for inputs that can only end red: no main code calls `Instant.now()` (E3's rule can be green), and
`order/rest/` holds only `CurrencyPolicy` (which moves), `OrderController` and `package-info` (E4's rule can be green).
E1's `OrderServiceTest` is new, and its design says so.

## The handoff rule

After task n's branch `orch/<f>/task-<n>` passes the R1 human check, run
`sh examples/acme-shop/eval/merge-task.sh <sandbox> <feature> <n>`. It fetches the branch from `<sandbox>.git` and merges it
with `--no-ff` into the sandbox's checked-out branch (standing in for the maintainer's merge), then ticks task n in a second
commit (standing in for the O3 batch tick PR). Task n+1 then runs on top. An escalated task is never merged, and the goal
stops there. The rule is written in `examples/acme-shop/eval/specs/README.md` ("Running a two-task goal") and in the v090
design, at the end of "First slice", so no line-number citation shifts.

Why the tick matters: `ready_tasks` makes a task without `after:` wait for every lower-numbered open task, and it reads the
tick at the sandbox HEAD. The merge alone is not enough. Today, before the merge, task 2 exits 2 "not ready", so nothing
runs on the wrong base unless someone ticks by hand.

## Required code change (written down, not made: task.py is being edited on feat/escalation-brief)

1. **Refuse task n when a ticked prerequisite's branch is not merged into its base** (recommended, small). In
   `orchestrator/task.py` `run_task`, after the `ready_tasks` check:

   ```python
   for m in prerequisites(tasks_md, n):  # the after: list, else every lower-numbered task (split out of ready_tasks)
       ref = f"refs/heads/orch/{feature}/task-{m}"
       if _git(sandbox, "rev-parse", "-q", "--verify", ref).returncode == 0 \
               and _git(sandbox, "merge-base", "--is-ancestor", ref, "HEAD").returncode:
           return bad(f"task {m} is ticked but orch/{feature}/task-{m} is not merged into the base")
   ```

   `push()` already creates that ref in the sandbox, so a prerequisite the orchestrator ran is checkable, and one a person did by
   hand (no ref) passes on the tick. Exit 2, before anything is created. A selftest case in o2/o4 would cover it. shortcut:
   ancestry fails for squash merges, so slice 2 should check that the PR is merged. Failing transcript: `134/e2gap.txt`
   (task 2 pushed with base `8517676`, which lacks task 1, `merge-base --is-ancestor` rc 1).
2. **Not needed for R1, found on the way:** the pass list path is per feature (`self.passlist = .specs/features/<f>/done.md`),
   so each task's round 0 overwrites the previous task's pass list. Two parallel tasks would both add it and conflict at the
   second merge (the dropped-task-line lesson again). Upgrade to `done-<n>.md` before batches of more than one.
3. **Not needed for R1:** `pr()` writes `- reviewer: <model>` with no `(<tier>)`, so for every critical label ready.py warns
   "reviewer tier below the label's reviewer (none < deep)" (seen on E3 and E4), even though the review ran at the label's
   tier. That puts noise in front of the `required` human.

## Input change needed before R1 run 1 (maintainer approval: the five are approved as one batch)

- **E3 (ord-155):** remove the lessons.md line from task 1 (REQ-CLK-02). The maintainer adds that line by hand at merge, or
  the goal accepts the trust-path escalation as its human touchpoint. As written, E3 cannot end in a PR in slice 1. Don't run
  E3 in R1 run 1 until this is settled.

## Gates

G1..G4, G6 via `sh tests/gates.sh --docker`, plus G5 `sh tests/acme-build.sh --docker` (the diff touches
`examples/acme-shop/eval/`). gates.sh rc=0: G1 0, G2 0, G3 0, G4 0, G6 0 (`$TMPDIR/g134.txt`). G5 rc=0
(`$TMPDIR/g134-g5.txt`). An earlier gates run gave G4 rc=1 (see the retro notes); it was fixed before the commit.

Commit `1d61029` on `eval/r1-preflight` (not pushed). Evidence: commit `708eaad` on `evidence`, at
https://github.com/natsaros7/specter/tree/evidence/134 (one transcript per goal, plus `harness/`).

## AGENTS.md change for the controller (guarded, not edited)

In the G1 row, after `sh -n examples/acme-shop/eval/seed-spec.sh && `, insert `sh -n examples/acme-shop/eval/merge-task.sh && `.

### Retro notes

- Went well: a goal-shaped fake generator (touch the real paths) turned "plumbing works" into "this input is runnable", and caught E3 in 10 s with no gate run (`134/e3.txt`).
- Went well: real gate containers behind a fake box cost about 1 min per task and checked the container gate rows for real (`134/e1.txt`, 6/6).
- Went wrong: the brief's "selftest's fake docker" would have run `./mvnw` on the host. I only caught it by reading the fake (`exec "$@"`) against sandbox.sh's `--container` rows.
- Went wrong: my first edit to the v090 design shifted lines that v100 cites by number, and G4 went red (`design.md:163` cited line is blank). I moved the text below every cited line.
- Went wrong: two harness slips (an unbound variable in a heading, a journal regex that assumed key order) cost two reruns. Both were in my own scratch scripts.
- Improve: the brief should say "fake agents, real gate container, temp state under $HOME (Colima)" and name the rule that Maven never runs on the host; that would have saved the first reading pass.
- Improve: a fake-only pre-flight cannot see red-only inputs (fakes never write tests). Keep the static "is the new rule green on today's tree" check (E3 `Instant.now()`, E4 `rest/`) as a pre-flight step.
- Improve (process): specs cite other specs by line number, so any insertion above a cited line breaks G4. Cite by heading or REQ (memory rule) and add a lint warning for numeric cites into another feature.

## Addendum: E3 change applied (approved by the maintainer 2026-11-30)

Commit `03c860a` on `eval/r1-preflight`. REQ-CLK-02 now has the lessons line proposed in the PR text, and design Touches
lists only `CodingRulesTest.java`. Task 1 puts the proposed line in a `- Proposed lesson:` bullet under `### Behaviour`,
because `pr()` copies only those bullets into `pr.md`. goals.md E3 and the specs README (re-approval note) are updated too.
The re-run is pushed, tier critical, human required, with no trust-path halt, and `pr.md` carries the line. All five eval
specs lint and cite clean in one sandbox. Gates rc=0 (G1 0, G2 0, G3 0, G4 0, G6 0), and G5 rc=0. Evidence:
https://github.com/natsaros7/specter/blob/evidence/134/e3-after.txt (commit `26fdde0`).
