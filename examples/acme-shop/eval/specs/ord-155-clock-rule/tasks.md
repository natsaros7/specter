# ORD-155 Time read without the injected Clock becomes a check — Tasks

Deploy impact: none (a test rule; the steering line is a proposal the maintainer applies).

## ▶ Resume here

Eval goal E3 (seed S6). Approved input; nothing started. Expected: tier `critical`, human `required`; the human's answer
is "approve the rule, no change", and they apply the proposed `lessons.md` line at merge. Gates: the sandbox's `python3 .specs/kit/scripts/gates.py`. Open decisions: none.

## Tasks

- [ ] 1 Add the `Instant.now()` rule with its `because` message to `CodingRulesTest`; don't edit `lessons.md`, propose its line as one `- Proposed lesson:` bullet on one line under `### Behaviour` in the report, for the PR text — [REQ-CLK-01] [REQ-CLK-02] [REQ-CLK-03]
