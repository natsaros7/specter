# Pass list: v130-dogfood-run1, task 2 (Trade-offs for v100 and v110, #221 part A)

Sources: requirements.md [REQ-V130-01] acceptance and design.md "### Task 2", both read at the base.

1. The diff changes exactly two files: `.specs/features/v100-memory/design.md` and
   `.specs/features/v110-quality/design.md`. No other path is touched, including either feature's `requirements.md` or
   `tasks.md`, `.specs/spec-kit.json` and `.specs/kit/`. [REQ-V130-01]
2. The diff for each file only adds lines. No existing line is removed or changed, and the only added lines are the new
   `## Trade-offs` section. [REQ-V130-01]
3. v100-memory/design.md has exactly one new `## Trade-offs` heading. It sits directly above the line
   `## Decisions (accepted by the maintainer on 2026-11-29)`, with nothing between the new section and that heading
   apart from blank lines. [REQ-V130-01]
4. v110-quality/design.md has exactly one new `## Trade-offs` heading. It sits directly above `## Decisions`, with
   nothing between the new section and that heading apart from blank lines. [REQ-V130-01]
5. The v100 section has one table with exactly the header `#` | `Chosen` | `Other options and their trade-offs` and
   exactly six rows, O1 to O6, in that order. [REQ-V130-01]
6. In each v100 row, `Chosen` matches the answer the file's "Decisions" section records for that O-number. The third
   column holds only that O-number's other options and their text, quoted from "Open questions". No option, cost or
   reason in the row is missing from the base file. [REQ-V130-01]
7. Directly under the v100 table there is exactly this line: "Scope rows S1 to S6: see their Why column in the table under
   'Settled in review round 1'." The S1 to S6 rows are not copied into the section. [REQ-V130-01]
8. The v110 section has one table with exactly the header `#` | `Decision` | `Chosen` | `Alternatives` and exactly
   four rows, D1 to D4, in that order. `Decision` and `Chosen` are quoted from that D-row in the file's "Decisions"
   section. [REQ-V130-01]
9. Each v110 row's `Alternatives` cell reads `not recorded in this file`, unless that D-row's own text in "Decisions"
   names another option. In that case the cell quotes that text and nothing more. [REQ-V130-01]
10. Neither new section has a **Fit** line or a **Reversibility** line, or any other text that does not come from the
    same file at the base. No decision, REQ ID or task is added, removed or reworded. [REQ-V130-01]
11. G4 is green. Its `spec_lint --specs .specs` output has no "design.md has no '## Trade-offs' section" WARN for
    v100-memory or for v110-quality, and no new WARN or error for either feature. [REQ-V130-01]
12. The task stays in the docs tier: every changed path matches `.specs/features/*/design.md`, as design.md's tier
    table requires. The gates and tier label show docs, with a standard reviewer and spot human review.
    [REQ-V130-04]
