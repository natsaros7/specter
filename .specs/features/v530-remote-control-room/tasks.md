# v530 The control room from any browser — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). Nothing starts by itself on a factory host.

- [x] 1 **Settings and templates.** Test first: the env file, its checks, the rendered files · after: none — [REQ-V530-01] [REQ-V530-02] [REQ-V530-07]
- [x] 2 **The two scripts.** Setup, login, start, remove, and the live test · after: 1 — [REQ-V530-02] [REQ-V530-03] [REQ-V530-04] [REQ-V530-06] [REQ-V530-07] [REQ-V530-08]
- [x] 3 **One repository.** Test first: `serve --repo` · after: none — [REQ-V530-05]
- [x] 4 **Docs.** `docs/run-the-factory.md` (the steps), `docs/guardrails.md`, `orchestrator/README.md`, CHANGELOG · after: 1, 2, 3 — [REQ-V530-01] [REQ-V530-05]
