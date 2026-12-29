# v510 The final step without a session — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). A factory host needs `organize.final` and, for `checks`, the App's
Checks: read permission.

- [x] 1 **The stage and its state.** Test first: `organize.final`, the stage, result comments by tip, one part per pass, the limits · after: none — [REQ-V510-01] [REQ-V510-09]
- [x] 2 **Checks and the final review.** Test first: check runs at the tip, the wait, the story's diff through the review station · after: 1 — [REQ-V510-04] [REQ-V510-05]
- [x] 3 **The proof.** Test first: the check's author, the command and its environment, the pictures · after: 1 — [REQ-V510-02] [REQ-V510-03]
- [x] 4 **Fix, ready and the message.** Test first: the fix task, two attempts, the conditions for ready, back to draft, the one comment · after: 2, 3 — [REQ-V510-06] [REQ-V510-07] [REQ-V510-08]
- [x] 5 **Docs.** `docs/factory-config.md`, `docs/run-the-factory.md`, `docs/lifecycle.md`, `docs/guardrails.md`, both playbooks' "Until the code lands", CHANGELOG · after: 1, 2, 3, 4 — [REQ-V510-01] [REQ-V510-07]
