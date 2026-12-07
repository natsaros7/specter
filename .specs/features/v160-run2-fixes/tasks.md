# v160 R3 run 2 fixes — Tasks

Deploy impact: specter-run mostly. Writers can stop with `## Decision needed`, which halts as `decision`, and briefs
mask flagged lines instead of withholding a whole section (task 1); the writer prompts gain a mode rule and box git advice, and
honor a refused edit as a decision (tasks 3, 10), the inspector prompt a mode blocker (tasks 3, 4); the brief's rung line becomes a list item and the
PR's implementer line names every round's model (task 5). Installed into projects on upgrade: `kit/roles/builder.md`
and `build-manager.md` (task 1) and, under D2 (a), `kit/scripts/gates.py`'s all-flagged summary (task 8).

## ▶ Resume here (2026-12-04)

- **Goal.** Fix what R3 run 2 showed (#329, report `docs/evals/2026-12-04-specter-r3-run2.md`) before run 3.
- **How.** Story branch `story/run2-fixes/integration`. Every task is delivered by hand (guarded or trust paths) on
  `story/run2-fixes/task-<n>`; the session merges each task PR into the story branch at the bar; the maintainer merges
  the story PR to `main`.
- **Decisions.** D1 (#398) decided (c) and D2 (#395) decided (a) by the maintainer 2026-12-04; see
  requirements.md "Decisions". Tasks 7 and 8 are unblocked. Task 2 starts with the live probe;
  its output goes on #307.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [x] 1 Halt as `decision` on a writer's or the pass list's `## Decision needed` section, quote it in the brief, and
  mask flagged lines of quoted sections instead of withholding them; test first in G6 o11 (#395, #399). Trust; deep
  adversarial review; the session merges into the story branch — [REQ-V160-01] [REQ-V160-02] [REQ-V160-10]
- [x] 2 Revise the box permission probe to reproduce run 2's `.sh` refusals, run it, record the exit on #307 and step 5;
  no gate case (live probe), G1 (#307). Trust tier; deep review; the session merges into the story branch — [REQ-V160-03] [REQ-V160-10]
- [x] 3 Tell writers to fall back to Bash in place on an `Edit` refusal and to keep file modes; make an unasked mode
  change an Inspector blocker; test first in G6 o4 and o5 (#307, #395). Trust; deep adversarial review; the session
  merges into the story branch · after: 1 — [REQ-V160-04] [REQ-V160-10]
- [x] 4 Say in `SHELL_BOX` how to run a git-using gate in the box, and in the inspector prompt that the orchestrator's
  gates decide; test first in G6 o6 (#396). Trust; deep adversarial review; the session merges into the story branch
  · after: 3 — [REQ-V160-05] [REQ-V160-10]
- [x] 5 Roster names and a bulleted `- rung:` line in the brief; every round's model in the PR's implementer line;
  test first in G6 o5, o7, o9 and o11 (#399). Orchestrator; deep review; the session merges into the story branch
  · after: 1 — [REQ-V160-06] [REQ-V160-10]
- [x] 6 Replace `Foreman` in the in-progress v090 and v110 specs; `git grep`, G2 and G4 (#399). Spec prose; standard
  review; the session merges into the story branch — [REQ-V160-07] [REQ-V160-10]
- [x] 7 Write the R3 run recipe `tests/live/dogfood/README.md`: held escalations before a run, the merge path after a
  delivered PR; waits for D1; G4 (#397, #398). Trust tier; deep review; the session merges into the story branch — [REQ-V160-08] [REQ-V160-10]
- [x] 8 Make v100 3's spec, `gates.py#evidence` and G6 o11 agree on the side D2 keeps; waits for D2; test first in
  G6 o11 and G3 under (a), G2 and G4 under (b) (#395). Trust; deep adversarial review; the session merges into the
  story branch — [REQ-V160-09] [REQ-V160-10]
- [x] 10 Replace task 3's Bash fallback: a refused `Edit`/`Write` becomes a `## Decision needed` section and the run
  halts as `decision` (the account's managed `ask` rule on `.sh` edits; maintainer 2026-12-07, #402); test first in G6
  o4. Trust; deep adversarial review; the session merges into the story branch · after: 3 — [REQ-V160-04] [REQ-V160-10]
- [x] 9 The final story PR to `main`, summary first; the maintainer merges it (#329) · after: 1, 2, 3, 4, 5, 6, 7, 8, 10 — [REQ-V160-10]
