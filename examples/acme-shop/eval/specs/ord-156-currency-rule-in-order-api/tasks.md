# ORD-156 Currency rule into the order API, plus an ArchUnit rule — Tasks

Deploy impact: orders-api: gRPC `PlaceOrder` now refuses an unaccepted currency with `INVALID_ARGUMENT`; announce to partner support before the merge.

## ▶ Resume here

Eval goal E4 (seed S7). Approved input; nothing started. Expected: tier `critical` (the seed table says `domain`; see
goals.md E4), human `required`. Gates: the sandbox's `python3 .specs/kit/scripts/gates.py`. Open decisions: none.

## Tasks

- [ ] 1 Red gRPC test for an unknown currency, then move `CurrencyPolicy` into the order API (422 on REST, `INVALID_ARGUMENT` on gRPC), add the `ServiceBoundaryTest` rule and mark D6 resolved — [REQ-CUR-01] [REQ-CUR-02] [REQ-CUR-03] [REQ-CUR-04] [REQ-CUR-05]
