# v170 The merge bar in the kit — Requirements

Status: Proposed 2026-12-07 (spec for review; no decision here is the maintainer's by rule)
Tracker: #335 (merge bar, landing audit and resume check into the kit, widened by retro 4 pain 8 and the #405 lesson),
#400 (PR-body check at the merge bar, retro 4 pain 2 and the board's inspection lens). Closes the template side, #379.
Sprint 5 step 1 in retro 4's order (`docs/retro/ledger.md`, "Carried into sprint 5"). Story branch
`story/merge-bar/integration`: task PRs merge into it at the bar, and the maintainer merges the final PR to `main`.
Size M: 6 task PRs and the story PR, all trust layer or trust tier, all delivered by hand.

## Why

Verified on `main` 2026-12-07 (`0cb7f23`):

- **The only merge path lives outside the repo (retro 3 pain 6, retro 4 pain 8).** Every task PR of v150, v151 and v160
  merged through a 14-line shell script in the session's home folder, which runs `kit/scripts/provenance.py` and
  `gh pr merge --match-head-commit`. The PR-body filler (an 8-line script in `$TMPDIR` with the story prefix `v150`
  hardcoded) and a Playwright render script sit next to it. A new session or another project has none of them. The kit
  says so in four places: note 4 of `kit/roles/README.md`, step 8 of `kit/playbooks/next-task.md`, Landing step 1 of
  `kit/playbooks/parallel.md` and `kit/docs/pipeline.md` all read "until the kit ships it".
- **Nothing reads a PR body for its format (#400).** #359's first body was a merged-PR list for 2 hours; #382 opened with 7
  "(filling)" placeholders and "The full eight-part body comes with task 5". 16 of 26 sprint-4 PRs have an Evidence heading,
  and #388 and #391 point to an Evidence block they do not have. `kit/scripts/provenance.py#check` reads only the
  `- commit:` of `### Gates` and the `- reviewed at:` of `### Review`: it never reads the verdict. #359's final review
  said "CLEAN, no blockers" and named four must-fix items, and four reviewers relied on a gate run they did not name.
- **A stale review file reached a PR body (#405).** A resumed reviewer reported CLEAN at a new head without rewriting its
  file, so the filler pasted round 1's BLOCKED block. Provenance refused the merge, so the bar held, one run later.
- **Merged branches and worktrees outlive their landings (retro 3, retro 4 pain 6, working rule 20).** 90 remote and 58
  local merged branches were pruned by hand on 2026-12-04, and a merged branch was deleted while a builder rebased onto it.
  `track.py --audit` showed 10 mismatches at retro 4 and the plan issue's resume step said "expect 0".

## User story

As a maintainer of any project that installs the kit, I want the merge bar, the PR-body filler and the PR-body check to
ship in `.specs/kit/scripts/`, so that a task PR merges only with a complete body, a clean review and gates at its head, the
branch it leaves is cleaned up safely, and the landing is audited, from any clone and in any session.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V170-01] | The PR-body check SHALL fail a body that lacks one of the five summary-first parts: an "In one line" label, a "For you" or "For users" label, a before and after table (a header row with a cell naming "before" or "today" and one naming "after"), a "See it in action" label, and a "Not in this PR" label. A label is bold or a heading, optionally in a list item, case-insensitive. | G3 section 33b: one fixture per missing part fails with the part's name; a body with all five passes. Red on the base (no check exists). |
| [REQ-V170-02] | The check SHALL fail a body that holds a placeholder: `(filling)`, `TBD`, `TODO` or "comes with task N", outside HTML comments, fenced code and inline code. | G3 33b: each placeholder fails with its line number; the same words in a comment, a fence or a code span pass. |
| [REQ-V170-03] | The check SHALL fail a body without evidence: no Evidence heading (or bold label) with content, and no image or link inside "See it in action". A body that says "Evidence block" or "Evidence section" without an Evidence heading SHALL fail naming that line. | G3 33b: no evidence fails; an empty Evidence heading fails; a cited but absent block fails with its line; an Evidence heading with a line passes; "See it in action" with an image passes. |
| [REQ-V170-04] | The check SHALL fail a `### Review` block (the block as `kit/scripts/ready.py#check_review` bounds it) that: has no CLEAN verdict (`VERDICT: CLEAN` or a bold `**CLEAN**`) or names BLOCKED; says CLEAN while a list item or table row in it names a must-fix item, or while `ready.py#check_review` finds an open blocker; or has no `- gates at <sha>: rc <n>` line whose rc is 0 and whose sha agrees with the `### Gates` block's `- commit:`. | G3 33b: one fixture per failure (no verdict, BLOCKED, CLEAN with a listed must-fix item, CLEAN with an open blocker row, no gates line, gates rc 1, gates sha not the Gates commit); a prose sentence that says must-fix items were fixed passes. |
| [REQ-V170-05] | The check SHALL read a body from a file, stdin, or a PR (`--pr N --repo OWNER/NAME`, a read), print one line per finding and exit 0 clean, 1 on a finding, 2 on bad input or a gh failure. #359's and #382's first bodies (from `userContentEdits`) SHALL fail; their merged bodies SHALL fail on the gates line alone, which postdates them (design.md, "Trade-offs", call 3). The fixtures name no person. | G3 33b: the four saved bodies give exactly these results; `grep` finds no personal name or login in the fixtures. |
| [REQ-V170-06] | The filler SHALL take the PR, the repo, the gate output file and the review file as arguments, with no story prefix or path default, and SHALL refuse (exit 1, no write) before any edit when the review file's `- reviewed at:` is not the PR's head, when the gate file's `- commit:` is not the head or is dirty, or when either file lacks its block. | G3 33b: a stale review file, a stale or dirty gate commit and a missing block each exit 1 and the fake gh logs no write. Red on the base. |
| [REQ-V170-07] | The filler SHALL rebuild the body from its base: the text outside a `<!-- pr_body:fill -->` / `<!-- /pr_body:fill -->` pair is kept as written, and the region between them is replaced by the gate block and the review (with a `### Review` heading and a `- gates at <sha>: rc <n>` line added when absent); without a pair the region is appended. It SHALL refuse a base that holds a `### Gates` or `### Review` heading, or an unpaired or repeated marker, and SHALL write the body with REST (`gh api -X PATCH`). | G3 33b: a second fill gives the same body as the first (one `### Gates`, one `### Review`); text above and below the pair is unchanged; each refusal exits 1 without a write; a filled body passes the check. |
| [REQ-V170-08] | The merge bar SHALL take the PR and `--repo OWNER/NAME` as arguments, fetch the PR's head and base from `origin`, and merge only when `provenance.py` exits 0 and the check finds nothing in the body. It SHALL merge with REST (`PUT .../pulls/N/merge`, `merge_method=merge`, `sha=<the head provenance printed>`), refuse a PR whose base is the repo's default branch, refuse on any non-zero exit code it meets (read from the process, never from a pipe), and exit 1 with nothing merged on a refusal, 2 on a bad argument or tool failure before the merge. | G3 33b with a fake gh and a fixture repo: provenance FAIL, provenance exit 2, a check finding, a default-branch base and a refused merge call each end with no merge (or no cleanup) in the gh log; a passing PR logs one `PUT` with the full head sha. |
| [REQ-V170-09] | After a merge, the bar SHALL delete the head branch on the remote (REST `DELETE .../git/refs/heads/<branch>`) and in the local clone only when: the head is in the same repo, no registered worktree of the clone has the branch checked out, and no open PR has it as its base; the local branch is deleted only when its tip is the merged head. Otherwise it keeps the branch and prints why. | G3 33b: each of the four conditions keeps the branch with its reason; the clean case logs the `DELETE` and the local branch is gone. |
| [REQ-V170-10] | The landing audit SHALL report: `track.py --audit` not at 0 (unless `--skip-track`), a registered worktree whose branch is the head of a merged PR at that PR's head commit, and a `__pycache__` folder in a registered worktree outside `.git` and virtualenvs. It SHALL run alone (`merge_bar.py --audit`, exit 0 clean, 1 a finding, 2 an error) and after every merge, where a finding makes the bar exit 3 (merged, landing not clean). | G3 33b: each finding on a fixture; a clean fixture exits 0; a merge followed by a finding exits 3. |
| [REQ-V170-11] | The kit's docs SHALL name the scripts where they now say "until the kit ships it", and the PR body format SHALL be written where PRs are written: the five parts, the Evidence section, the fill markers and the gates line in `kit/playbooks/final-pr.md`'s template and `kit/playbooks/next-task.md` step 8, the first draft in `kit/playbooks/goal.md`, the Review block line in `kit/docs/review-loop.md`, the branch cleanup in `kit/playbooks/parallel.md` Landing step 5, and the two commands in `docs/reference.md`. | G4 green; `git grep -n "until the kit ships"` over `kit/` finds nothing; G3 33b holds a case that the final-pr template's section 1 example passes the check's part rules. |
| [REQ-V170-12] | The story SHALL be proven outside the gates: a fresh clone of specter merges a test PR into an integration branch of the sandbox repo through the kit's filler and bar, with one refused merge shown first, recorded as the story PR's Evidence and in `tests/live/github/README.md`; and the landing audit SHALL show 0 at three landings in a row after the story merges, recorded on #335. | The story PR's Evidence block holds the transcript; three audit outputs on #335. |
| [REQ-V170-13] | Behaviour outside these changes is unchanged: `provenance.py`, `ready.py`, `gates.py` and `track.py` keep their code, no dependency or GitHub Actions workflow is added, and no hygiene pin or long-line count in `.specs/spec-kit.json` grows. | G1 to G4 and G6 green; `git diff` of the story touches none of the four scripts or `.specs/spec-kit.json`. |

## Out of scope

- **The render script.** It needs Playwright; `tests/shots.sh` already renders evidence (not a gate, not installed). Its two
  extras, dark and light schemes and the `scrollWidth` print, go to the render check in #389 (design.md, call 5).
- **`resume --check`** (config files, Keychain item, worktrees): the orchestrator's config is validated at load and its token
  is minted before any dispatch; worktrees are the landing audit's (design.md, call 6).
- **The plan issue's merged list against GitHub**: cut; the list is free prose in one project's plan issue (design.md, call 4).
- **The `### Retro notes` rule** waits for #330, which defines the notes (design.md, call 3).
- **"A render a reviewer cites is linked in the body"** (#400's board widening): no deterministic reading of what a review
  cites as a render; the Evidence rule covers the missing-block half, and the render check is #389.
- **Running agents outside a worktree** before a branch delete: not visible to a script; the kit runs agents in worktrees
  (`kit/playbooks/parallel.md`, Before a batch step 2), so the worktree check stands for them.
- **Self-reported SHAs.** Provenance still trusts the SHAs the body names (its own `shortcut:`); slice 2 takes them from
  GitHub reviews and commit statuses.

## Decisions

None is the maintainer's by rule. The story changes no release, tag, setting, `AGENTS.md` row or org policy: it adds no
gate to the Gates table, and the PR-body check is a tightening of the merge bar that the retro 4 board raised (#400), which
`kit/roles/README.md` makes the Board's call. The live proof's GitHub writes in the sandbox repo need the maintainer's OK
in that session, as `tests/live/github/README.md` says; that is a run step, not a decision. Every other call is the
controller's, recorded with its trade-off in design.md.
