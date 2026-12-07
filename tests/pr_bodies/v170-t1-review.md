### Review

VERDICT: CLEAN
- reviewed at: 95015dfc4bee810b2d5ef26f544afb11a6ef42f3

Round 3: `git diff a8d7d11..95015df` (kit/scripts/pr_body.py, tests/merge_bar_test.py, v170 requirements.md and design.md)
against REQ-V170-01..05 and 13 as now written. Every input below was run against `pr_body.check` at 95015df ("passes" means
no finding). Blocker bar: a realistic body that breaks a REQ as now written, or a correct body the spec says must pass
being refused. Renderer divergences the spec now scopes out are advisories.

#### Round 2 blockers

- B1 closed. A line-start `<!-- \`-->\`` comment followed by a BLOCKER section reports `names a blocker`. The cases fail when
  the line-start test goes back to the code-span-blanked line, and fail when the finditer stops blanking code spans.
- B2 closed. `< one line about the change >` fails with its line. `x < 5 and y > 3`, `old <- new -> next` and `<hr />` pass.
  REQ-V170-02, design.md and the docstring at :16 now state the narrowed rule.
- B3 resolved by the spec change. REQ-V170-02 now says a comment hides text only when it starts a line or closes on its
  line. The `shortcut:` in lines() has an upgrade trigger, and a case pins today's behaviour (TODO in a mid-line two-line
  comment fails).
- Round 2 advisories 1 to 3 are fixed and each has a case. All three pass: "Verdict not affected ...", the Gates block's
  `- verdict: ready (N passed)` below the Review, and "Gates at the head ran green" with "## Review notes" in the base.
  A quoted second gates line and `### Review (round 2)` in the base still fail.

All round 1 and round 2 attack inputs were re-run (about 75), with no regression. Every bypass that round 1 or 2 found
closed now reports its finding.

#### Advisories (none at the bar)

1. Kept on the coordinator's call, re-run, unchanged: `<one line about it/>`; a mid-line two-line comment that empties a
   part; empty-text disguises (`-`, `......`, `N/A.`, U+200B, `<br>`, a code-span `(filling)`); `<a one line summary>`;
   `For your info`; a fence splitting a table; a plain `BLOCKER:` paragraph line, `<b>` and `<h3>` forms, a header blocker
   row, a pipe-less continuation row; "Blockers: none found" and `## Blockers` / `None.` / `### Advisories` refused.
2. `### BLOCKER` / blank / `None.` / blank / `---` is refused: the thematic break counts as section text. Fail-closed, and
   present since round 1. Skip `^ {0,3}([-*_])( *\1){2,} *$` in blocker(), or have task 5's inspector card say no `---`.
3. A list item that starts with a quoted `` `VERDICT: CLEAN` `` counts as a second verdict line. REQ-V170-04 says markup
   around the verdict is ignored, so this is the REQ as written, and this story's later reviews are likely to quote the
   line. Task 5's inspector card should say a verdict quote never starts a line.
4. `### Review, round 1` with `VERDICT: BLOCKED` below the closing marker passes. Only "Review" with markup or a
   trailing parenthetical counts as stray. A plain-paragraph `gates at abc1234: rc 1 (...)` line next to the real one
   passes too. Neither is a `### Review` line or a `- gates at` line as REQ-V170-01 and 04 are written.
5. ready.visible keeps the round 1 comment divergences, and REQ-V170-13 freezes it: file the follow-up issue.

#### Tests and gate

- `python3 tests/merge_bar_test.py`: all passed. `SELFTEST_ONLY=33b sh tests/selftest.sh`: `selftest: OK`.
- Five mutations of this round's changes each turned their cases red: finditer unmasked (1 case), line-start test
  masked (1), padded rule back (2), gates.py verdict counted (1), stray widened back (1).
- No line over 160 in pr_body.py or the test file. Scrub, fixtures, kit genericity and REQ-V170-13 still hold (this
  round touches no other script, `orchestrator/` or `.specs/spec-kit.json`).

#### What I ran

- `mktemp -d` clone of the worktree at 95015df, with `PYTHONDONTWRITEBYTECODE=1`, deleted after. The worktree was not touched.
- Scratchpad `rv/attack.py`, `attack2.py` and `attack3.py` (round 1 and 2 inputs), and `attack4.py` (5 new: quoted
  verdict and gates forms, `### Review, round 1`, bold and plain gates lines).
- Five single-line mutations, each followed by the test file, then reverted.
