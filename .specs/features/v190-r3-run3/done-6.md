# Pass list: v190-r3-run3 task 6

Task: draw `today (<VERSION>)` on the generated roadmap and add the deck copies to `docs_diagrams.py` `FILES`
(#393 items 1 and 7). Docs tier, standard reviewer, human spot. REQs: [REQ-V190-05], [REQ-V190-08].

## Acceptance checks

1. **Scope.** The diff changes only `docs/design/docs_diagrams.py`, `docs/overview/roadmap.svg` and
   `docs/overview/deck/public/diagrams/roadmap.svg`. No other path changes: in particular no `.sh` file (not
   `tests/gates.sh`), no guarded path, no `requirements.md`/`tasks.md` under `.specs/features/`, no
   `.specs/spec-kit.json`, no `CHANGELOG.md`, no `VERSION`. [REQ-V190-05]
2. **Version read from `VERSION`, not hard-coded.** In `docs/design/docs_diagrams.py`, `roadmap()` (or a helper it
   calls) reads the repo-root `VERSION` file, strips it, and puts that value into the drawn text as
   `today (<v>)`. No literal `0.12.0` (or other version string) is added to the script for this label. [REQ-V190-05]
3. **Label is visible text.** The `today (<v>)` string is emitted inside a rendered SVG `<text>` (or `<tspan>`)
   element, not only in a comment, `<title>`, `<desc>` or attribute, and is placed by where specter stands (for
   example the subtitle's "Gold marks where specter stands" or the gold marker). [REQ-V190-05]
4. **Exact string, both roadmap copies.** `docs/overview/roadmap.svg` and
   `docs/overview/deck/public/diagrams/roadmap.svg` each contain the exact substring `today (0.12.0)` (matching
   `VERSION` at the head), with no XML escaping or extra whitespace inside the parentheses, so the release check in
   `tests/gates.sh` (`grep` for `today ($v)`) matches. [REQ-V190-05]
5. **Both roadmap SVGs are the script's output.** The two roadmap SVGs are byte-identical to each other in the
   diff (same generator, same output) and their change is only what the `roadmap()` change produces; no hand edit
   beyond it. [REQ-V190-05]
6. **`FILES` covers the deck copies.** `FILES` in `docs/design/docs_diagrams.py` gains exactly two entries:
   `docs/overview/deck/public/diagrams/roadmap.svg` mapped to the roadmap generator and
   `docs/overview/deck/public/diagrams/org-chart.svg` mapped to the org-chart generator (`org_chart`). Existing
   entries are unchanged. [REQ-V190-05]
7. **No collateral regeneration.** `docs/overview/deck/public/diagrams/org-chart.svg` and every other file listed
   in `FILES` are absent from the diff (they come out byte-identical), so `docs_diagrams.py check` covers the
   deck copies without any drift fix riding along. If the org-chart deck copy did differ from the generator at the
   base, that file appearing in the diff is out of scope for this task and must be raised, not silently
   regenerated. [REQ-V190-05]
8. **`check` mode reaches the new entries.** The script's `check` path iterates `FILES` (or the same table), so the
   two new deck entries are compared with no separate code path skipping them. [REQ-V190-05]
9. **Release check passes.** G4 run with `BASE_VERSION=0.11.0` is green at the head (the roadmap now holds
   `today (0.12.0)`); the spec records it red on the base. [REQ-V190-05]
10. **Hygiene.** No added line in `docs/design/docs_diagrams.py` is 160 characters or longer (the file has none
    today and hygiene counts it); G1 green. [REQ-V190-05]
11. **Gates.** G1 to G4 and G6 green at the head commit the review names. [REQ-V190-05]
12. **No spec edit by the builder.** The diff does not tick task 6 or edit any file under
    `.specs/features/v190-r3-run3/` (the controller ticks it at the port); the PR cites #393 without a closing
    keyword (#393 stays open for items 2 to 6 and 8). [REQ-V190-08]

## Notes for the inspector

- No gate runs `python3 docs/design/docs_diagrams.py check` (#389); the spec's Tests section assigns it to the
  inspector. Checks 5 to 8 make the same claim decidable from the diff.
- No contradiction found between the spec and the shipped code from the spec text; none raised.
