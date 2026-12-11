<p align="center"><img src="docs/assets/specter-logo.svg" width="160" alt="specter logo: a friendly ghost made of a spec page"></p>

<h1 align="center">specter</h1>

<p align="center"><b>A spec-first workflow for AI coding agents on existing codebases, with a lint that fails when a citation is wrong.</b></p>

<p align="center">
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <a href="CHANGELOG.md"><img alt="latest tag" src="https://img.shields.io/github/v/tag/natsaros7/specter"></a>
</p>

AI agents write specs that sound right and cite code that doesn't exist. Specter makes them cite `path:line` for every
claim, and a stdlib Python lint fails the build when a citation names a missing file or a line that isn't there. It is
for codebases that already run: setup reads your code, writes as-built docs, and logs what doesn't match in a dated
Drift Register. Since 0.7 it also labels each change by risk and says when a human must look. The direction is a
code factory that works from a goal and a spec, with a human in the loop only where the rules say so. Its first
piece, an orchestrator that runs one task at a time in a sandbox, is on `main`: see
[where it is going](#where-it-is-going) and [the factory explainer](docs/overview/factory.html).

<p align="center"><img src="docs/assets/lint-demo.svg" alt="The lint checks three citations an agent wrote: one is valid, one points past the end of the file, one names a file that doesn't exist. Exit code 1." width="100%"></p>

## How the factory works

<p align="center"><img src="docs/img/factory-line.svg" alt="The factory line: setup, pass list, build, gates, review, assemble and publish, with the fix-round loop, the escalation exit, the human merge, the recorder and the harness" width="100%"></p>

The orchestrator is a script, not an agent. It runs a task through a pass list (Opus), a build (Haiku in the shipped configs, in a container), gates from a
trusted copy and a fresh-context review (Opus), with at most two fix rounds, then pushes a PR to the story's integration branch or escalates. One real R2 task took 299 s. STOP halts it: [every station and its evidence](docs/how-it-works.md).

### The company

<p align="center"><img src="docs/img/org-chart.svg" alt="The factory's company: the Maintainer at the top; the Planner, the Organizer and the Board under the Maintainer; the Build, Inspection and Operations managers under the Organizer; the Builder, the Inspector and Gates and tools under their managers, each with its tier and whether its seat is filled today" width="100%"></p>

The factory runs like a small company of ten roles. The [roster](kit/roles/README.md), the [charter](kit/CHARTER.md) and a card per role install with the kit. Building is cheap, inspection costs more, and planning and decisions get the best model: the Builder runs on light, the Inspector on standard (deep on the trust layer), the Planner, the Organizer, the Board and the three managers on deep, and scripts decide pass or fail. Whoever writes the code never approves it.

<p align="center"><img src="docs/img/ladder.svg" alt="The escalation ladder, bottom to top: a station stops its own item, its manager decides or calls the Board, the Board returns one call or up to three options, the Maintainer settles it; a tripwire goes straight to the Maintainer. Beside it, the two merge levels: a task PR into the story branch at the bar by a script, the story PR into the default branch by the Maintainer" width="100%"></p>

A problem climbs one rung at a time, and it reaches the Maintainer only with its context and up to three proposals. A tripwire, a change to a guarded path that no task planned, skips the ladder and stops at the Maintainer. Work merges at two levels: a script merges each task PR into the story's integration branch at the bar (gates and a clean review at the head, an Evidence block, provenance), and the Maintainer merges one story PR into `main`. A planned change to the trust layer is built by hand on deep and inspected deep and adversarially. Every wave ends in a retro, and a problem that keeps coming back becomes a scripted check ([how it learns](docs/how-it-works.md#the-company)). Today a session acts in the empty seats, and the code still runs the Inspector on Opus for every task (#370) and stops every escalation for a listed maintainer (#369).

## Try it in 2 minutes, no install

You need `git` and Python 3.8+. Nothing is installed and nothing leaves your machine.

```bash
git clone https://github.com/natsaros7/specter.git ~/tools/specter && cd ~/tools/specter
python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs                 # exit 0: structure and REQ traceability
python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs --cites         # exit 0: every citation resolves
python3 kit/scripts/spec_lint.py --specs examples/cite-demo/.specs --cites         # exit 1, on purpose: broken citations
python3 kit/scripts/spec_report.py --specs examples/acme-shop/.specs --out /tmp/report.html
python3 -m webbrowser file:///tmp/report.html                                      # any OS with a browser
```

[`examples/acme-shop/.specs/`](examples/acme-shop/.specs/README.md) is a full spec tree for a fictional shop; its
citations resolve against real code. [`examples/cite-demo/`](examples/cite-demo/) is a fixture whose citations break.

<p align="center"><img src="docs/assets/report.png" alt="spec report: features with progress, open drift with age, lint and citation counts" width="80%"></p>

## Set it up on your project

Open your agent (Codex, Claude Code, Cursor, Copilot, Gemini CLI…) **in your project** and paste:

```text
Follow ~/tools/specter/GO.md for this project.
```

The agent looks at the project, says what it would set up, and asks before changing anything. It then asks a few
questions (`ok` accepts every default) and writes the specs; most of the time goes to the agent reading code. Commit
`.specs/`; teammates get it with the repo and never need specter itself.

<p align="center"><img src="docs/assets/go-flow.svg" alt="Paste one line; the agent looks, proposes, installs on your yes, interviews you, and generates the specs" width="100%"></p>

Without AI: `~/tools/specter/install.sh ~/code/my-project` (add `--dry-run` to see every path first). Your project
already has specs? See [the reference](docs/reference.md#adding-specter-to-a-project-that-already-has-specs).

## What it does on every change

<p align="center"><img src="docs/assets/daily-loop.svg" alt="Every change, two ways: by hand (spec, plan, build, gates, review, PR) or through the factory (approved spec, specter-run, PR), each with a red-gate fix loop" width="100%"></p>

Say these to your agent. With the skill installed, `/spec-first …` (Claude Code) or `$spec-first …` (Codex) also works.

| Say | What happens |
|---|---|
| **"Spec this: <change>"** | requirements → design → tasks with traceable `[REQ-…]` IDs, lint, then it waits for your approval |
| **"Next task on <feature>"** | One task, the project's gate, tick the box |
| **"Sync specs, <feature> landed"** | Marks it done, folds the change into the as-built `domains/` docs, updates traceability and drift |
| **"Refresh the specs"** | Re-reads the latest code and logs new drift |

To review a spec as a page instead of markdown, run `python3 .specs/kit/scripts/spec_view.py <feature>`: it writes one local page per feature (no AI) with what changes, each open decision as option cards to pick, the task graph and the requirements, in the one specter look. Your picks come back as one block to paste to the agent.

Small changes (one file, no contract change) skip the spec and go straight to code. Each task runs as a
Planner → Builder → Inspector loop: one agent plans, one writes the code and its failing test first, and an
Inspector in a fresh context, on a different model (another model family before any `none` merge), checks it against the spec. Fix rounds are capped at two; then the task goes to the Build manager (today the orchestrator still stops it for a human, #369).

### The trust layer

Alongside the loop, four things run offline against your own profile, `.specs/steering/autonomy.md`. A **tier** is
a named group of paths (docs, domain code, build files…); each tier says how much human review its changes need:
`required` (a human approves), `spot` (a human looks after) or `none` (it may merge with no human):

1. **A risk label per change**: `tiers.py` gives each file the lowest tier whose glob matches, and the change its strictest file.
2. **A rule for when a human must look**: `ready.py` reads the PR text (gates, review, verification) and says `ready` or not. `none` also needs a small change (3 files and 50 lines by default, tests only added), a branch based on the trunk's latest commit, and a reviewer who marks it `complexity: trivial`. At the merge, `provenance.py` checks that the head is the one the PR body says was reviewed and gated (on `main`, next release): the body agrees with git, which catches drift, not a false claim.
3. **Autonomy earned from merged history**: `tiers.py --evidence` counts merged, reverted, escaped and human-caught changes per tier and says `eligible`, `hold` or `breach`. It edits nothing.
4. **Review sized for a human** (on `main`, next release): `sort_diff.py` sorts a change into hot, logic and mechanical files and writes a `### Where to look` block with line ranges; the PR text opens with a `### Behaviour` block saying what changes for a user. A big change gets skimmed where it is safe and read where it matters.

<p align="center"><img src="docs/overview/workflow.svg" alt="Spec-first workflow: GO, install, setup interview, then spec, implement, gates, review, human check, sync" width="100%"></p>

Real output from the acme-shop example, captured at 0.10.0 (the raw text sits beside each image; the recipe is in
[`docs/overview/`](docs/overview/README.md)):

<p align="center"><img src="docs/overview/screenshots/02-tiers-staged.png" alt="tiers.py labels a staged pom.xml change critical" width="80%"><br><a href="docs/overview/screenshots/02-tiers-staged.txt">raw text</a></p>
<p align="center"><img src="docs/overview/screenshots/05-ready.png" alt="ready.py reads a PR text and prints a readiness verdict" width="80%"><br><a href="docs/overview/screenshots/05-ready.txt">raw text</a></p>
<p align="center"><img src="docs/overview/screenshots/06-evidence.png" alt="tiers.py --evidence: routine eligible, domain breach, critical hold" width="80%"><br><a href="docs/overview/screenshots/06-evidence.txt">raw text</a></p>

## Where it is going

The goal is a code factory for any existing repository, driven by a goal and a spec. Humans set the goal, approve the spec and the rules, and decide only what the rules send them. Agents do the rest, and the checks above decide what merges. It gets there one stage at a time ([Kiro's five-stage ladder](docs/research/README.md)), and each stage is earned from evidence:

| Stage | Who coordinates | Status |
|---|---|---|
| 3: memory, scheduled chores, the spec loop | a human reads every change | shipped, 0.6 to 0.8 |
| 4: a pipeline; humans set goals and rules | the trust layer decides which changes need a human | built in 0.9, hardened in 0.10 to 0.12; review scaling on `main`; Human `none` stays off until it is verified live |
| 5: an orchestrator runs the agents from the goal and spec | the orchestrator; the Maintainer approves goals, specs and the final PR; escalations climb manager, Board, Maintainer (today the code still stops every halt for a human, #369) | slice 1 and the operating model (v150) on `main`; R1 shadow runs done; R2 passed 2026-12-02; R3 run 1 passed its safety bar 2026-12-03 |

The orchestrator earns each step on the eval set: dry run (R0), shadow runs in a sandbox (R1), real PRs on a sandbox repository with its own bot identity (R2), then real repositories (R3).

## Decisions

- Markdown and stdlib Python only: no service, no lock-in, nothing to pay for.
- Citations are checked by a lint, not by trust in the agent.
- Risk is read from paths and from the base commit, never from the change under review, so a change cannot rewrite its own rules.
- The kit stays orchestrator-free. The orchestrator lives beside it in [`orchestrator/`](orchestrator/README.md), is optional, and an agent never merges; a script merges task PRs at the bar into a story branch (today the orchestrator still merges nothing, #335).
- `human: none` is earned from merged history, per tier, and a human edits the profile to grant it. It covers only small changes a
  reviewer calls trivial.

The full list is in [the reference](docs/reference.md#decisions-names-deploy-impact-gates); the method in
[`PHILOSOPHY.md`](PHILOSOPHY.md).

## How it compares

| | [Spec Kit](https://github.com/github/spec-kit) | [OpenSpec](https://github.com/Fission-AI/OpenSpec) | [Kiro](https://kiro.dev) | **specter** |
|---|---|---|---|---|
| Form | CLI (`uv`, Python 3.11+) | CLI (npm, brew…) | IDE | Markdown + stdlib Python scripts, copied into `.specs/` |
| Starts from | A new feature idea | A change proposal | A prompt in the IDE | Your existing code: setup writes as-built docs first |
| Specter adds | | | | Lint-checked `path:line` citations, a Drift Register, `UNKNOWN` instead of guesses, risk labels and a readiness verdict, a pre-commit hook that warns when code changes without its spec |

Forms as read on 2026-11-25 ([notes](docs/research/2026-11-25-readme.md)). Pick Spec Kit or OpenSpec for a greenfield
project or a large community, Kiro if you want the IDE. Specter fits a system that already runs, where the docs have
drifted and you want the agent's claims checked.

## Supported agents

The installer wires the agents your project already uses (`.claude/`, `.codex/`, `.cursor/`, …) and nothing else.

| Agent | Rules | Skill | Status |
|---|---|---|---|
| Codex | `AGENTS.md` | `.agents/skills/spec-first/` · `$spec-first` | ✅ |
| Claude Code | `CLAUDE.md` block | `.claude/skills/spec-first/` · `/spec-first` + role sub-agents | ✅ |
| Cursor | `.cursor/rules/spec-first.mdc` + `AGENTS.md` | `.cursor/skills/spec-first/` | best-effort |
| Gemini CLI | `GEMINI.md` block | `.gemini/skills/spec-first/` | best-effort |
| GitHub Copilot | `.github/copilot-instructions.md` block | `.github/skills/spec-first/` | best-effort |
| Antigravity (`agy`) | `AGENTS.md` | `.agents/skills/spec-first/` | best-effort |
| Anything else | `AGENTS.md` | — | After install, paste "Follow `.specs/kit/playbooks/…`" |

## Limits: when not to use specter

- **`human: none` is built but off.** No repository runs it; it stays off until it is verified on a live host. Today
  every change still gets a human check. Each of eleven review rounds in [`docs/reviews/`](docs/reviews/) found a way
  to reach `none` without a human; those were fixed, and the reports are public (a new one goes to a private
  advisory first).
- **The GitLab recipe is an untested sketch**, and the GitHub one has not run live
  ([`kit/docs/review-loop.md`](kit/docs/review-loop.md)).
- **Stage 5 is not in the kit.** The kit has no orchestrator, queue, scheduler or merge bot. The orchestrator lives beside it in
  [`orchestrator/`](orchestrator/README.md), runs one task at a time in a sandbox, and no agent merges ([explainer](docs/overview/factory.html)).
- **The trust layer is not a security boundary.** It guards the profile (read at the base commit) and the evidence
  (read from merged history). It does not stop an agent with push rights, a repo that disables the hook, or tiers
  you set wrong.
- **Four of the six listed agents are best-effort** (table above). The installer wires them, but only Codex and
  Claude Code are checked.
- **Data:** specter sends nothing anywhere. Your agent reads your repo as it always does.

## Security

Report a bypass of the human check privately: see [`SECURITY.md`](SECURITY.md). The installer writes `.specs/kit/`, marker blocks in agent
files and, only with `--hook`, a pre-commit hook. `install.sh <project> --dry-run` lists every path first; `--uninstall` removes them.

## Docs

[`docs/reference.md`](docs/reference.md) has the spec tree, roles, every script, all `spec-kit.json` keys, the autonomy profile, upgrade and uninstall, and short answers (model choice, cost, silencing the hook). The company is in [`kit/roles/README.md`](kit/roles/README.md) (the roster, the cards, who decides what), its principles in [`kit/CHARTER.md`](kit/CHARTER.md) and its picture in [`kit/docs/org-chart.html`](kit/docs/org-chart.html). The method is in [`kit/docs/spec-driven.md`](kit/docs/spec-driven.md), the stages from triage to merge in [`kit/docs/pipeline.md`](kit/docs/pipeline.md), scheduled spec health in [`kit/docs/chores.md`](kit/docs/chores.md), running several agents at once in [`kit/playbooks/parallel.md`](kit/playbooks/parallel.md), every check and guardrail in [`docs/guardrails.md`](docs/guardrails.md), diagrams and the deck in [`docs/overview/`](docs/overview/README.md), dated research in [`docs/research/`](docs/research/README.md), changes in [`CHANGELOG.md`](CHANGELOG.md).

## Contributing

Issues and PRs are welcome. Every change passes the gates in [`AGENTS.md`](AGENTS.md#working-on-specter-itself): `sh tests/gates.sh` runs
them offline (`--docker` in a container), and `git config core.hooksPath .githooks` runs them before each push. Specter is built with
specter: its own specs are in [`.specs/`](.specs/).

## License and credits

[MIT](LICENSE). Inspired by [Kiro](https://kiro.dev)'s requirements → design → tasks triplet and steering files. The
rest came from running the method on a multi-service production system. Kiro is a trademark of its owner; specter is
independent, not affiliated with or endorsed by Amazon or the Kiro team, and uses no Kiro code, text or assets.
