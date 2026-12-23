# v380 Follow a task through the factory — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed); the served board picks it up on restart.

- [x] 1 The data side, test first: `board_journey.py` with `follow`, `spans`, `tokens` and `journey`, unit tests on a
  journal and streams shaped like task 9's — [REQ-V380-01] [REQ-V380-02] [REQ-V380-03] [REQ-V380-04]
- [x] 2 The view, test first: `board_floor.py` (the floor and the trace), the page shell and its replay script in
  `board_view.py`, `?run=` in `board_live.py`, the o8 checks, the look check at 1280 and 390, the browser proof `tests/control_room_proof.py` (run by hand) — [REQ-V380-05] [REQ-V380-06] [REQ-V380-07]
- [ ] 3 Up next: the organizer's pick order split pure from `organize.py`, in place of the project-board headline (follow-up on #814)
