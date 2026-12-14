# V241 Dogfood recipe: build the box image on the run's Docker profile — Tasks

Deploy impact: none (one hand-run doc under `tests/live/`; no code, config, installer or CI change).

## ▶ Resume here (2026-12-11)

- **Goal.** specter#583: section 1 of the dogfood recipe makes the operator check, and build if missing, the box image on the run's
  Docker profile, so a new profile no longer turns into a failed first dispatch and a `specter:escalated` hold.
- **How.** Story branch `story/dogfood-box-image-step/integration`; task branch `story/dogfood-box-image-step/task-1`.
- **Decided.** Q1 a (new step 2, after the checkout), by the planner. No open decision.
- **Gates.** `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured); `python3 kit/scripts/spec_lint.py --specs .specs
  v241-dogfood-box-image-step` 0 FAIL.

- [x] 1 **Add the box image step to section 1.** New step 2 verbatim from design.md; renumber steps 2-8 to 3-9 — [REQ-V241-01] [REQ-V241-02] [REQ-V241-03] [REQ-V241-04]
  Touches: `tests/live/dogfood/README.md` (section 1 only).
  Goal: a run on a new Docker profile builds `specter-box:0.2` (or its config's `box_image`) before the first dispatch
  Read: design.md Approach (the step's exact text and why step 2); `tests/live/dogfood/README.md` lines 7 to 21
  Do: insert the design's step text as step 2, directly below step 1; renumber today's steps 2 to 8 as 3 to 9, changing only the
  leading number of each; touch no other line of the file
  Verify: the design's Tests (both greps, the numbering awk prints `1.` to `9.`, the diff stays inside section 1, no line over 160
  characters added)
- [x] 2 **Gate green.** Run the gates in full and record each rc · after: 1 — [REQ-V241-05]
  Touches: none (a run, no file).
  Do: `sh tests/gates.sh --docker`, then `python3 kit/scripts/spec_lint.py --specs .specs v241-dogfood-box-image-step`; confirm the
  story diff names only `tests/live/dogfood/README.md` and this `tasks.md`
  Verify: `gates.sh` exits 0 with G1, G2, G3, G4 and G6 each rc 0; spec_lint prints 0 FAIL
- [ ] 3 **Story PR.** The story PR from `story/dogfood-box-image-step/integration` to `main`, per final-pr.md · after: 1, 2 — [REQ-V241-05]
  Touches: the PR body; this feature's `requirements.md` Status set to `Done <date> (<PR>)` per sync.md.
  Do: open the story PR with sections per `kit/playbooks/final-pr.md` and `Deploy impact: none`; tick tasks 1 and 2
  Verify: `python3 kit/scripts/pr_body.py check --pr <n> --repo <owner/name>` clean; gates green at the head
