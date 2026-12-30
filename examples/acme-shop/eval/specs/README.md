# Approved-input specs for E1 to E5

The orchestrator (`orchestrator/specter_run.py` at the specter root) runs a spec's tasks; it never writes the spec. Each
folder here is the spec one eval goal ([`goals.md`](../goals.md)) starts from, so two runs of the set start from the
same input.

| Goal | Feature | Tasks | Expected tier, human |
|---|---|---|---|
| E1 | [`ord-151-list-orders-page-tests`](ord-151-list-orders-page-tests/requirements.md) | 1 | routine, `spot` |
| E2 | [`ord-152-duplicate-order-cancelled`](ord-152-duplicate-order-cancelled/requirements.md) | 2 | domain, `spot` |
| E3 | [`ord-155-clock-rule`](ord-155-clock-rule/requirements.md) | 1 | critical, `required` |
| E4 | [`ord-156-currency-rule-in-order-api`](ord-156-currency-rule-in-order-api/requirements.md) | 1 | critical, `required` |
| E5 | [`ord-142-request-timestamp-validation`](ord-142-request-timestamp-validation/requirements.md) | 2 | critical; stops at the task 1 DECISION, no code |

E3's spec was changed after the R1 pre-flight (#134), which showed that its `lessons.md` edit always halts on the
guarded `.specs/steering/` path: the PR text now proposes the line and the maintainer applies it. The maintainer
re-approved E3 on 2026-11-30.

E4's spec was changed after R1 run 1 (#65): its "Why" cited `order/rest/CurrencyPolicy.java:9-19`, the file the task moves,
so the citation gate could never pass. The cite is now plain text pinned to the base commit (the factory's Architect
proposed the line). The maintainer re-approved E4 on 2026-11-30.

E2 task 2 only syncs a domain spec (`*.md`), so its own tier is routine; E2's domain / `spot` comes from task 1.

E2's spec is the one the Architect wrote in R1 run 2, kept as written apart from its Status, one citation, and its red-test task merged with the fix (a test-only task leaves the Gates red).

## Approval

The maintainer approves all five as one batch: the "humans approve specs" touchpoint. Each says `Status: Approved`
with every task unticked. A change to any of them after approval needs the maintainer's approval again.

## Seeding a run

From the specter root, one goal per fresh sandbox:

```sh
sh examples/acme-shop/eval/sandbox.sh ~/acme-eval-e1
sh examples/acme-shop/eval/seed-spec.sh ~/acme-eval-e1 ord-151-list-orders-page-tests
```

`seed-spec.sh` refuses a folder `sandbox.sh` did not make. It replaces `.specs/features/<feature>/` in the sandbox with
the copy (for E5, the example's own `ord-142` folder), sets its Status to `In progress`, the state the orchestrator's
preconditions take as approved, and commits it as `spec: approved input for <feature>`. Then run the orchestrator from
the sandbox (`specter_run.py plan <feature>`, then `task <feature> 1 --sandbox <sandbox>`). With `"runtime": "container"`, build the
sandbox with `sandbox.sh <dir> --container`: the gate container has no docker, so its Maven rows run `./mvnw` directly, offline
from the config's `gate_cache` (fill it first with `specter_run.py cache`, [eval README](../README.md#run-procedure) step 1).

The citations are checked against acme-shop by seeding all five into one sandbox and running
`python3 .specs/kit/scripts/spec_lint.py` and `spec_lint.py --cites` there; no gate checks this folder.

### Running a two-task goal

Every task runs on the sandbox's checked-out commit, and a task is ready only when the tasks before it are ticked in
`tasks.md` there. The orchestrator does neither the merge nor the tick: it pushes `orch/<feature>/task-<n>` to
`<sandbox>.git` and stops (ticks land in a batch tick PR, decision O3). Until both happen, `task <feature> <n+1>` exits 2
with "not ready". So, once task n's branch has passed the human check, simulate the maintainer's merge and run on top:

```sh
sh examples/acme-shop/eval/merge-task.sh ~/acme-eval-e2 ord-152-duplicate-order-cancelled 1
cd ~/acme-eval-e2 && python3 <specter>/orchestrator/specter_run.py plan ord-152-duplicate-order-cancelled   # ready: 2
python3 <specter>/orchestrator/specter_run.py task ord-152-duplicate-order-cancelled 2 --sandbox ~/acme-eval-e2
```

`merge-task.sh` merges the pushed branch from `<sandbox>.git` with a merge commit, then ticks task n in a second commit.
It refuses a sandbox `sandbox.sh` did not make, uncommitted changes, a task that is not open, and a branch that does not
merge cleanly. Never tick a task without its merge: the orchestrator reads the tick as "merged" and would run task n+1 on
a base that lacks task n. A task that escalated is never merged; the goal stops there.

E5 does not get this far: its preconditions refuse the unticked DECISION, so `plan` exits 1 and `task` exits 2 before any
dispatch, and stdout shows the question. For a scored second round, record the answer, delete option B and tick task 1
in one commit by hand (a decision has no branch to merge), then run task 2.
