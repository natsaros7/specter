# Factory board v2: target design

Reference design for bringing the factory board (`orchestrator/board_view.py`) into the quest map's visual language. These files are
**mockups, not code to copy.** They are Design Component pages (`*.dc.html`) exported from a Claude design canvas. Each one opens in a
browser, but it relies on the canvas runtime (`support.js`) and loads a Google Font, both of which the board's CSP forbids. Read them for
layout, copy, tokens and states. Rebuild them in `board_view.py`'s string templates.

Source canvas: https://claude.ai/artifact/Wyw566LNNqNvG3TN2Hc8DU
Built against: `SPECTER_UI_BRIEF.md` at `main` `701a3ba` (2026-11-30).

## Screens

| File | Screen | Data it reads (all exists today) |
|---|---|---|
| `Main.dc.html` | The factory floor: the cast and what each is doing, the live run as a constellation, Waiting on you, tonight's runs | `board_model.collect`: runs, outcomes, live step and role, cost today; `escalation.md` "Do this"; pushed branch + `tier.human` |
| `Run.dc.html` | A run's constellation: one track per round, the fix loop, the ghost on the live step, PR as the destination; step panel; gates by round | `build_run`: `steps[]` (kind, role, round, state, seconds, cost, tokens, gates), `models`, `dispatches`/`max_dispatches` |
| `Escalation.dc.html` | A star fell: category, Do this, the trail by round, evidence, paths | `escalated` event (`reason`, `round`, `category`, `action`), `escalation.md` sections, `gate-N.out` rows |
| `Rules.dc.html` | House rules: tiers, limits, gates, evals | `config.json` caps, `autonomy.md` tiers, `spec-rules.md` Gates table; evals E1–E5 from `docs/evals/` (markdown) |

The pages show sample data and leave `[PLACEHOLDERS]` where the real value isn't known.

## Tokens (taken from the quest map, `questmap.py#TEMPLATE`, dark default)

| Token | Value | Use |
|---|---|---|
| sky / sky-2 / sky-3 | `#0E1430` / `#141B3C` / `#1B2450` | page, panels, raised |
| line | `#2B3767` | borders, rules |
| ink / muted / faint | `#E8EBF8` / `#AAB2D4` / `#8892BD` | text |
| done | `#7FDCAE` | step ok, pushed |
| review | `#93B6FF` | branch waiting for a human |
| now | `#FFC75E` | live step, "Waiting on you", primary action |
| bad | `#FF9A8A` | gates red, escalated ("fell") |
| ghost | `#E6F2FF` | the ghost marking the live step |

Type: serif display (`Iowan Old Style, Palatino, Georgia`), hand labels (Architects Daughter, **embed as woff2** as `questmap.py` does),
system sans for body, mono for ids and paths. Panels have a 16 px radius. The constellation lines use two pen passes (2 px at 0.75 opacity,
then 1 px offset at 0.35).

## State vocabulary (one set, closes brief C2)

| Journal / model | Shown as |
|---|---|
| step `ok` | filled mint star with ring |
| step `bad` | coral star with ✕; run-level: "fell at <step>, round N" |
| step `live` | gold star with glow, ghost above it, label "now" |
| step `todo` | dashed ring (projected round 2 is drawn faint) |
| run `PR pushed` | four-point star, "reached its star" |
| run `escalated` | falling star |
| run `stopped` / `stale` | faint ring (not drawn yet; reuse `todo` styling plus a label) |

## Not in scope (marked #210 in the mockups)

Repo name, who started a run, GitHub PR link and state, budgets and spend caps, retry lineage, shared rules with `.specter/` overrides.
Leave these out. Don't stub them.

## Constraints for the implementation

- Keep the Python string templates: no framework, no build step, works without JS.
- Keep the CSP and the escaping as they are. No external fonts or scripts.
- Use one shared token set that `questmap.py` can import later (closes brief C1–C4).
- `prefers-reduced-motion` stops the live glow and pulse. Keep a light mode (the map's light tokens).
- At phone width the constellation turns vertical, as the map does at 640 px.
