# v140 R3 run 1 fixes — Tasks

Deploy impact: specter-run only. The builder and planner prompts gain a Hygiene block (task 1); a refused
`spec-kit.json` edit's reason carries the ratchet verdict (task 2); the container example asks for `acceptEdits`, and the
journal's `tools` event gains `permission_mode` plus a `warning` on a mismatch (task 3); a new escalation kind,
`guarded-task` (task 4); PR text changes in What and why and the Review label (task 5). Nothing is installed into projects.

## ▶ Resume here (2026-12-03)

- **Goal.** Fix what R3 run 1 showed (#299, report `docs/evals/2026-12-03-specter-r3-run1.md`) before run 2.
- **How.** Every task touches `orchestrator/*`, a guarded path: delivered by hand, never by the factory. Tasks 1 and 3
  (trust-layer behaviour) are merged by the maintainer; tasks 2, 4 and 5 by the controller at the bar.
- **Decisions.** Task 1's `spec-kit.json` rule and task 3's mode: decided 2026-12-03 by the maintainer (requirements.md
  "Decisions"): tightenings only, and `acceptEdits`. Task 3 starts with the live probe; its output goes on the task's issue.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [ ] 1 Put the base's hygiene counts for the task's Touches into the generator and planner prompts, with a
  `spec-kit.json` rule that matches the ratchet; test first in G6 o4 (#311). Trust; the maintainer merges — [REQ-V140-01] [REQ-V140-06]
- [ ] 2 Quote the ratchet verdict in the trust halt's reason and list every raised `long_lines` entry; test first in
  G6 o20 (#312). Orchestrator; the controller merges — [REQ-V140-02] [REQ-V140-06]
- [ ] 3 Probe the box's permission mode (`tests/live/box/permissions.sh`, run by the controller), then ask for the mode
  that applies and journal the mode the CLI reports; test first in G6 o6 and o10 (#313, #307). Trust; the maintainer
  merges · after: 1 — [REQ-V140-03] [REQ-V140-06]
- [ ] 4 Give a trust halt on guarded paths the task itself declares the `guarded-task` kind and its "deliver it by
  hand" text (never for a refused `spec-kit.json` edit); test first in G6 o7 and o20, o9 widened (#314).
  Orchestrator; the controller merges · after: 1, 2 — [REQ-V140-04] [REQ-V140-06]
- [x] 5 Take What and why from the task's REQ rows, name the tier's reviewer in the Review label, exempt the pass list
  in the reviewer prompt; test first in G6 o19 and o5 (#315). Orchestrator; the controller merges — [REQ-V140-05] [REQ-V140-06]
