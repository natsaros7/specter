# Pass list: v190-r3-run3 task 2 (Trade-offs for v090 and v095, #221)

Sources: `.specs/features/v190-r3-run3/requirements.md` ([REQ-V190-01], [REQ-V190-08]) and design.md "Task 2" and
"Tests", read at the base.

## Acceptance checks

1. The diff touches only `.specs/features/v090-orchestrator/design.md` and
   `.specs/features/v095-review-scaling/design.md` (the task's Touches). No other file changes, and no `requirements.md`,
   `tasks.md` or `.specs/spec-kit.json` is edited. [REQ-V190-01]
2. v090 design.md: the only changed line is the heading `## Alternatives considered`, which becomes `## Trade-offs`.
   The hunk is exactly one line removed and one line added, so the file's line count stays the same and no line
   number moves. The table under the heading (Option, Pros, Cons, Ops impact; five options) is byte-identical.
   [REQ-V190-01]
3. v090 design.md has exactly one `## Trade-offs` heading, and no other `## Alternatives considered` heading is left
   that would make a second options section. [REQ-V190-01]
4. v095 design.md gains one new `## Trade-offs` section, placed directly above the existing `## Tests` heading. The
   diff to this file only adds lines: no existing line is removed or reworded. [REQ-V190-01]
5. The v095 section uses the table shape of `kit/templates/feature/design.md`: a Considered table with the template's
   column headers, in its order, and one row per option. [REQ-V190-01]
6. The v095 table has these rows and no others. Each row's text is quoted or traceable to one of the two named sources:
   - the chosen approach (per-file classes);
   - "the maintainer reviews harder";
   - "AI review replaces human review for all tiers";
   - the per-hunk upgrade, from v095's own `shortcut:` line.

   The reasons in the cells match the line in `docs/superpowers/specs/2026-11-28-software-factory-design.md` that
   starts "For review scaling, the alternatives were", or v095's `shortcut:` line. No cell holds a claim found in
   neither source. [REQ-V190-01]
7. Every v095 cell that neither source fills reads exactly `not recorded`. No cell is left blank and none holds an
   invented value. [REQ-V190-01]
8. v095's Reversibility line quotes v095's own Rollout / rollback text, and the new section has no `**Fit:**` line.
   [REQ-V190-01]
9. No decision changes in either file: the chosen option is still the one each spec already adopts, and no REQ ID,
   task or other section text changes. [REQ-V190-01]
10. G4 is green at the head. `spec_lint --specs .specs` prints no `## Trade-offs` WARN for v090-orchestrator or
    v095-review-scaling, and the v090 line-count/citation checks G4 runs still pass. [REQ-V190-01]
11. The PR cites #221 without a closing keyword (`Fixes`/`Closes`/`Resolves`), because #221 stays open for ord-142
    (design.md "Spec and doc impact"). [REQ-V190-01]

## Note on [REQ-V190-08]

Task 2 carries [REQ-V190-08] only as a run 3 task. The row in `docs/evals/<date>-specter-r3-run3.md` is written by the
controller after the run, outside this task's diff, so no check above covers it. The builder must not create or edit
that report in this task.
