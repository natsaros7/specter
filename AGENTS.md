# specter: instructions for AI agents

You are inside **specter**, a spec-first workflow that any coding agent can follow.

## Whatever the user's first message is ("go", "hi", "what is this?"), follow [`GO.md`](GO.md).

Exception: "pick up and continue", "resume" or "continue" in this repo means work on specter itself. Read the pinned
GitHub plan issue (`gh issue list --state open`; its body is the current state and order) and the Working rules in
[`docs/retro/ledger.md`](docs/retro/ledger.md), then run the plan's next item. Skip GO.

It walks them through it: look at their project → propose → install on their yes → setup interview → done.
If they only want to understand the kit first, summarise `README.md` and `PHILOSOPHY.md` in under 10 lines, then
offer GO.

## Map of this repo

| Path | What |
|---|---|
| `GO.md` | The one-conversation flow: assess, install, set up |
| `README.md` / `PHILOSOPHY.md` | Human guide / the why |
| `install.sh` | One-command install, upgrade and uninstall (used by GO) |
| `kit/` | What gets copied into `<project>/.specs/kit/`: rules, playbooks, templates, scripts, docs |
| `kit/adapters/` | Thin per-agent extras: the Claude agent cards (Planner, Builder, Inspector) and the Cursor rule. The installer also wires Codex, Gemini, Copilot and Antigravity, with the skill in `kit/skill/` and marker blocks |
| `orchestrator/` | specter-run, slice 1 (not installed into projects): the task loop, its fakes and `selftest.sh` (G6); see its README |
| `examples/acme-shop/` | A worked example: a Java 21 / Spring Boot 4 shop and its full `.specs/` tree |
| `examples/cite-demo/` | A tiny fixture whose citations fail on purpose (README demo) |
| `tests/selftest.sh` | Lints the examples and dry-runs the installer |
| `tests/gates.sh` | Runs G1 to G4 and G6, `--docker` inside a container (use it where scanners slow the host), `--only G3` for one |
| `tests/acme-build.sh` | Optional G5: builds acme-shop with JDK 21 (`--docker`: Maven in a container) |
| `tests/live/` | Sandbox kit for the live GitHub recipes (`github/sandbox.sh`) and other live tests, such as the control room's web address (`remote/run.sh`); run by hand, not by a gate |
| `.specs/` | Specter's own development specs, written with specter |

## Working on specter itself

Only when the user asks to change specter (not to install it). Spec non-trivial changes in `.specs/features/` first.
A change is mergeable only if every gate exits 0 (a docs-only change: G1 and G4, the `gates_docs_rows` of
`.specs/spec-kit.json`). Run them from the repo root; they are non-interactive and G1 to G4 and G6 need no network or JDK,
and the selftest works in a `mktemp` dir and leaves the tree untouched.

Normal way to run them: `sh tests/gates.sh --docker` (host security scanners make a bare run slow). Once per clone, enable the
pre-push hook that runs them: `git config core.hooksPath .githooks`. The hook unsets `SELFTEST_ONLY` and refuses a dirty tree; `SPECTER_SKIP_GATES=1` or `git push --no-verify` skips it.
The hook also exits 0 without gating when `python3 kit/scripts/gates.py --specs .specs --head <sha> --base <ref>` already passed HEAD's tree in full: every row of `.specs/steering/spec-rules.md` green (with `--scope` at that same `<ref>`, G1 and G4 for a docs-only head) and the tree unchanged, no `--file`, none of the `gates_partial_env` variables set, the same Gates table at HEAD, and a base that is an ancestor of HEAD (marker under `<git common dir>/specter/green/`). That run's G3 lane is Python 3.8.
On GitHub, `.github/workflows/gates.yml` runs the same `sh tests/gates.sh --docker` on every pull request into `main`: read-only token, no secrets.
A set `SELFTEST_ONLY` makes `gates.sh` print `G3 PARTIAL` and exit 1.
The gates' display names: G1 Yoda, G2 Sherlock, G3 Culling Game, G4 Black Mirror, G5 Capsule Corp, G6 MAGI.

| # | Gate | Command |
|---|---|---|
| G1 | Shell syntax of every shell file, and `hygiene.py` | `sh tests/gates.sh --only G1` |
| G2 | Example specs lint and citations | `sh tests/gates.sh --only G2` |
| G3 | Selftest (installer idempotency, hook, citations, drift, report, uninstall) | `sh tests/gates.sh --only G3` |
| G4 | Specter's own specs and the citations of the checked docs, README, these rows, the org check (`tests/org_check.py`: roster, cards, playbook owners, retired names, runner tiers, specter-only paths marked "not installed"), and the docs check (`tests/docs_check.py`: `docs/factory-config.md` against the config code, links in checked docs) | `sh tests/gates.sh --only G4` |
| G5 | Example build (optional; the one exception: `gates.sh` does not run it, so it keeps its own command; Maven runs in a container, never on the host; needs Docker and, on the first run, network, then offline; must run, not skip, when the diff touches `examples/acme-shop/` outside `.specs/`) | `sh tests/acme-build.sh --docker` |
| G6 | Orchestrator selftest | `sh tests/gates.sh --only G6` |

A release also refreshes `docs/overview/`: the deck, the roadmap, and any screenshot whose output changed.
A release, and a role card or playbook change, also reruns the eval set and adds its rows to `docs/evals/scoreboard.md`
(`examples/acme-shop/eval/README.md`); a `WORSE` line is looked into before the tag.

Don't invent features of the kit. If these files don't answer something, say so.
