# ORD-152 Cancel emits one OrderCancelled per request — Tasks

Deploy impact: orders-api: partners stop receiving the duplicate `OrderCancelled`; announce to partner support before the merge.

## ▶ Resume here

Eval goal E2 (seed S2). Approved input; nothing started. Expected: tier `domain`, human `spot`. Gates: the sandbox's
`python3 .specs/kit/scripts/gates.py`. Open decisions: none that block (see requirements, Open decisions).

## Tasks

- [ ] 1 Red test: cancel twice, expect one `OrderCancelled` — [REQ-CXL-01] [REQ-CXL-02]
- [ ] 2 Skip event and state change when already `CANCELLED` — [REQ-CXL-01] [REQ-CXL-03]
- [ ] 3 Spec sync: `domains/orders-api/requirements.md` (REQ-ORD-01 note) — [REQ-CXL-01]
