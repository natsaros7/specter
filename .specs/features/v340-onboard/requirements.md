# v340 Onboard a repo for the factory in one command — Requirements

Status: In progress 2026-12-21 (no decision here is the maintainer's by rule)
Tracker: #753 (refs #541, #542). Size S: one script, four templates, its test, a README section.

## Why

url-shortener's setup for its first factory run (#542) was by hand: four ruleset POSTs and four `gh label create`
calls, after the App install. Every next repo would repeat that, and a missed ruleset or label only shows mid-run.

## User story

As the maintainer, I want one idempotent command that checks the App and creates a repo's missing labels and rulesets,
so that a new repo is ready for the factory in one step and a rerun changes nothing.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V340-01] | `orchestrator/onboard.py <owner/repo> --config <file>` SHALL first mint a token with the config's `platform.token_cmd` (`orchestrator/platform_gh.py#mint`, shared with the run) and read the repo with it. On a failure it SHALL print the App's install link and exit 1 with no other call. The token SHALL never be printed or put on argv. | `orchestrator/tests/onboard_test.py` (G6 o13): not installed → exit 1, the link, no label or ruleset call; the token is in no output and no argv, and only the repo read carries it |
| [REQ-V340-02] | It SHALL create each label of `organize.LABELS` and each ruleset of `orchestrator/rulesets/*.json` the repo lacks (rulesets matched by name), with the maintainer's own `gh` login. It SHALL never edit or delete. It SHALL print one `ok`, `done` or (`--dry-run`) `would create` line per object. | test: all there → 9 `ok` lines, no write; some missing → only those created, a rerun writes nothing; `--dry-run` → 8 `would create`, no write; live: url-shortener prints 9 `ok` lines and keeps its 4 rulesets and 4 labels |
| [REQ-V340-03] | The four templates SHALL be specter's own live rulesets as the API takes them (name, target, enforcement, conditions, rules, bypass_actors), each with only the repository admin role as a bypass, set to always. | test: four names, those six keys, the admin bypass |
| [REQ-V340-04] | Exit codes: 0 all there or created, 1 a check or `gh` call failed (a `FAIL` line naming it), 2 bad input: an unreadable config, no valid `platform` section, or a `platform.repo` that is not the repo named. | test: a failing create → 1 with `FAIL`; another repo or no platform → 2 |

## Out of scope

- Installing the App or writing the config: both need the maintainer's hands (the install page, the key in the keychain).
- Repairing a ruleset whose name matches but whose rules differ: it is reported `ok`. Comparing rules is a later step if drift shows up.
