# v095 Review scaling — Tasks

Deploy impact: none (a kit script, docs, one lint WARN with a config key to turn it off, eval fixtures)

## ▶ Resume here (2026-11-28)

- **Goal.** Make a big PR safe to skim: change sort, Behaviour and Where to look blocks, steering line budget, and the
  planted-bug eval goal. Plan: `docs/superpowers/plans/2026-11-28-review-scaling.md`.
- **Branch.** `feat/review-scaling` (worktree `specter-wt-review`).
- **Now.** Tasks 1 to 6 committed on branch feat/review-scaling, PR pending (not merged).
- **Next.** 1) the PR and Nikos's merge; 2) the E6 run (token spend, Nikos OKs, #65); 3) the v090 slice-1 plan.
- **Open.** The E6 threshold (5 of 5 on two runs) comes from the plan; the maintainer confirms it. Cap numbers come from the factory design.
- **Gates.** `sh tests/gates.sh --docker` (G1 to G4); per task `SELFTEST_ONLY=<28|28b> sh tests/selftest.sh` first.

- [x] 1 Spec in `.specs/features/v095-review-scaling/` — [REQ-V095-01] [REQ-V095-02] [REQ-V095-03] [REQ-V095-04]
- [x] 2 `sort_diff.py`, the change sort, with selftest section 28 and the upgrading key lines (`hot_globs`, `generated_globs`) — [REQ-V095-01]
- [x] 3 The Behaviour and Where to look PR blocks in pipeline, review-loop, tasks template and onboarding — [REQ-V095-02]
- [x] 4 Steering line budget in `spec_lint.py` (selftest 28b) — [REQ-V095-03]
- [x] 5 Planted-bug eval goal E6 and five patches — [REQ-V095-04]
- [x] 6 Close-out: CHANGELOG, G1 to G4 green, gate-review, PR with Gates and Review blocks — [REQ-V095-01] [REQ-V095-02] [REQ-V095-03] [REQ-V095-04]
