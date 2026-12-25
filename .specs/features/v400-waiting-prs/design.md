# v400 Waiting PRs — Design

## The list and its writer ([REQ-V400-01])

`orchestrator/board_prs.py#refresh` follows `board_queue.py#refresh`: one `gh pr list --repo <platform.repo> --state
open --json number,title,url,author,baseRefName,headRefName,isDraft,body`, the user's own gh login, a 60 s timeout, and
`board.write_file` for the atomic write. `prs.json` holds `{"repos": {"<owner/name>": {"fetched": <epoch>, "prs": [...]}}}`,
so a refresh per config file adds its repository and keeps the others. PR bodies are read for the Risk tier line only
and never stored. `board_prs.py#needs` names why a PR waits, or None: the tier line's human (`spot`, `required`, or a
`none → spot` raise), a story PR, or a PR into an integration branch whose head is not `orch/<f>/task-<n>`.

## The pane ([REQ-V400-02])

`board_prs.py#_repos` reads the file back through the same checks (it is plain JSON anyone could write) and keeps each
repository's fetch time. Waiting on you adds one line, "PRs as of <time> · refresh with `board --refresh-prs`", and an
entry whose repository's list is over a day old carries `stale` (greyed, "as of <date>"). The old hand-made list (a bare
JSON array) is read as one list of unknown age, greyed, and the first refresh drops it. A refresh dates its list from
before the gh call, so a PR that opens while gh runs is not taken as merged.

## A delivered run's own PR ([REQ-V400-03])

`board_prs.py#ask` reads a run's journal: the last `tier` line's human and the `pr_opened` url (not a draft).
`board_model.build_run` keeps it as the run's `ask`. `board_prs.py#waiting` joins both sources: a run's PR at a human tier,
within `FRESH_S` (7 days) of its `pr_opened`, unless its repository was refreshed after the PR opened and the list does not hold it
(an older journal, say of a deleted repository, is no live ask: only a refreshed list shows it, #852); the refreshed list wins on the same
url.

| Option | For | Against |
|---|---|---|
| A. Journal first, refresh to correct (taken) | right before any refresh, no network from a render | a merged PR shows until the next refresh |
| B. Refresh only | one source | blind until someone refreshes, the bug in #845 |
| C. gh from the render | always current | refused: the board makes no network call |

## Decisions

- 2026-12-25, by the coordinating session's brief (#845): the `board --refresh-queue` pattern, as-of and stale greying,
  the run's own journal before a refresh. One repository per refresh (the config's), option A.
