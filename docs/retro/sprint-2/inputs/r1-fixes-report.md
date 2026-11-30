# R1 pre-run-2 orchestrator fixes

Branch `fix/review-inputs` (worktree specter-wt-rv), not pushed. Commits: `9eeca0f`, `4287aab`.

## What changed

1. Reviewer. Why it tried Bash (kept `review-0.md.stdout`): in E2 task 1 it tried to `cat` several base files in one call
   (3 denials: a variable, a compound command, `find -exec`); in E3 it ran `ls -R` on the work dir to find the generator report
   it was told to check (pass-list item 10), and later wrote "That report was not provided". `prompts/reviewer.md` now says
   "You have no Bash tool: every Bash call is denied, `ls` and `cat` too", and names Read, Glob and Grep. `task.py review()`
   writes `self.last_report` (already read through `read_report`: a regular file, O_NOFOLLOW, 1 MB cap) to
   `inputs/review-N.report.md`, which is mounted read-only like the patch, and passes it as `{genreport}`.
2. Escalation. `escalation.action(kind, out_text)`: for `gates`, when the last GATE FAILED label matches cite/citation/spec lint,
   or the evidence has a `FAIL cite` or `spec-lint` line, the action is "Edit the spec, not the code ... Fix this line: <first FAIL
   line>". The same text goes in the journal's `escalated` action and so on the board. `brief(..., report=)` adds `## Proposed fix (the
   agents' proposal, unverified)` for the gates-red category: the section of the last generator or planner report, scanned in full
   with `kit/scripts/scan_text.py` (through `board_queue.flagged`, which fails open), then 30 lines at 400 characters each,
   stripped, fenced. A flagged section is withheld.
3. `tools` event: `piped: true` when `shlex` (punctuation_chars) finds `|` or `|&` outside quotes; `||` doesn't count, and an
   unparsable command with a `|` counts. The README says `ok` is the Bash tool's success, not the inner command's exit status.
4. Double dash: comes from the agent. `generator-0.report.md:21` of run 20261130T090001-23572 already reads `- Proposed lesson: -
   2026-11-30: ...`, and `pr()` copies `- ` bullets verbatim. No Foreman cause, nothing changed.

Tests first: selftest o11 (new fakes `propose.sh`, `rv.sh genreport`). Each part failed before its fix (no verdict table,
generic Do this, `piped` all False), then passed.

Side fix: `.specs/features/v100-memory/requirements.md` had three `task.py:<line>` cites that had drifted onto unrelated
lines. My added lines put one of them on a blank line, so G4 went red, the same kind of failure as E4. They are repointed at
the lines they mean.

## Gates (at 4287aab, `sh tests/gates.sh --docker`)

G1 0, G2 0, G3 0, G4 0, G6 0; exit 0.

## Evidence

The `evidence` branch, `r1-fixes/` (commits 0f34142, bfc4432): E4's escalation before and after (re-rendered from E4's own kept
gate-2.out and planner-fix-2.report.md), a fake run with a citation red, and the reviewer-receives-report transcript.

## Concerns

- The reviewer still has the Bash tool. The prompt is the only fix; a runner flag (`--disallowedTools Bash` on the reviewer)
  would remove the tool, but it has not been probed on this CLI.
- Line cites into code (v100-memory, and E4) break on any edit. The pre-flight lesson in the R1 report applies to specter's own specs too.

### Retro notes

- Went well: red then green per part in o11 (3 distinct red messages, then `orchestrator selftest: OK`), and the gates were green at 4287aab first time after the cite fix.
- Went wrong: a first gates run went red on G4 (`task.py:333 cited line is blank`). Adding lines to task.py broke another feature's line cite.
- Went wrong: the evidence script's `rm -rf out` deleted the E4 before file on a re-run, so the first evidence commit (0f34142) lacked it and needed a follow-up (bfc4432).
- Improve: cite code by symbol or pin it to a commit in specs. Have evidence scripts write only fresh outputs, never inputs copied in by hand.

## Fix round after the pre-run-2 review (rv-fix, 5218a4b..3ce575f)

Commits: 5f88cd1 (piped `#`), cd9fbe4 (Proposed fix prompt lines), 6a77cf4 (spec-red from the label only, inline-code FAIL
line, SPEC_GATE boundaries, "None given"), 76462ed (withheld reviewer report, author named), 3ce575f (v100 re-verified on 7f767bc).
Gates (`sh tests/gates.sh --docker`): G1 0, G2 0, G3 0, G4 0, G6 0; exit 0. G5 not run: the diff does not touch acme-shop.

### Retro notes

- Went well: each new o11/o5 case was seen red first (withheld: "no verdict table"; inline code: the raw FAIL line; piped: `[..., False]`; o5: "generator.md must ask for a ## Proposed fix"), and a mutant with the old content clause fails the new G3-Tests case (`briefed: wanted ... 'fix the spec or the code'`).
- Went wrong: the label-only negative case was written alongside the fix and went green on its first run, so its red was shown by a mutation rerun, not test-first.
- Went wrong: refreshing the "Verified on main" sha found a stale claim: on 7f767bc `AGENTS.md:7-9` no longer names the Resume block. A sha bump without re-reading every cite would have stamped a false claim.
- Improve: a "Verified on <sha>" line needs its cited files diffed against the old sha (`git diff --stat <old> <new> -- <cited files>`) before it is bumped; a kit check could do that.
