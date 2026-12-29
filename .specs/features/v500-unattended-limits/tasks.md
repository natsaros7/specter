# v500 Limits for an unattended factory — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). A factory host gets the story check at its next
update; the other limits need config keys, and `control.py` needs a timer.

- [ ] 1 **The story check before every agent run.** Test first: `spend.py`, `cap_usd` on the `dispatch` line, the check in `dispatch_once`, a limit as a wait with one comment · after: none — [REQ-V500-01] [REQ-V500-02] [REQ-V500-04] [REQ-V500-10]
- [ ] 2 **Day and month limits, more budget.** Test first: `day_usd`, `month_usd`, `more_usd`, the `specter:more-budget` events, `--budget` for the task child · after: 1 — [REQ-V500-02] [REQ-V500-03] [REQ-V500-05]
- [ ] 3 **The allowance wait.** Capture the CLI's result line first, then the pattern, the wait file and its steps · after: 1 — [REQ-V500-06]
- [ ] 4 **The pick label.** Test first: `pick_label`, the two-label skip, `onboard.py` · after: none — [REQ-V500-07]
- [ ] 5 **The factory-wide stop.** Test first: the control issue in `Platform.check`, `control.py` with the stop and the status comment · after: 2, 3 — [REQ-V500-08] [REQ-V500-09]
- [ ] 6 **Docs.** The files design.md names, the amended line in v210, the CHANGELOG entry · after: 1, 2, 3, 4, 5 — [REQ-V500-10]
