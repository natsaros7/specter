# v170 The merge bar in the kit — Requirements

Status: Proposed 2026-12-07 (spec review round 2; no decision here is the maintainer's by rule)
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
  says so in five places: note 4 of `kit/roles/README.md`, step 8 of `kit/playbooks/next-task.md`, Landing step 1 of
  `kit/playbooks/parallel.md`, `kit/docs/pipeline.md` and `kit/docs/review-loop.md` all read "until the kit ships it".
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

Scopes used below. A body with one `<!-- pr_body:fill -->` / `<!-- /pr_body:fill -->` pair (whole lines, outside fences)
has a **base** (the body with the region cut out) and a **region** (between the markers). A body without the pair is read
whole for both. The **Review scope** runs from the `### Review` line to the closing marker, or to the end of the body.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V170-01] | The PR-body check SHALL fail a base that lacks one of the five summary-first parts, or holds one empty: an "In one line" label, a "For you" or "For users" label, a before and after table (a header row with a cell naming "before" or "today" and one naming "after", a separator row and at least one body row), a "See it in action" label, and a "Not in this PR" label. A label is bold or a heading at 0 to 3 spaces of indent, optionally in a list item, case-insensitive; it is empty when no text follows it on its line and no non-blank line that is not a label or heading follows before the next label or heading. Labels inside the region count for nothing. | G3 section 33b: one fixture per missing part and per empty part (a header-only table included) fails with the part's name; labels only inside the region fail; a base with all five passes. Red on the base (no check exists). |
| [REQ-V170-02] | The check SHALL fail a base that holds a placeholder: `(filling)`, `TBD`, `TODO`, "comes with task N", or a template placeholder (`<...>` holding a space whose first word is not an HTML tag), outside HTML comments, fenced code and inline code. The region is not read for placeholders. | G3 33b: each placeholder fails with its line number; the same words in a comment, a fence or a code span pass; `<details>` and `<br>` pass; `TODO` in a review advisory inside the region passes. |
| [REQ-V170-03] | The check SHALL fail a base without evidence: no Evidence heading (or bold label) with content, and no image or link inside "See it in action". A base that says "Evidence block" or "Evidence section" without an Evidence heading SHALL fail naming that line. | G3 33b: no evidence fails; an empty Evidence heading fails; a cited but absent block fails with its line; an Evidence heading only inside the region fails; an Evidence heading with a line passes; "See it in action" with an image passes. |
| [REQ-V170-04] | In the Review scope the check SHALL fail when: there is not exactly one `### Review` line; there is not exactly one verdict line (`VERDICT:` then CLEAN or BLOCKED, case-insensitive, markup around it ignored) or it is not CLEAN; a heading, list item or bold lead starts with `BLOCKER` or `BLOCKERS` and is not followed by "None" or "0"; a list item or table row names a must-fix item; `kit/scripts/ready.py#check_review` finds an open blocker; or there is not exactly one `- gates at <sha>: rc <n> (run by <who>)` line with rc 0 and a sha that agrees with the `### Gates` block's `- commit:`. Given the PR head (the bar passes the one provenance read), the Gates `- commit:`, the gates line's sha and `- reviewed at:` SHALL each be a 7 to 40 hex prefix of it. | G3 33b: one fixture per failure: two Review blocks, no verdict, two verdicts, `Verdict: blocked`, CLEAN with a `### BLOCKER` section holding an item, CLEAN with a `- BLOCKER` item, CLEAN with a listed must-fix item, CLEAN with an open blocker row, no gates line, two gates lines, gates rc 1, no `(run by ...)`, gates sha not the Gates commit, each sha not the given head. Passing: `### BLOCKER` then "None."; a prose sentence that says must-fix items were fixed; the `### Review` example of `kit/docs/review-loop.md` as task 5 leaves it. |
| [REQ-V170-05] | The check SHALL read a body from a file, stdin, or a PR (`--pr N --repo OWNER/NAME`, a REST read that also gives the head), print one line per finding and exit 0 clean, 1 on a finding, 2 on bad input or a gh failure. #359's and #382's first bodies (from `userContentEdits`) SHALL fail. Their merged bodies predate the gates line and the `VERDICT:` form, so #382's SHALL fail on the gates line alone and #359's on the gates line and the verdict line alone (design.md, "Trade-offs", call 3). The fixtures name no person. | G3 33b: the four saved bodies give exactly these findings; a structural case finds every GitHub URL's owner segment is `owner` and no `@login` mention. The personal-name grep is a manual step of task 1's review, not a committed test. |
| [REQ-V170-06] | The filler SHALL take the PR, the repo, the gate output file and the review file as arguments, with no story prefix or path default, and SHALL refuse (exit 1, no write) before any edit when: the review file's `- reviewed at:` is not the PR's head; the review file has no `- gates at <sha>: rc <n> (run by <who>)` line, more than one, or one whose sha is not the head; the gate file's `- commit:` is not a 7 to 40 hex prefix of the head or is dirty; either file lacks its block; or either file holds a fill marker. | G3 33b: a stale review, a missing, repeated or stale gates line, a stale or dirty gate commit, a missing block and a marker in either file each exit 1 and the fake gh logs no write. Red on the base. |
| [REQ-V170-07] | The filler SHALL rebuild the body from its base: the base is kept as written and the region is replaced by the gate block and the review file (a `### Review` heading added when the file has none); without a pair the region is appended. It SHALL refuse a base whose visible text holds a `### Gates` or `### Review` heading, or an unpaired or repeated marker (markers counted as whole lines outside fences), and SHALL write the body with REST (`gh api -X PATCH`). | G3 33b: a second fill gives the same body as the first (one `### Gates`, one `### Review`); text above and below the pair is unchanged; a marker quoted in a fence or inline code is no marker; each refusal exits 1 without a write; a filled body passes the check. |
| [REQ-V170-08] | The merge bar SHALL take the PR and `--repo OWNER/NAME` as arguments, fetch the PR's head and base from `origin`, and merge only an open, non-draft PR whose base is not the repo's default branch, when `provenance.py` exits 0 and the check, given provenance's head, finds nothing. It SHALL merge with REST (`PUT .../pulls/N/merge`, `merge_method=merge`, `sha=<that head>`) and read every exit code from the process, never from a pipe. Exit 1: refused, nothing merged (a PR that is not open is refused with its state). Exit 2: bad argument or tool failure before the merge call. When the merge call fails, it SHALL re-read the PR: merged means it goes on to cleanup and exits 3. After a merge, a base other than the one it checked SHALL exit 3 naming both. | G3 33b with a fake gh and a fixture repo: a merged PR, a closed PR, a draft, a default-branch base, provenance FAIL, provenance exit 2, a check finding and a provenance head that differs from the REST head each log no merge and exit 1; a refused merge call that left the PR unmerged exits 1 with no cleanup; one that left it merged exits 3; a base retargeted during the merge exits 3; a passing PR logs one `PUT` with the full head sha. |
| [REQ-V170-09] | After a merge, the bar SHALL delete the head branch on the remote (REST `DELETE .../git/refs/heads/<branch>`, the branch URL-encoded) and in the local clone only when the head is in the same repo and no registered worktree of the clone has the branch checked out or sits detached at the merged head; the local branch is deleted only when its tip is the merged head. Otherwise it keeps the branch and prints why. An open PR based on the branch does not keep it: GitHub retargets such a PR when its base branch is deleted after the merge (task 6 shows it). | G3 33b: a fork head, a worktree on the branch, a detached worktree at the head and a local tip ahead of the head each keep the branch with the reason; the clean case logs the `DELETE` and the local branch is gone. |
| [REQ-V170-10] | The landing audit SHALL report: `track.py --audit` not at 0 or unable to run (unless `--skip-track`); a registered worktree whose branch is the head of a merged PR at that PR's head commit; and a `__pycache__` folder under the kit folder the bar runs from (its path from the repo root: `.specs/kit/` when installed) in any registered worktree. It SHALL run alone (`merge_bar.py --audit`: exit 0 clean, 1 a finding, 2 a bad argument or tool failure) and after every merge, where a finding makes the bar exit 3 (merged, landing not clean). | G3 33b: each finding on a fixture; a `__pycache__` outside the kit folder is no finding; track's exit 2 is a finding; a clean fixture exits 0; a merge followed by a finding exits 3. |
| [REQ-V170-11] | The kit's docs SHALL name the scripts where they now say "until the kit ships it" or "the merge-at-bar script", and the PR body format SHALL be written where PRs are written: the five parts, the Evidence section, the fill markers and the reviewer's gates line in `kit/playbooks/final-pr.md`'s template and `kit/playbooks/next-task.md` step 8; the `VERDICT:` line and the gates line in `kit/docs/review-loop.md`'s Review block; in `kit/playbooks/goal.md`, that the day-one draft story PR is run through the check and only `review:` and `evidence:` findings may remain (#400's "a draft story PR is checked too"); in next-task.md and `kit/playbooks/parallel.md` Landing, that exit 3 means merged (never retry; clear the findings and run the audit to 0 before the next merge), that the bar needs a repo that allows merge commits, and the branch cleanup in Landing step 5; and the two commands in `docs/reference.md`. | G4 green; a case-insensitive `git grep` over `kit/` for "until the kit ships", "until that script ships", "until the merge-at-bar script ships" and "merge-at-bar" finds nothing (design.md, task 5); G3 33b holds the final-pr template's section 1 (placeholders replaced by fixed text) passing the part rules and review-loop.md's Review example passing the Review rules. |
| [REQ-V170-12] | The story SHALL be proven outside the gates: a fresh clone of specter merges a test PR into an integration branch of the sandbox repo through the kit's filler and bar, with one refused merge shown first and a stacked PR shown retargeted after the bar deletes its base, recorded as the story PR's Evidence and in `tests/live/github/README.md`; and the landing audit SHALL show 0 at three landings in a row after the story merges, recorded on #335. | The story PR's Evidence block holds the transcript; three audit outputs on #335. |
| [REQ-V170-13] | Behaviour outside these changes is unchanged: `provenance.py`, `ready.py`, `gates.py`, `track.py` and the orchestrator keep their code, no dependency or GitHub Actions workflow is added, and no hygiene pin or long-line count in `.specs/spec-kit.json` grows. | G1 to G4 and G6 green; `git diff` of the story touches none of the four scripts, `orchestrator/` or `.specs/spec-kit.json`. |

## Out of scope

- **The render script.** It needs Playwright; `tests/shots.sh` already renders evidence in specter (not a gate, not
  installed). Its two extras, dark and light schemes and the `scrollWidth` print, go to the render check in #389, which is
  specter's own: projects that install the kit get no render tool (design.md, call 5).
- **`resume --check`** (config files, Keychain item, worktrees): the orchestrator's config is validated at load and its token
  is minted before any dispatch; worktrees are the landing audit's (design.md, call 6).
- **The plan issue's merged list against GitHub**: cut; the list is free prose in one project's plan issue (design.md, call 4).
- **The `### Retro notes` rule** waits for #330, which defines the notes (design.md, call 3).
- **Orchestrator PR bodies.** `orchestrator/assemble.py` writes the review-loop table form with none of the five parts, no
  Evidence, no `VERDICT:` and no gates line, so the check refuses its bodies. No factory body reaches the bar today: the
  orchestrator opens PRs against the default branch, and a ported mirror PR gets a body written at the bar (design.md,
  "Known gaps").
- **"A render a reviewer cites is linked in the body"** (#400's board widening): no deterministic reading of what a review
  cites as a render; the Evidence rule covers the missing-block half, and the render check is #389.
- **Agents the worktree check cannot see:** a builder in another clone, or one running outside a worktree. The kit runs
  agents in worktrees of the dispatching clone (`kit/playbooks/parallel.md`, Before a batch step 2), so the check stands
  for them in the normal case.
- **Self-reported SHAs.** Provenance still trusts the SHAs the body names (its own `shortcut:`); slice 2 takes them from
  GitHub reviews and commit statuses.

## Decisions

None is the maintainer's by rule. The story changes no release, tag, setting, `AGENTS.md` row or org policy: it adds no
gate to the Gates table, and the PR-body check is a tightening of the merge bar that the retro 4 board raised (#400), which
`kit/roles/README.md` makes the Board's call. The live proof's GitHub writes in the sandbox repo need the maintainer's OK
in that session, as `tests/live/github/README.md` says; that is a run step, not a decision. Every other call is the
controller's, recorded with its trade-off in design.md.
