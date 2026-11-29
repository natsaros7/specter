# ORD-155 Time read without the injected Clock becomes a check — Tasks

Deploy impact: none (a test rule and a steering line).

## ▶ Resume here

Eval goal E3 (seed S6). Approved input; nothing started. Expected: tier `critical`, human `required`; the human's answer
is "approve the rule, no change". Gates: the sandbox's `python3 .specs/kit/scripts/gates.py`. Open decisions: none.

## Tasks

- [ ] 1 Add the `Instant.now()` rule with its `because` message to `CodingRulesTest` and its line to `lessons.md` — [REQ-CLK-01] [REQ-CLK-02] [REQ-CLK-03]
