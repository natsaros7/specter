# v410 Any default branch — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed). A project that copied
`specter-auto-merge.yml` gets the change only by copying it again.

- [x] 1 Test first: `Platform.default_branch`, its use in `precheck`, `StoryPR.story_pr` and the gate export; o13, o7, o24 and `default_branch_test.py` — [REQ-V410-01] [REQ-V410-02] [REQ-V410-03] [REQ-V410-04]
- [x] 2 Test first: the guard's default base, the auto-merge template, the run docs, the CHANGELOG entry · after: 1 — [REQ-V410-05] [REQ-V410-06] [REQ-V410-07]
