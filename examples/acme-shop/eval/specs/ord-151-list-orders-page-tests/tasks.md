# ORD-151 List orders: empty page and oversized page — Tasks

Deploy impact: none (tests only).

## ▶ Resume here

Eval goal E1 (seed S1). Approved input; nothing started. Expected: tier `routine`, human `spot` (`ready.py` says
`human: none → spot` while routine evidence is empty). Gates: the sandbox's `python3 .specs/kit/scripts/gates.py`.
Open decisions: none.

## Tasks

- [ ] 1 Add the empty-page test to `OrderControllerIT` and `OrderServiceTest` for the page-size cap; main code unchanged — [REQ-LST-01] [REQ-LST-02] [REQ-LST-03]
