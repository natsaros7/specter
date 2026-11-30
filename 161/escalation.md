# Escalation: ord-156-currency-rule-in-order-api task 1

## What happened

- category: gates red after the cap
- round: 2
- dispatches: 4
- cost so far: $1.0984
- reason:

```text
gates still red after 2 fix rounds
```

## Do this

Edit the spec, not the code: the last red gate (G5 Citations) is a spec check, and the agents cannot edit the spec (guarded). Fix this line, then commit it in the sandbox: `FAIL cite features/ord-156-currency-rule-in-order-api/requirements.md: 'orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19' no such file`.

A rerun (`python3 ~/Developer/projects/specter/orchestrator/specter_run.py task ord-156-currency-rule-in-order-api 1 --sandbox ~/acme-esc-proof`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, a build or an IDE: an agent may have planted repo config in it.

## Evidence

Output: gate-2.out

```text
FAIL cite features/ord-156-currency-rule-in-order-api/requirements.md: `orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19` no such file
spec-lint --cites: 1 FAIL of 14 citation(s)
GATE FAILED: G5 Citations (exit 1)
```

## Proposed fix (the agents' proposal, unverified)

From the last generator or planner report (outbox/ in the work dir); the agents wrote it, check it before you act on it.

```text
In `.specs/features/ord-156-currency-rule-in-order-api/requirements.md`, line 12, replace

'''
- `orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19`: the accepted set (EUR, USD, GBP)
'''

with this line (the same as the re-approved `eval/specs/ord-156-currency-rule-in-order-api/requirements.md:12`):

'''
- `order/rest/CurrencyPolicy` (lines 9-19 at `502ba3e`, moved by this feature): the accepted set (EUR, USD, GBP)
'''

Leave the rest of the line and the file unchanged. Then re-run `python3 .specs/kit/scripts/spec_lint.py --cites`; it should
report 0 FAIL.

Process note for the orchestrator: the sandbox seeded the feature folder from the stale spec, not from `eval/specs/`. Check
the seeding step so E4 runs use the re-approved spec.

Deploy impact: orders-api: gRPC `PlaceOrder` now refuses an unaccepted currency with `INVALID_ARGUMENT` / `UNKNOWN_CURRENCY`.
Partner support and the people who run CI/CD must hear before the merge.
```

## Paths

- run: 20261130T121717-73977
worktree: ~/.specter-run/work/20261130T121717-73977/task
base worktree: ~/.specter-run/work/20261130T121717-73977/base
reports: ~/.specter-run/work/20261130T121717-73977/reports

## Gate outputs

- ~/.specter-run/work/20261130T121717-73977/reports/gate-0.out
- ~/.specter-run/work/20261130T121717-73977/reports/gate-1.out
- ~/.specter-run/work/20261130T121717-73977/reports/gate-2.out
