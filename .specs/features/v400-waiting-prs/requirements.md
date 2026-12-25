# v400 Waiting PRs — Requirements

Status: In progress 2026-12-25
Tracker: #845. Size S: the pull requests that wait for the maintainer, refreshed by a command, dated on the page, and
read from a delivered run's own journal before any refresh.

## Why

Waiting on you listed pull requests from `~/.specter-run/prs.json`, a `gh pr list` snapshot written by hand weeks
earlier for a repository since deleted. Nothing refreshed it and the page gave it no age. Two factory PRs that did wait
for the maintainer's review never showed there.

## User story

As the maintainer, I want Waiting on you to list the pull requests that need me, with how old that list is, and to show
a PR the factory just delivered at a human tier straight away, so that I review what waits and never act on a stale list.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V400-01] | `specter_run.py board --refresh-prs` SHALL make one read-only `gh pr list` call for the config's `platform.repo` and write that repository's entry in `prs.json` atomically, keeping the other repositories' entries. It SHALL keep only open, non-draft PRs that wait for a human: a factory PR whose Risk tier says `human: spot` or `required` (or `none → spot`), a story PR (head `orch/<f>/integration`), and a PR into `orch/<f>/integration` that is not a factory task branch; each with its number, title, url, author and why. A failed call SHALL leave the file as it was and exit 1; no `platform.repo` exits 2. | test: a fake gh's list gives the three kinds and drops a task PR at `human: none`, a draft and a plain PR; a second repo's entry stays; gh failing leaves the file and exits 1 |
| [REQ-V400-02] | Waiting on you SHALL say how old its PR list is ("PRs as of <time>", or that none was fetched) with the refresh command, and SHALL grey a PR whose repository's list is older than a day. Titles are escaped and only `https://` links kept. | test: a fresh list reads as of its time, a two-day-old one greys its PRs and says so; a hostile title and a `javascript:` url stay inert; the proof shows both at 1280 |
| [REQ-V400-03] | A run that pushed its PR with a `tier` line at `human: spot` or `required` SHALL show that PR in Waiting on you from its own journal, before any refresh, for 7 days after it opened; an older one only when a refreshed list holds it (#852). A refresh of its repository newer than the PR that does not list it (merged or closed) SHALL drop it; a refreshed entry with the same url SHALL replace it. | test: a delivered run at `spot` shows with no prs.json; eight days old it does not, unless a refresh lists it; at `none` it does not; a newer refresh without it drops it, an older one keeps it; the same url shows once |

Out of scope: a refresh from the page (the board makes no network call), a story PR read from the organizer's journals,
and `ready.py`'s own raise of `none` to `spot`, which only a refresh sees.
