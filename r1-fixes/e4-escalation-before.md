# Escalation: ord-156-currency-rule-in-order-api task 1

## What happened

- category: gates red after the cap
- round: 2
- dispatches: 4
- cost so far: $1.0724
- reason:

```text
gates still red after 2 fix rounds
```

## Do this

Read the failing output below; fix the spec or the code in the sandbox.

A rerun (`python3 ~/Developer/projects/specter/orchestrator/specter_run.py task ord-156-currency-rule-in-order-api 1 --sandbox ~/acme-r1-1-e4`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, a build or an IDE: an agent may have planted repo config in it.

## Evidence

Output: gate-2.out

```text
FAIL cite features/ord-156-currency-rule-in-order-api/requirements.md: `orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19` no such file
spec-lint --cites: 1 FAIL of 14 citation(s)
GATE FAILED: G5 Citations (exit 1)
```

## Paths

- run: 20261130T090301-27849
worktree: ~/.specter-run/work/20261130T090301-27849/task
base worktree: ~/.specter-run/work/20261130T090301-27849/base
reports: ~/.specter-run/work/20261130T090301-27849/reports

## Gate outputs

- ~/.specter-run/work/20261130T090301-27849/reports/gate-0.out
- ~/.specter-run/work/20261130T090301-27849/reports/gate-1.out
- ~/.specter-run/work/20261130T090301-27849/reports/gate-2.out
