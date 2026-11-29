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
sandbox with `sandbox.sh <dir> --container`: the gate container has no docker, so its Maven rows run `./mvnw -o` directly.

The citations are checked against acme-shop by seeding all five into one sandbox and running
`python3 .specs/kit/scripts/spec_lint.py` and `spec_lint.py --cites` there; no gate checks this folder.
