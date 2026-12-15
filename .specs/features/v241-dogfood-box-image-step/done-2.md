# Pass list: v241-dogfood-box-image-step, task 2 (Gate green)

Task 2 is a run and writes no file. Each check below can be decided from the story diff (`main`...`story/dogfood-box-image-step/integration`
at the head) or from the gate run the orchestrator does at that head.

1. **Gates green at the head.** [REQ-V241-05] The orchestrator's `sh tests/gates.sh --docker` run at the story head exits 0, and G1, G2,
   G3, G4 and G6 each report rc 0. G5 is not needed because nothing under `examples/acme-shop/` changes. Any non-zero rc fails the check.
2. **Spec lint clean for the feature.** [REQ-V241-05] `python3 kit/scripts/spec_lint.py --specs .specs v241-dogfood-box-image-step`, run
   as part of the orchestrator's gate run at the same head, reports 0 FAIL.
3. **The story diff names only two paths.** [REQ-V241-05] The list of changed files in the story diff is exactly
   `tests/live/dogfood/README.md` and `.specs/features/v241-dogfood-box-image-step/tasks.md`. The diff has no other path: no code, no
   `orchestrator/` file (`orchestrator/README.md` stays the same), no `CHANGELOG.md`, no other `.specs/` file, and nothing under
   `tests/` besides the recipe.
4. **Task 2 adds no content change of its own.** [REQ-V241-05] Task 2's commits, if it has any, change nothing in
   `tests/live/dogfood/README.md`. The only edit they may make in `tasks.md` is to task 2's checkbox and the rc note it records. They do
   not edit `requirements.md` or `design.md`. Setting the Status belongs to task 3.
5. **The recipe diff stays inside section 1.** [REQ-V241-04] [REQ-V241-05] In the story diff, every hunk in `tests/live/dogfood/README.md`
   falls between the `## 1.` and `## 2.` headings. The diff contains one added step 2 and seven renumbered step lines (`2.`→`3.` …
   `8.`→`9.`), and no other changed line. Read with the gates, this confirms the gate run covers the content that will ship.
6. **The gate run is at the reviewed head.** [REQ-V241-05] The sha of the gate run in checks 1 and 2 matches the story head that the diff
   in checks 3 to 5 is read at. A green run at an earlier sha does not count.

## Decision needed

None. The spec does not contradict the shipped code or any test. Per requirements.md (Why), no test reads the recipe, and no other file
cites section 1's step numbers.
