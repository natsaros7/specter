# v172 track.py: fewer GraphQL calls — Design

All changes are in `kit/scripts/track.py` ([REQ-V172-01] to [REQ-V172-06]); the cases are in `tests/track_test.py`, called
by G3 section 32 (the one shell edit, made by the session: a headless builder may not write a `.sh` file).

## Approach

| Need | Before | After |
|---|---|---|
| Project id, Status options | `field-list` + `project view` (GraphQL) | one `repositoryOwner{... on User/Organization {projectV2}}` query |
| Issues and their column | `issue list` + whole-board `item-list` | `repository.issues` pages with `projectItems{project{id} fieldValueByName}`, matched on the project id |
| Blockers | one `issue view` per blocked issue | aliased `issue(number:)` queries, 25 per call, `blockedBy` plus body and first 100 comments |
| Labels | `label list` per move (GraphQL) | REST `repos/R/labels`, once per run |
| Label edits | `issue edit` (GraphQL) | REST POST / DELETE on `issues/N/labels` |
| Create issue | none | REST `POST repos/R/issues` |
| Board add and column | one call per issue | aliased `addProjectV2ItemById` then `updateProjectV2ItemFieldValue`, 50 per call |
| Repo slug | `gh -R` | `--repo`, else `gh api repos/{owner}/{repo}` (REST) |

Traceability: the audit rows are [REQ-V172-01]; the move rows [REQ-V172-02]; the create and board rows with `file`
[REQ-V172-03]; `rate_limit` [REQ-V172-04]; the unchanged CLI, output and exit codes, with `merge_bar.py`'s landing audit
reading them [REQ-V172-05]; the files touched [REQ-V172-06] (see Decisions for the two pins and `merge_bar_test.py`).

GraphQL calls for a run: audit = 1 + pages + candidate chunks; move = 1 read + 1 or 2 mutations; file of N = 1 + 2 per 50.
Every gh call is `gh api`: REST counts against the REST budget, not the GraphQL one.

## Decisions (the builder's, for review)

- **`file` is the first argument** (`track.py file ...`): the move form's positional `ISSUE` is an int, so no ambiguity,
  but a leading keyword keeps both parsers small. Board flags follow it.
- **`--batch FILE`** exists only because the done criterion (20 issues, under 20 GraphQL calls) cannot hold one run per
  issue: adding an item needs the item's id back before its column can be set, so a lone `file` costs 3 calls.
- **Pull requests**: a move reads `issueOrPullRequest` (the shared fields only: a PR's `state` is another enum). The audit
  lists issues only, which is what `gh issue list` did: a PR item on the board is not compared. Blocker reads name issues from
  that list, so they stay `issue(number:)`. `file` resolves no number.
- **Blocker comments**: first 100 comments only (`shortcut:` in the code).
- **The rate-limit floor** is a constant of 100 GraphQL points left; an audit of 262 issues costs about 10.
- **`tests/merge_bar_test.py` changes** (its fake gh answered the old `gh project` and `gh issue list` calls for the
  landing audit): the fake now tells track.py's GraphQL reads apart by query text, and `writes()` counts only mutations.
  `merge_bar.py` is untouched. `.specs/spec-kit.json` lowers two long-line pins (`track.py` 1 to none, `track.sh` 18 to 11).
- **G3 section 32** keeps its fake `gh` and fixtures (section 33 reuses them) and drops the track cases for one line
  running `tests/track_test.py`, which has its own fake.

## Tests

`tests/track_test.py`, one `ok <name>` or `FAIL <name>` line per case, exit 1 on any failure, stdlib only. A fake `gh`
(a Python script on PATH) logs argv, answers GraphQL by query text from an in-memory model (paged by cursor) and REST by
path, and the test counts calls by kind. Any `gh` call that is not `gh api` fails the case.
