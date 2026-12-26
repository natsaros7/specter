# v350 Send a spec back — Requirements

Status: In progress 2026-12-22 (no decision here is the maintainer's by rule)
Tracker: #778. Size M: one new mixin, a revise mode of the spec station, one prompt, one kind, tests, three docs.

## Why

The maintainer's words on the url-shortener rehearsal's spec PR (2026-12-22): "fix this: there's no way to send a spec
back for changes. You can only edit it before merging, or close it - or have a story about it." Today a spec PR has two
answers: merge (approve) or close (stop, and a new pick spends the spec again). A wanted change means editing the spec
branch by hand.

## User story

As the maintainer, I want a "Request changes" review on the spec PR to make the factory revise the same spec on the same
PR, so that I steer the spec in words and never edit it by hand or restart the story.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V350-01] | On an open spec PR, the organizer SHALL read the PR's head commit and its reviews. The newest review that is APPROVED or CHANGES_REQUESTED, by a listed maintainer who is not the bot (`orchestrator/resume.py#human`), decides. It SHALL return stage `spec-revise` when that review is CHANGES_REQUESTED and was made on the PR's current head commit. Otherwise the stage SHALL stay `spec-review`, waiting as today: no review, a COMMENTED review, a review by anyone else, or a review on an older commit. | G6 o31l: a maintainer's CHANGES_REQUESTED at the head → `spec-revise` and one revise run; the same review after the revision's push (an older commit) → `spec-review`, no dispatch; a non-maintainer's → `spec-review`; an APPROVED newer than a CHANGES_REQUESTED → `spec-review` |
| [REQ-V350-02] | The spec station's revise run SHALL fetch the spec branch, detach the task worktree at its head and dispatch the planner once with the `spec-revise` prompt. The prompt carries the feature, the spec rules of the `spec` prompt, the review's body and its line comments (path, line, body), screened and fenced like any posted text. Containment SHALL accept only a non-empty change that edits one or more of the three files of `.specs/features/<f>/` as regular files; anything else halts as a tripwire. spec_lint and the buildable check SHALL run with one fix dispatch, as for a new spec. | o31l: an edit of `requirements.md` → accepted; a new file, an edit outside the folder, or no change → tripwire hold, nothing pushed |
| [REQ-V350-03] | An accepted revision SHALL be one commit on top of the spec branch, pushed without force (`orchestrator/platform_gh.py#push`). A rejected push holds as infra. The factory SHALL post one comment on the spec PR that names the changed files, links the review and quotes the planner's `## What changed` section, screened. When the report has a `## Final PR section 1`, the spec PR body's section between the `<!-- story:section1 -->` lines SHALL be replaced with it. The PR stays open. | o31l: `orch/new-thing/spec~1` is the old head; one comment with obj `spec-revise`; the PR body's section 1 is the new draft |
| [REQ-V350-04] | The story marker SHALL count revisions (`revisions: <n>`). A send-back that would be the third SHALL hold the story at the maintainer rung, kind `spec-sent-back`, with a link to the review, and dispatch nothing. A revise run SHALL pass the story budget check first, and its dispatches count in the story's spend. | o31l: with `revisions: 2` a fresh CHANGES_REQUESTED holds at `maintainer`, no dispatch |
| [REQ-V350-05] | `docs/how-it-works.md` "Where you act", `docs/run-the-factory.md` and `kit/playbooks/organize.md` SHALL name the third answer (approve by merging, send back with "Request changes", stop by closing) and the bound of two. | G4 docs check; the three files say it |

## Out of scope

- Plain PR comments or line comments without a review: only a submitted "Request changes" review sends a spec back.
- A send-back after the spec is merged: a merged spec is approved; changes then go through a decision task or a new card.
- Dismissed reviews: GitHub keeps a dismissed review's state as DISMISSED, which the rule ignores.
