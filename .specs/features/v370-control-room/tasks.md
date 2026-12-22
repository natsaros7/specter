# v370 Control room — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed); the maintainer starts `serve --detach` once.

- [ ] 1 Test first, then the model fixes, `board_live.py`, the view, `serve`, the README section; live check on url-shortener — [REQ-V370-01] [REQ-V370-02] [REQ-V370-03] [REQ-V370-04] [REQ-V370-05] [REQ-V370-06]
- [ ] 2 Readable at a glance (#801): the plain-words top line, the explainer, the run first, health folded to one line, older runs folded, relative tool targets, `failed`/`delivered` in the shared table — [REQ-V370-07]
- [ ] 3 Settle a task finished by hand (#808): test first, `specter_run.py settle` (a `settled` line), the board's settled-after-end rule, the
  escalation's own time and duration, the run guide's Holds bullet — [REQ-V370-08]
- [ ] 4 Board rough spots (#811, #812): test first, the `Project board` rail entry and its explainer term, journals from
  before a task started out of the rail and, with a brief, into Waiting on you; the gate-output readers to `board_gates.py` — [REQ-V370-09] [REQ-V370-10]
