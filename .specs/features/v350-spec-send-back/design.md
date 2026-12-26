# v350 Send a spec back — Design

`orchestrator/organize.py` is at its line budget (400), so the spec PR's three answers move into one new mixin,
`orchestrator/spec_review.py` (`class SpecReview`), which `Organizer` inherits: `approval()` moves there unchanged
apart from the send-back branch ([REQ-V350-01] [REQ-V350-04]), and `revise_step()` sits beside `spec_step()`'s shape.
The revise run is `SpecRun.revise()` in `orchestrator/spec_station.py` ([REQ-V350-02] [REQ-V350-03]); it reuses
`setup()`, the lint-and-fix loop of `write()`, `commit()`, `tripwire()` and `guard_check()`.

## Decisions (the builder's, for review)

- **"Made on the head commit" is the review's `commit_id` equal to the PR's `headRefOid`.** The reviews come from REST
  `GET pulls/<n>/reviews` (numeric ids, `user` with its `type`, `commit_id`, `html_url`), not from `gh pr list --json
  reviews`, whose GraphQL ids the line-comment route cannot take. No clock compare: after the factory pushes a revision, the old review is
  on an older commit and the story waits by itself. A maintainer sends it back again with a new review.
- **The newest deciding review wins.** Only APPROVED and CHANGES_REQUESTED decide; COMMENTED and DISMISSED never do, so a
  comment after a request does not cancel it, and an approval after a request does.
- **Line comments** come from `GET pulls/<n>/reviews/<id>/comments`. `Platform.api` gains these two routes, GET only.
  The source grep still bans every `pulls/…/reviews` string but these two whole read calls and the route list, since
  `Platform.gh` passes `api` through. The review body and comments are a maintainer's words, yet they pass `pr_text` and
  `escalation._fence` like any post: the rule is one screen for all posted text.
- **Containment for a revision**: `git status --porcelain` from the spec head lists only ` M` or `M ` entries, each one
  of the three files, each a regular file; no nested repository. A new, deleted or renamed path halts as a tripwire.
- **Every task guarded after a revision** holds at the maintainer rung (kind `spec-sent-back`) with the lines, and
  pushes nothing: the spec PR is already open, so the new-spec path's "stop the story" does not fit.
- **The bound** is the marker's `revisions` field (digits, checked in `marker()` like `spec_pr`). The third send-back holds
  before any dispatch: the maintainer then edits the branch, merges as it is, or closes the PR.
- **The new kind** `spec-sent-back` in `escalation.KINDS`: category decision, rung maintainer, cause spec.
- **The section 1 rewrite** uses `gh pr edit --body-file`, as `orchestrator/story_pr.py` does for the story PR. It reads the
  body of the PR the story recorded, by number: a fork's PR can share the branch name. A body without exactly one pair of
  section 1 markers stays as it is.
- **The revise prompt pins citations** to the spec's base, the merge base of the default branch and the spec head, since git
  fails in the planner's box (#779).

## Docs

[REQ-V350-05] "Where you act" in `docs/how-it-works.md` gets the third answer in its first bullet; `docs/run-the-factory.md`
and `kit/playbooks/organize.md` say the same where they describe the spec PR.

## Trade-offs

| Option | For | Against |
|---|---|---|
| A "Request changes" review (chosen) | GitHub's own control for "not yet"; its author and commit are on the record | a maintainer must submit a review, not only comment |
| A label such as `specter:revise` | one click | no place for the reasons; a label carries no commit, so a stale one could rerun |
| A slash command in a PR comment | free text | a new parser and a new trust rule for comment authors |

## Tests

G6 o31l (`orchestrator/tests/sections/organize.sh`) gains the send-back cases on the fake platform: `fakes/gh` serves
`headRefOid` in `pr list` from `gh.prs`, and the two new GET routes from `gh.reviews` and `gh.reviewcomments`;
`fakes/specwrite.py` gains a `revise` mode (an edit of `requirements.md` and a report with `## What changed` and a new
`## Final PR section 1`) and modes for the containment cases. `orchestrator/tests/operations_test.py` keeps its
approval cases green after the move.
