# Pass list: v190-r3-run3 task 3 (#206): a final lone CR round-trips through `put_block`/`drop_block`

Source: `.specs/features/v190-r3-run3/requirements.md` ([REQ-V190-02], [REQ-V190-08]) and design.md "Task 3", at the base.
Tier: trust (`kit/scripts/*`, `tests/*`), so the review is deep and the maintainer merges.

## Checks

1. **Scope.** The diff changes only `kit/scripts/install.py`, `tests/prop.py` and `CHANGELOG.md`. In `install.py`, the
   behavioural change stays inside `put_block` and `drop_block` (and any private helper only they call). Nothing under
   `.specs/` (no `.specs/kit/` copy), no `.sh` file and no guarded path changes. [REQ-V190-02]
2. **The skip is gone.** In `tests/prop.py` property 2 (`p2`), the `lone_cr` definition, the block leg's `lone_cr` skip
   and the `held and not lone_cr` guard are all removed, so the block leg now runs on texts that end in a lone `\r`
   with no `\n`. No new skip, filter or generator change excludes that shape some other way. [REQ-V190-02]
3. **The `stray` skip stays.** The `stray` skip (#208) in property 2 is still there and unchanged. [REQ-V190-02]
4. **No other weakening.** Property 2 keeps every assertion and every input shape it had at the base. Its generators
   still produce texts ending in a lone `\r` (for example `'a\r'`), and its case count or seed handling is not reduced.
   `PROP_SEED` replay still works. [REQ-V190-02]
5. **Test first: red on the base.** With only the `tests/prop.py` change applied to the base `install.py`, property 2
   fails on the lone-CR shape: the base block leg turns `'a\r'` into `'a'`, and the property asserts the exact round
   trip that catches this. The test change alone has to be enough to expose the bug. [REQ-V190-02]
6. **Exact round trip.** After the fix, `drop_block(put_block(x)) == x`, byte for byte, for an `x` that ends in a lone
   `\r`, including the minimal case `'a\r'` and a lone `\r` after LF or CRLF lines. Every shape property 2 already
   covered still round-trips: no newline at the end, a final `\n`, a final `\r\n`, an empty file, and a file that
   already holds a block. [REQ-V190-02]
7. **No behaviour change for other shapes.** The bytes `put_block` writes for an input that does not end in a lone `\r`
   are unchanged from the base. The install, upgrade and uninstall sections of G3 pass with no edit to their test files
   (no `tests/*.sh` in the diff). [REQ-V190-02]
8. **Size pin.** `kit/scripts/install.py` still has exactly 675 lines, the `hygiene.pins` value. The diff does not
   change the pin. [REQ-V190-02]
9. **Long lines.** `kit/scripts/install.py` still has exactly 1 line over 160 characters (`hygiene.long_lines`): every
   added or changed line in `install.py` and `tests/prop.py` is under 160 characters, and the existing long line is
   neither removed nor lengthened past the count. [REQ-V190-02]
10. **Changelog.** `CHANGELOG.md` gains exactly one line, under `## [Unreleased]` → `### Fixed`. It describes the lone-CR
    round trip of install/uninstall and cites #206. No other changelog line changes. [REQ-V190-02]
11. **Gates.** G1 (hygiene, which covers checks 8 and 9) and G3 (section 35, property 2 with no `lone_cr` skip, plus
    the install, upgrade and uninstall sections) are green at the head. G2, G4 and G6 stay green too, as the Gates
    line in tasks.md asks. [REQ-V190-02]
12. **Trust-layer safety.** The fix adds no new file write, no path outside the files `put_block`/`drop_block` already
    handle, no subprocess, no new import beyond the standard library and no new dependency. `drop_block` still removes
    only the kit's own marked block and never user content around it. [REQ-V190-02]
13. **Traceability.** The PR body names task 3, #206 and [REQ-V190-02]. It names [REQ-V190-08] only as the run's
    record, which is the controller's run 3 report and not part of this diff. Nothing in the diff writes
    `docs/evals/`. [REQ-V190-08]
