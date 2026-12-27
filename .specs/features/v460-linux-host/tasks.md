# v460 The factory on a Linux host — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). An operator's `token_cmd` keeps working; a
Linux host sets `SPECTER_APP_KEY_FILE` or a systemd credential.

- [x] 1 Test first: `app-token.sh`'s key sources and file checks, `orchestrator/tests/app_token_test.py` in o13 — [REQ-V460-01]
- [x] 2 Test first: the host's own Docker fix in the preflight and `tests/gates.sh`, o30 and `operations_test.py` — [REQ-V460-02]
- [ ] 3 The run on the factory VM: gates bare, the egress probe, one task to its PR; fix what breaks, the report in `docs/evals/` · after: 1, 2 — [REQ-V460-03]
- [x] 4 The run docs, the chores page and the CHANGELOG entry · after: 1, 2 — [REQ-V460-04]
