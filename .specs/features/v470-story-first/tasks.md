# v470 Control room: stories first, runs inside them — Tasks

Deploy impact: none for installed projects (`orchestrator/` is not installed); the served control room shows it after a restart.

One branch, one builder, one PR into main. The factory does not run on specter, so a session builds it.

- [ ] 1 **The numbers and the waits.** Test first: today's cost with the organizer's, one waiting count that includes stories, no
  run from a `cache` journal, the chip that wraps and the heading's margin (#899, #900) — [REQ-V470-05] [REQ-V470-07]
- [ ] 2 **The story's stations.** Test first: `stations` and `waits` in `board_story.py`, with title, PR urls, times and costs — [REQ-V470-01]
- [ ] 3 **The PRs' state.** Test first: `board --refresh-prs` keeps the story and spec PRs' state — [REQ-V470-06]
- [ ] 4 **The front page.** Test first: `board_home.py`, the three sections, the folds, runs without a story, the static page — [REQ-V470-02] [REQ-V470-08]
- [ ] 5 **The story page.** Test first: `board_lane.py`, the query in `board_live.py`, the task bars, the way to a run and back — [REQ-V470-03] [REQ-V470-04]
- [ ] 6 **Look, proof and docs.** At 1280 and 390, light and dark: look check, browser proof with pictures in the PR, the gallery page, the docs
  and the CHANGELOG — [REQ-V470-07]
