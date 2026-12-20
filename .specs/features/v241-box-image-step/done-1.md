# Pass list: v241 task 1, add the box image step to section 1

Scope: `tests/live/factory/README.md`, section 1 only (base lines 7 to 21). REQs: REQ-V241-01 to REQ-V241-04. REQ-V241-05 is
task 2's and task 3's, except for the file-scope part, which check 10 covers for this task's diff.

1. **Where the step goes** [REQ-V241-01]: the new step is numbered `2.` and comes right after step `1.` (the checkout on `main`)
   inside section 1 (then titled for building the scratch copy). No other line sits between step 1's last line and the new step's first line.
2. **Verbatim text** [REQ-V241-01] [REQ-V241-02] [REQ-V241-03]: the new step matches the five-line block in design.md Approach
   word for word: same words, same backticks, same line breaks, and continuation lines indented by exactly three spaces.
3. **Inspect command** [REQ-V241-01]: the step holds `docker image inspect specter-box:0.2` in backticks (the design's form,
   with `>/dev/null`). That string appears once in the file, and only in section 1.
4. **Build command** [REQ-V241-01]: the step holds `docker build -t specter-box:0.2 orchestrator/container` in backticks, together
   with the words "from this checkout" in the same sentence as the build. That command string appears once in the file, and only
   in section 1.
5. **When and which tag** [REQ-V241-02]: the step's text has "once", "new profile", `box_image`, `<run>/config.json` and
   "default `specter-box:0.2`", plus the instruction to use that tag in both commands.
6. **What skipping costs** [REQ-V241-03]: the step's text has the quoted error `Unable to find image 'specter-box:0.2' locally`
   and `specter:escalated`, framed as the organizer holding the picked card.
7. **Numbering** [REQ-V241-04]: running the design's awk on the new file (`awk '/^## 1\./,/^## 2\./' ... | grep -oE '^[0-9]+\.'`)
   prints `1.` to `9.` in order, with no gap and no repeat. No continuation line in section 1 starts with a digit.
8. **Renumbering changes only the number** [REQ-V241-04]: each of base steps 2 to 8 shows up in the diff as one changed line
   where only the leading number differs (`2.`→`3.` … `8.`→`9.`). Everything after the number is byte-identical to the base,
   including the step's continuation lines, which do not show up in the diff at all.
9. **Nothing else in the file changes** [REQ-V241-04]: diffing the base file against the new one shows exactly the five inserted
   lines of the new step and the seven renumbered lines. There are no other hunks: none outside base lines 7 to 21 (the section 1
   heading, the intro, sections 2 onward) and no whitespace or end-of-file changes.
10. **File scope** [REQ-V241-04] [REQ-V241-05]: this task's diff touches only `tests/live/factory/README.md`. There is no change
    under `orchestrator/` (including `orchestrator/README.md` (line 190 at `efe72d6`)), no code, no other recipe section and no `CHANGELOG.md` entry.
11. **Line length** [REQ-V241-01] (the design's limit for the step text): no added line is longer than 160 characters.
    `awk 'length>160'` over the new file counts the same as at the base (0).
12. **Gates** [REQ-V241-05]: the Gates in the project's `AGENTS.md` (`sh tests/gates.sh --docker`: G1 to G4 and G6) are green at
    the task head.

## Decision needed

None. The spec does not contradict any shipped code or test. design.md's step text uses "from this checkout", which
REQ-V241-01's acceptance names as an allowed variant. Per requirements.md (Why), no test reads the recipe and no other file cites
section 1's step numbers.
