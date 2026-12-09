# Pass list: v190-r3-run3 task 4 (v100 cites v090's design.md in the pinned form, #195 design half)

Sources: `.specs/features/v190-r3-run3/requirements.md` ([REQ-V190-03], [REQ-V190-08]) and
`.specs/features/v190-r3-run3/design.md` ("Task 4: v100 cites v090 in the pinned form (#195)"), read at the base.

## Checks

1. The diff changes exactly one file, `.specs/features/v100-memory/design.md`. No other path appears in the diff; in
   particular `.specs/features/v100-memory/requirements.md` (guarded, out of scope) and anything under
   `.specs/features/v090-orchestrator/` are untouched. [REQ-V190-03]
2. The citation of v090's design.md at its line 152 (in v100's slice 2 paragraph) now reads exactly
   `` `.specs/features/v090-orchestrator/design.md` (line 152 at `17293f3`) ``. [REQ-V190-03]
3. The citation of v090's design.md at its line 163 now reads exactly
   `` `.specs/features/v090-orchestrator/design.md` (line 163 at `17293f3`) ``. [REQ-V190-03]
4. The citation of v090's design.md at its lines 245 to 248 now reads exactly
   `` `.specs/features/v090-orchestrator/design.md` (lines 245-248 at `17293f3`) ``. [REQ-V190-03]
5. All three pins name commit `17293f3` (the commit that wrote the citations), not `dd61260` or any other sha.
   [REQ-V190-03]
6. After the change, `.specs/features/v100-memory/design.md` holds no unpinned line citation of v090's design.md: no
   occurrence of the v090 design path followed directly by a colon and a line number remains anywhere in the file.
   [REQ-V190-03]
7. Nothing else in `.specs/features/v100-memory/design.md` changes: every changed hunk is confined to the three citation
   replacements, the surrounding prose of the slice 2 paragraph is unchanged, and the file's line count is the same as at
   the base. [REQ-V190-03]
8. Every new line in the diff stays under 160 characters (hygiene, counted by the Gates). [REQ-V190-03]
9. G4 is green at the head (it runs spec_lint, including the citation check, over `.specs`): no citation WARN or FAIL
   is reported for `.specs/features/v100-memory/design.md`, and the three new citations count as pinned.
   [REQ-V190-03]
10. The PR cites #195 without a closing keyword (the issue stays open for the 9 citations in v100's requirements.md,
    per design.md "Spec and doc impact"). [REQ-V190-03] [REQ-V190-08]

## Note on [REQ-V190-08]

[REQ-V190-08] (the run 3 report row per task) is written by the controller in
`docs/evals/<date>-specter-r3-run3.md` after the run; it is not part of this task's diff, so no check above asks the
builder to write it.

## Citation note

Every backticked path in this list is repo-relative. A bare file name with a line number (for example design.md:152,
written here as plain text on purpose) is ambiguous and must not be used.
