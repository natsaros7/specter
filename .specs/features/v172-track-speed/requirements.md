# v172 track.py: fewer GraphQL calls, file and board in one step — Requirements

Status: In progress 2026-12-07 (no decision here is the maintainer's by rule)
Tracker: #339 (REST where REST can do the job, batch the rest), retro 4 pain on drift (filing and boarding are two steps).
Story branch `story/track-speed/integration`. Size S: one script, its Python test, its docs.

## Why

Verified on `main` (`dd61260`) 2026-12-07:

- **Every landing runs `track.py --audit`** (`merge_bar.py` calls it). It reads the board with `gh project item-list` and
  the issues with `gh issue list`, both GraphQL that gh pages 100 at a time, then runs one `gh issue view` per blocked
  issue. 262 issues is slow enough that the maintainer backgrounded a run, and the GraphQL budget is shared by every agent.
- **A move costs seven calls**: `gh label list`, `gh issue view`, `field-list`, `project view`, `item-list` (the whole
  board, to find one item), `item-add`, `item-edit`, then `gh issue edit`.
- **Filing and boarding are two steps** (retros 1 to 4): every issue filed after the last board move is off the board, and
  the audit finds it. No command files an issue onto the board.

## User story

As a maintainer, I want the landing audit and a status move to use a handful of GraphQL calls, and one command that files
an issue onto the board, so that landings stop stalling, the shared GraphQL budget lasts, and new issues are never off the board.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V172-01] | `track.py --audit` SHALL read the project's id, Status options and every repo issue (with labels and the board item and column) in paginated GraphQL queries of 100 issues, then the blocker data of the blocked candidates in aliased queries of 25, and compare in memory. Output and exit codes SHALL be unchanged. | tests/track_test.py: an audit over 250 issues makes 1 + 3 + candidates/25 GraphQL calls (fewer than 10), none per issue, and prints the same mismatch lines as before. |
| [REQ-V172-02] | A status move SHALL use one GraphQL read (project, Status options, the issue and its board item), the label list over REST (one call per page, once per run), one GraphQL mutation (two when the issue is off the board), and REST for the label edits. | test: a move logs at most 3 GraphQL calls, no `gh label list`, `gh issue`, or `gh project` call; label edits are `gh api` POST and DELETE. |
| [REQ-V172-03] | `track.py file --title T --body-file F [--label L] [STATUS]` SHALL create the issue over REST, then board it and set its Status column with the status label, and print `#N: filed, column C, label L`. `file --batch FILE` (a JSON list of `{title, body, labels, status}`) SHALL file many in one run with the board calls batched in aliased mutations of 50. STATUS defaults to backlog. A failure after an issue is created SHALL name every filed issue and say to run `track.py N STATUS`. | test: filing 20 issues in one run logs fewer than 20 GraphQL calls (3 here) and 20 REST creates; one issue by the CLI logs 3; a failed board call names the filed numbers; a missing status label changes nothing. |
| [REQ-V172-04] | Before any GraphQL call a run SHALL read `gh api rate_limit` (REST) and exit 2 with a message naming the remaining budget when GraphQL has fewer than 100 left. A failed rate-limit read SHALL not block the run. | test: 50 left exits 2 with no GraphQL call; a failing rate_limit read still runs. |
| [REQ-V172-05] | The CLI of a move and of `--audit`, their output lines and their exit codes (0 clean or moved, 1 mismatches, 2 bad input or gh failure) SHALL stay as they were; `merge_bar.py`'s landing audit needs no change. `--dry-run` runs the reads and prints the writes (now `gh api` commands). | the old section 32 cases, ported to tests/track_test.py, all pass; `merge_bar_test.py` unchanged and green. |
| [REQ-V172-06] | Nothing outside `track.py`, its test and its docs changes: not `provenance.py`, `merge_bar.py`, `pr_body.py`, `ready.py`. | `git diff main` names none of them. |

## Out of scope

- **`provenance.py` and `ready.py` over REST** (#339's later comment): another story is changing those files now.
- **Closing or reopening issues**: `track.py` never wrote issue state; the label and column writes are what it has.
- **A persistent cache between runs**: a run is one process; the cache is per run.
