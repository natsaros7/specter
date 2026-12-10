# Pass list: v190-r3-run3 task 5 (Trade-offs for the example's ord-142, #221)

Scope: [REQ-V190-04]. [REQ-V190-08] is met by the run 3 report the controller writes, not by this task's diff, so no
check below asks this diff for it.

Paths below are relative to `examples/acme-shop/.specs/features/ord-142-request-timestamp-validation/`.

1. Only two files change: `design.md` and `tasks.md`, both in that directory. Nothing under
   `examples/acme-shop/eval/specs/` changes, nothing outside `examples/acme-shop/.specs/` changes, and no repo-root
   `.specs/` file changes. [REQ-V190-04]
2. `design.md` gains exactly one `## Trade-offs` heading, placed directly above the existing `## Tests` heading. No
   other heading in `design.md` is added, removed or renamed. [REQ-V190-04]
3. Under `## Trade-offs` there is a **Considered:** table in the shape of `kit/templates/feature/design.md`: the same
   columns in the same order as the template's table (Option, Gains, Costs, Ops impact, Why not). [REQ-V190-04]
4. The table has exactly three rows: Option A, Option B and do nothing. [REQ-V190-04]
5. No row is marked chosen: no option name is bolded the way the template marks the chosen row, and no Why not cell
   holds the template's chosen-row marker (`—`). [REQ-V190-04]
6. The Why not cell of the Option A row and of the Option B row both say `decided at task 1`. [REQ-V190-04]
7. Every Gains, Costs and Ops impact cell, and the do-nothing row's Why not cell, quotes or condenses text that is
   already in ord-142's `requirements.md` or `design.md` at the base. A cell that holds a claim, number or mechanism
   found in neither file is invented, and that fails this check. [REQ-V190-04]
8. Any **Fit** line and **Reversibility** line under `## Trade-offs` uses only text from ord-142's spec. A Fit line does
   not name a winning option. Option A's rollback, if stated, matches ord-142's `## Rollout / rollback` section.
   [REQ-V190-04]
9. Every other line of `design.md` is unchanged. Both option sections (Option A and Option B) are still there in full,
   because the decision stays open until task 1. [REQ-V190-04]
10. In `tasks.md`, only task 1's line changes. The phrase "delete the unused option from this spec" becomes "move the
    unused option into a Trade-offs row and delete its section", and the rest of that line is the same as at the base,
    character for character. No other line of `tasks.md` changes, and no checkbox changes state. [REQ-V190-04]
11. No REQ, acceptance criterion, decision or task in ord-142 is added, removed or reworded, apart from the task 1
    phrase in check 10. [REQ-V190-04]
12. G2 is green at the head. G2 runs `spec_lint --specs examples/acme-shop/.specs`, which must give no Trade-offs WARN
    for ord-142-request-timestamp-validation. [REQ-V190-04]
