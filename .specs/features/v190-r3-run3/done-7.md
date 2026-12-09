# Pass list: v190-r3-run3 task 7 (when a retired card is removed, #387 docs half)

Read at the base: `kit/docs/upgrading.md:31-35` (the 0.13.0 block's retired-roles action bullet) and
`kit/scripts/install.py:104-126` (`manifest`, `recorded`), `:397` (`c.up["rec"]`), `:402-404`, `:406`, `:415-420`
(`install`), `:16-17` (`RETIRED`). The spec matches the shipped code; no decision needed.

## Checks

1. **Scope.** The diff changes exactly one file, `kit/docs/upgrading.md`, and inside it only the retired-roles action
   bullet in the `## 0.13.0` block (base lines 31-35). No other line of the file changes: in particular, not the
   `.specs/kit/docs/upgrading.md` copy, not `kit/scripts/install.py` (its message at 518/523 is out of scope), and
   not any spec, test or `CHANGELOG.md` line. [REQ-V190-06]
2. **The old wording is gone.** The phrase "are removed when you have not edited them" no longer appears in the
   bullet. [REQ-V190-06]
3. **The removal condition is stated as "only when".** The bullet says a retired card or agent (the four paths
   `roles/generator.md`, `roles/reviewer.md`, `.claude/agents/generator.md`, `.claude/agents/reviewer.md`, still named
   as today) is removed **only** when the old kit's record holds that file unchanged, and names both records: the old
   kit's `MANIFEST` and its `v<old>` tag. This matches `install.py:416` (`(c.up["rec"] or {}).get(r) == blob_id(data)`)
   with `rec` from `recorded()` at `install.py:113-126` (MANIFEST, else the `v<old>` tag, else None). [REQ-V190-06]
4. **Both keep cases are stated.** The bullet says the file stays in place both when it was edited and when neither
   record exists (no MANIFEST and no `v<old>` tag), matching `install.py:415-420` where `rec is None` makes every
   retired file take the keep branch. [REQ-V190-06]
5. **The kept line is unchanged and still quoted.** The bullet still quotes, byte for byte,
   `install: kept <path>: edited since install; the role is now builder` (or `inspector`), matching the string built at
   `install.py:419`, and still tells the reader to move their changes to the new card or agent and then delete the old
   file. [REQ-V190-06]
6. **Nothing claims more than the code does.** The new text does not say that a tag alone is always enough to remove
   a retired agent under `.claude/agents/`, that the installer compares against the new kit, or that a file with no
   record gets deleted or moved into a backup. Note for the builder: the tag rows in `recorded()` are only
   `.specs/kit/...` paths, so the tag can never match a `.claude/agents/` path. "Only when" stays true, but a sentence
   saying the tag removes agents would be false. [REQ-V190-06]
7. **Headings and key lines untouched (G3 section 15b).** Every `## <version>` heading and every
   `- key: \`<name>\` = \`<default>\`` line in `kit/docs/upgrading.md` is byte-identical to the base; the diff adds no
   new `## ` heading and no new `- key:` line. [REQ-V190-06]
8. **Gates.** G3 (including section 15b) and G4 are green at the head in the orchestrator's gate run; the new lines
   stay under 160 characters. [REQ-V190-06]

[REQ-V190-08] (the run 3 report row) is the controller's record, written outside this diff, so it gets no check here.
