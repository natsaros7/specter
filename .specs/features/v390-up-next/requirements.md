# v390 Up next — Requirements

Status: In progress 2026-12-23
Tracker: #826. Size M: the organizer's pick verdict as one pure function, its pick order journaled on each pass, shown on
the control room's rail; plus the v380 delta review's leftovers.

## Why

The control room follows one task, but it does not say what the factory takes next, or why a story the maintainer picked
does not move. That answer lives in `organize.py#Organizer.choose`, in four early exits the board cannot see. A board that
guessed the order from the labels would show a second rule that drifts from the real one.

## User story

As the maintainer, I want the control room to show which picked story the organizer carries next and why every other
picked story waits (held, stopped, done, guarded, or behind the next one), in the organizer's own order, so that I know
what to unblock without reading the organizer's journals or the issues.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V390-01] | `pick_order.verdict(at, issue, held, marker, merged, guarded)` SHALL be the one rule that says what the organizer does with a pick: `held`, `stopped` (stopped and not picked again since), `done` (its story PR merged), `guarded` (no feature, no `Spec:` line and a card that names only guarded paths), else `next`. It SHALL do no I/O: the marker, the story PR's merge and the guarded check come in as callables, asked only when the order reaches them. `Organizer.choose` SHALL decide by it alone, with `picked()`, `human()` and `held()` unchanged. | test: each verdict from its facts; a held pick asks for no marker, a marker with no story PR asks no merge, a pick with a feature asks no trust check; a pick newer than its stop is `next` with the marker cleared; o30's cases unchanged |
| [REQ-V390-02] | Each organizer pass SHALL journal one `up_next` event with its repo and its picks in pick order, each with its issue, its title (cut to 120 characters), its pick time and its verdict; picks after the one it carries read `queued`. It SHALL cost no extra platform call. `organize.py --survey` SHALL journal the same event with every pick's verdict (valid picks behind the first read `queued`; a marker that trips reads `held`) and change nothing: no stage, no comment, no label. | test: o30, two picks: `next` then `queued`; a held pick then a fresh one: `held`, `next`; a guarded card: `guarded`; `--survey` journals every verdict and writes nothing to the platform, two valid picks: `next` then `queued`, a tampered marker: `held` then `next` |
| [REQ-V390-03] | The control room's rail SHALL show, above the runs, each repo's newest `up_next`: the story the organizer carries next on one line (issue, title, pick time) and each waiting story with a one-word reason and its pick time, with "as of" the journal line's time. Titles are escaped and a title `scan_text.py` flags is marked, as the queue does. With no `up_next` journaled the rail says how to get one. The board makes no platform call. | test: the rail lists next, then held and queued with their words, in journal order; a next the same pass held after reads held; no pick: "nothing picked"; a hostile title is escaped and flagged; no event, the hint; the proof shows it at 1280 and 390, light and dark, with no overflow |
| [REQ-V390-04] | The v380 leftovers (#826): the home fold SHALL take only the operator's own home exactly and `/Users/<x>/…` or `/home/<x>/…` with a further segment, so a URL path like `/home/{id}` stays; the work-dir fold SHALL have a left boundary; a stream over `stream.STREAM_MAX` SHALL put a note on its step; the floor's escalation reason SHALL be folded; a stream that breaks SHALL be named on its step, the rest of the timeline kept; the one-look feature's layout requirement SHALL mark `board_sky_test.py` retired. | test: `@GetMapping("/home/{id}")` unchanged, `/a/w/x/z` unchanged for work `/w/x`; a stream over the cap: its step's note says so; a reason naming home reads `~`; a stream that raises: its step names it, the other steps stay |
| [REQ-V390-05] | `organize.py --survey` and `--dry-run` SHALL load a runtime-container config without `CLAUDE_CODE_OAUTH_TOKEN` in the environment, since neither dispatches an agent (#835); every other organizer pass and every task run SHALL still refuse such a config. | test: `load_config` refuses a container config with no token and loads it with `token=False`; with an empty token, o30's second dry run prints the line it prints with one, its survey journals the same `up_next`, and a real pass exits 2 naming the token |

## Out of scope

- Reordering or releasing picks from the board: the board stays read-only.
- A board-side GitHub read: `--survey` is the refresh, run by an agent, never by a render.
