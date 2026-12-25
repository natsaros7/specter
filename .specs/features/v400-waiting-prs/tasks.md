# v400 Waiting PRs — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed); the served board picks it up on restart.

- [x] 1 Test first: `board_prs.py` refresh, needs, load; `board --refresh-prs` — [REQ-V400-01]
- [x] 2 Test first: the pane's as-of line and stale greying, the proof step — [REQ-V400-02]
- [x] 3 Test first: a delivered run's PR from its journal, joined with the refreshed list — [REQ-V400-03]
