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

Edit the spec, not the code: the last red gate (G5 Citations) is a spec check, and the agents cannot edit the spec (guarded). Fix this line, then commit it in the sandbox: FAIL cite features/ord-156-currency-rule-in-order-api/requirements.md: `orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java:9-19` no such file.

A rerun (`python3 ~/Developer/projects/specter/orchestrator/specter_run.py task ord-156-currency-rule-in-order-api 1 --sandbox ~/acme-r1-1-e4`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, a build or an IDE: an agent may have planted repo config in it.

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
In `.specs/features/ord-156-currency-rule-in-order-api/requirements.md` line 12, remove the line citation from the deleted file. Keep the evidence with the base commit as plain text, which `--cites` does not resolve. For example:

'''
- `order/rest/CurrencyPolicy` (lines 9-19 at `502ba3e`, moved by this feature): the accepted set (EUR, USD, GBP)
'''

Or point the citation at the new location instead: `orders-api/src/main/java/com/acme/shop/orders/order/CurrencyPolicy.java:9-15`.

The other citations in that section (`OrderController.java:36-39`, `PartnerOrdersService.java:37-50`, `OrderService.java:34-41`) still resolve and pass G5. Their line numbers now point at slightly shifted code, so the same edit could refresh them; this is optional for the gate.

Going forward, `new-feature.md` should not let base-state "Why" citations point at files the feature deletes, or should pin them to a commit as text.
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
