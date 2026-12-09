# v095 Review scaling — Design

Low risk to users (kit script, docs, one lint WARN, eval fixtures). `sort_diff.py` is trust-adjacent: review it as
trust-layer code. Reasoning lives in the
[factory design](../../../docs/superpowers/specs/2026-11-28-software-factory-design.md); the step-by-step plan is
`docs/superpowers/plans/2026-11-28-review-scaling.md`.

## Approach ([REQ-V095-01] [REQ-V095-02] [REQ-V095-03] [REQ-V095-04])

| Where | What |
|---|---|
| `kit/scripts/sort_diff.py` | New. Imports the git helpers and guarded globs from `tiers.py`; runs from the trusted base copy like `tiers.py` ([REQ-V095-01]) |
| `kit/docs/pipeline.md`, `kit/docs/review-loop.md`, feature `tasks.md`, onboarding | The two PR blocks and the reading order ([REQ-V095-02]) |
| `kit/scripts/spec_lint.py` | `steering_max_lines` WARN, read like `drift_max_age_days` ([REQ-V095-03]) |
| `examples/acme-shop/eval/` | Goal E6 and `planted/` patches ([REQ-V095-04]) |

Classes, in precedence order: hot spot, then logic, then mechanical. Mechanical needs proof: a 100% rename, an
import-only or whitespace-only change, a build-file version bump, a generated-path glob, or a named recipe the script
re-runs to the same result. Anything else is logic. A mode change, an added file and an import in a language where
imports execute code are logic, so a label never hides logic. The sort runs from the trusted base copy, like `tiers.py`.

`shortcut: per-file, not per-hunk; a file with one logic hunk is all logic. Per-hunk when mechanical files with a stray
logic line start hiding real changes in the eval reports.`

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Per-file classes (chosen)** | Shrinks and sorts what reaches the maintainer | A file with one logic hunk is all logic | Revert the PR to undo | — |
| "The maintainer reviews harder" | not recorded | not recorded | not recorded | Doesn't scale |
| "AI review replaces human review for all tiers" | not recorded | not recorded | not recorded | Breaks G-d |
| Per-hunk classes (the upgrade) | not recorded | not recorded | not recorded | Later: stray logic lines start hiding real eval-report changes |

**Reversibility:** "Revert the PR to undo; nothing is enforced by `ready.py`."

## Tests

- Section 28: hot-spot line ranges printed (`+added -removed` counts); rename with edits is logic; import-only change to a security class is a hot spot; deleted source file
  and binary file are logic; path with spaces; bad argument and git failure exit 2.
- Section 28b: 201-line steering file warns, 200 does not, root `AGENTS.md` of 250 warns, null turns it off.
- E6: five patches apply cleanly; the catch rate itself is a measurement, run by hand.

## Rollout / rollback

Docs and script only. `steering_max_lines` can be set to null per project. Revert the PR to undo; nothing is enforced
by `ready.py`.

## Spec and doc impact

- [v090 requirements](../v090-orchestrator/requirements.md): O5 amended by the factory design (Claude only, fresh
  context); no edit to v090 in this feature.
- `kit/docs/upgrading.md`: key lines under 0.13.0 for the new keys.
