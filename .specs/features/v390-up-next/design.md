# v390 Up next — Design

## Where the order comes from ([REQ-V390-01])

`organize.py#Organizer.choose` walks the maintainer's picks oldest first and takes the first one that is not held,
stopped, done or guarded. The four exits move into `orchestrator/pick_order.py#verdict`, a pure function, so the
order has one rule. The facts it needs cost platform calls in a fixed order (the marker comment, the story PR, the
trust check on a checkout of main), so they come in as callables and the function asks them only when its order reaches
them: the organizer makes the same calls as before, no more. `picked()`, `human()` and `held()` stay as they are.

## How the board gets it ([REQ-V390-02], [REQ-V390-03])

| Option | Cost | Freshness | Verdict |
|---|---|---|---|
| A. The organizer journals `up_next` on each pass; `organize.py --survey` journals it on demand | none per pass (the facts are already read); one survey = one pass's reads | as of the last pass or survey, shown | **taken** |
| B. `board --refresh-queue` evaluates the picks and writes a JSON file, as the project board does | a second reader of picks, markers and PRs; a second file format | as of the refresh | dropped: the board would run the organizer's rule outside the organizer |
| C. The board reads labels and events at render | a GitHub call per render | live | refused: no platform call from a render |

A pass stops at the story it carries, so picks after it are `queued`: the organizer has not looked at them, and saying
more would be a guess. `--survey` looks at every pick for the idle case. It runs under the organizer's lock (a survey
while the organizer runs exits 2 with the lock's reason) and as a dry run: the guarded check writes no comment. The
journal it writes is an organizer journal (`up_next` is in `board_story.ORG`), so it never shows as a task run.
A survey reads a marker that trips (`Held`) as `held` and goes on, where a pass holds the story. A pass journals
`up_next` before `stage()`, which may still hold the carried story: the board reads that `next` as `held` when an
`organize_held` for it follows in the same journal.

## The rail

Above the runs: "Up next" with the carried story (issue, title, pick time), then the waiting picks, each with its one
word (held, stopped, done, guarded, queued) as a chip of the shared state table, where held, queued and guarded join
the aliases on the failed, to do and waiting-for-a-human marks (`docs/design/style.md`), and "as of" the pass.
The style gallery's board page (`docs/design/gallery/build.py`) draws this control room as the look to aim for. Past five waiting picks the rest fold. One block per repo, named,
when more than one organizer has journaled. `board_story.up_next` reads the journals and drops a malformed row;
`board_next.py` renders; titles go through `esc()` and `board_queue.flagged`.

## The v380 leftovers ([REQ-V390-04])

The home fold keeps the operator's own home exactly; another `/Users/<x>` or `/home/<x>` folds only with a further
segment, so a route like `/home/{id}` in a tool target stays. The work-dir cut gets the home fold's left boundary.
`_step` reads each stream under its own guard: a stream that raises, or one over `stream.STREAM_MAX`, leaves a note naming
it on its step and the rest of the timeline stands. The escalation reason is folded once in the timeline, so the floor and
the Waiting card agree. Found on the way: a dispatch named by two `tools` lines read its stream twice; the names are deduped.

## A survey needs no agents' token ([REQ-V390-05])

`core.load_config(path, token=True)` keeps the one token check; `organize.py` passes `token=False` for `--survey` and
`--dry-run`. Both return before any dispatch: a dry run after `stage` and `save`, a held story before it routes a seat. A
task run (`specter_run.py task`, the organizer's child) loads with the default, so anything that dispatches still needs
the token.

## Trade-offs

| Choice | Took | Gave up |
|---|---|---|
| Journal the order, not a file | one source (the journal), no new format, free per pass | picks added since the last pass are missing until the next pass or a survey |
| Callables into a pure function | the organizer's calls and their order unchanged | a slightly odd signature |
| `queued` for picks past the carried one | no extra reads per pass | no reason for them until a survey |
| A `token` flag on `load_config` | one check, the caller says whether it dispatches; a caller that omits it fails closed | a flag on a loader |

## Decisions

- 2026-12-23, by the coordinating session's brief: one pure verdict, no GitHub from a render, board_queue's flag
  pattern for titles. The mechanism (A) is this design's pick.
