# Pass list: v190-r3-run3 task 8 (ONBOARDING base copy; Gates as its own step, #95)

Sources: `.specs/features/v190-r3-run3/requirements.md` [REQ-V190-07], design.md "Task 8", tasks.md task 8.

## Acceptance checks

1. **Scope.** The diff changes exactly one file: `kit/templates/ONBOARDING.md`. No other path appears, in particular
   not `examples/acme-shop/.specs/ONBOARDING.md`, no `.sh` file, no guarded path (`.specs/spec-kit.json`, any
   repo-root `.specs/features/*/requirements.md` or `tasks.md`), and no `CHANGELOG.md` (design.md Task 8 Touches).
   [REQ-V190-07]
2. **Hunks stay in "How to work a change".** Every changed line of `kit/templates/ONBOARDING.md` lies inside the
   "How to work a change" section; every line outside it is unchanged, and steps 1 to 4 of that list are unchanged.
   [REQ-V190-07]
3. **Step 5 keeps its content.** Step 5 still holds its Behaviour and Where to look text, word for word apart from
   the added base-copy sentence. [REQ-V190-07]
4. **Names the command.** Step 5 says where `/tmp/specter-base` comes from by naming the command
   `git worktree add --detach /tmp/specter-base <base sha>`, with exactly that path, the `--detach` flag and a
   base-sha placeholder. [REQ-V190-07]
5. **Names the review-loop step.** The same sentence says that step 3 of `.specs/kit/docs/review-loop.md` runs that
   command. It uses that path, which is the one an installed project has, and step number 3. [REQ-V190-07]
6. **Gates leaves step 5.** Step 5 no longer ends with, or holds, "Then **Gates.**". [REQ-V190-07]
7. **Gates is numbered step 6.** A new numbered list item 6 starts with **Gates.** and carries the same words that
   followed "Then **Gates.**" on the base. No Gates wording is added, dropped or reworded. [REQ-V190-07]
8. **Renumbering.** Docs, Review and Deploy impact are numbered 7, 8 and 9, and their text is unchanged apart from
   the number. The list runs 1 to 9 with no gap and no duplicate, and stays one Markdown ordered list: no blank line or
   indent change splits it. [REQ-V190-07]
9. **Hygiene.** Every added or changed line is under 160 characters. [REQ-V190-07]
10. **Gates.** G3 and G4 are green at the reviewed head, as recorded in the gate run the review cites. [REQ-V190-07]

## Note on [REQ-V190-08]

This task does not cover [REQ-V190-08]. That REQ is met by the run 3 report (`docs/evals/<date>-specter-r3-run3.md`),
which the controller writes outside this task. This diff must not add or edit that report: check 1 covers this.
