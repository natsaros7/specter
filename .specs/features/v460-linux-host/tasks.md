# v460 The factory on a Linux host — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). An operator's `token_cmd` keeps working; a
Linux host sets `SPECTER_APP_KEY_FILE` or a systemd credential.

- [x] 1 Test first: `app-token.sh`'s key sources and file checks, `orchestrator/tests/app_token_test.py` in o13 — [REQ-V460-01]
- [x] 2 Test first: the host's own Docker fix in the preflight and `tests/gates.sh`, o30 and `operations_test.py` — [REQ-V460-02]
- [x] 3 The run on the factory VM: gates bare; fix what breaks, each fix in design.md · after: 1, 2 — [REQ-V460-03]
  - Amended 2026-12-28: the egress probe, the task run to its PR and its `docs/evals/` report are dropped (the maintainer, 2026-12-27, relayed by the coordinator: "ok go on, skip the live linux run").
- [x] 4 The run docs, the chores page and the CHANGELOG entry · after: 1, 2 — [REQ-V460-04]
