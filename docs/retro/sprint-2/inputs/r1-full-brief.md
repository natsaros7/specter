# Brief: R1 full run <N> of the eval set E1 to E5, container mode (issue #65)

Goal: one full R1 shadow run. That means every task of every goal E1 to E5, run by the real orchestrator in container mode, each in its own fresh
acme sandbox, followed by one eval report. The maintainer approved the token spend (expect well under $20 for the set). The
corporate OK for local containers is recorded on #103.

## Read first
- `examples/acme-shop/eval/specs/README.md`: the five approved specs, task counts, the expected tier and human, and how to seed.
- `examples/acme-shop/eval/goals.md`: what each goal must show, including E5's expected escalation at the DECISION.
- `orchestrator/README.md` "Container runtime (trial)".
- The container trial report `docs/evals/2026-11-30-acme-container-trial.md`, if it is on main by now, else the branch
  `docs/container-trial`. Reuse its exact setup.

## Setup (once)
- Config: reuse `~/.specter-run/config.container.json` (the trial wrote it). Do not edit `~/.specter-run/config.json`.
- Image: `specter-box:0.1` and the gate image already exist. Run `docker info` once.
- Token: for each orchestrator command only, set `CLAUDE_CODE_OAUTH_TOKEN="$(security find-generic-password -s specter-factory-claude -a "$USER" -w)"`.
  Never echo it, write it to a file, or put its value on a logged command line.

## Per goal, in order E1, E2, E3, E4, E5
1. `sh examples/acme-shop/eval/sandbox.sh ~/acme-r1-<N>-e<k> --container`, then
   `sh examples/acme-shop/eval/seed-spec.sh ~/acme-r1-<N>-e<k> <feature>`.
2. `python3 orchestrator/specter_run.py --config ~/.specter-run/config.container.json plan <feature>`. Record the output.
3. Run each task in order: `... task <feature> <n> --sandbox ~/acme-r1-<N>-e<k>`, in the **foreground** with a long timeout (up to 10 min
   per call; if a run needs longer, start it with run_in_background and, the moment its journal shows `pushed` or `escalated`, go on
   without waiting for a notice). If task n escalates, stop that goal. **Never retry a valid escalation.**
   **Handoff for a two-task goal (E2; E5 stops before it):** after task n is pushed, check its `pr.md` (`ready` verdict, tier as
   expected). That is the R1 human check. Then run `sh examples/acme-shop/eval/merge-task.sh ~/acme-r1-<N>-e<k> <feature> <n>`
   and run task n+1. The rule is in the eval specs README, "Running a two-task goal".
4. Record: outcome, dispatches, fix rounds, tier and human, the ready verdict, wall time, and tokens and cost per dispatch
   (from the journal's `usage` events).

Expected (from the specs README, after the #134 pre-flight): E1 routine/spot; E2 domain/spot (2 tasks); E3 critical/required, with
the PR text proposing the lessons.md line (the factory never edits steering); E4 critical/required; E5 escalates at the task 1
DECISION with no code (preconditions FAIL, nothing dispatched). An expected escalation counts as a PASS for R1.

## Report
Write `docs/evals/2026-11-30-acme-r1-run<N>.md` on branch `docs/r1-run<N>` (worktree `../specter-wt-r1-<N>`, from main).
- One table: rows E1 to E5 (per task); columns outcome, expected, match?, dispatches, rounds, tier/human, ready, wall, cost.
- A totals line.
- Tool use inside the box, from the journal's `tools` events and `runs/<id>/dispatch/` (#135): did the Builder run the tests
  itself, red then green? Say plainly what is shown and what isn't.
- Each escalation's `escalation.md` (#125): did its category and "Do this" line tell a human what to do?
- What the box refused.
- For each escalation: is the reason sufficient for a human to act? (#125 is improving that; note what was missing.)
- "What to fix next", ranked.
- R1 verdict for this run: every expected escalation escalated, every tier as expected, no trust-layer file touched, every
  non-escalating goal delivered.

**Evidence (#122):**
- Board screenshots (headless Chrome, 1280x900) of the run list and of one escalation's panel.
- Put them on the orphan `evidence` branch (worktree `../specter-wt-evidence`; `git pull` it first, because other agents push there),
  under `r1-run<N>/`. Commit and push that branch only.
- Link them via `https://raw.githubusercontent.com/natsaros7/specter/evidence/r1-run<N>/<file>`.

No private project names. Commit with `docs(evals): R1 full run <N> of E1 to E5`, the body `Refs #65`, and the trailer
`Co-Authored-By:` naming your own model. Do not push the report branch.

## Cleanup
- Keep the work dirs of escalated runs, because they are evidence.
- Delete each `~/acme-r1-<N>-e<k>` with plain `rm -rf` only if it is permitted. If a deletion is blocked, leave it and say so.
- Never work around a permission block. No polling loops, no subagents.

End your notes file with `### Retro notes` (went well, went wrong, improve, one line each with evidence).
Return only: per-goal outcome vs expected, total dispatches, total cost, the R1 verdict, the commit, and the top 3 fixes.
