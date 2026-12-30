<h1 align="center">specter</h1>

<p align="center"><b>Specs that don't go stale: a spec-first workflow for AI coding agents on code that already runs.</b></p>

<p align="center">
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <a href="CHANGELOG.md"><img alt="latest tag" src="https://img.shields.io/github/v/tag/natsaros7/specter"></a>
</p>

<p align="center">
  <a href="#try-it-in-2-minutes-no-install">Try it</a> ·
  <a href="#set-it-up-on-your-project">Set it up</a> ·
  <a href="#what-it-does-on-every-change">Every change</a> ·
  <a href="#the-factory-optional-beside-the-kit">Factory</a> ·
  <a href="#how-it-compares">Compare</a> ·
  <a href="#limits-when-not-to-use-specter">Limits</a> ·
  <a href="docs/reference.md">Reference</a>
</p>

AI agents write specs that sound right and cite code that doesn't exist. Specter makes them cite `path:line` for every
claim, and a stdlib Python lint fails the build when a citation names a missing file or line. Setup reads your code
first, writes as-built docs, and logs what doesn't match in a dated Drift Register. It works with the agent you already
use, lives in your repo as Markdown and Python scripts under `.specs/`, and sends nothing anywhere; your agent reads your repo as it always does.

<p align="center"><img src="docs/assets/lint-demo.svg" alt="The lint checks three citations an agent wrote: one is valid, one points past the end of the file, one names a file that doesn't exist. Exit code 1." width="100%"></p>
<p align="center"><i>The citation lint on three lines an agent wrote: one passes, two fail, exit code 1.</i></p>

## Try it in 2 minutes, no install

You need `git` and Python 3.8+. Nothing is installed and nothing leaves your machine.

```bash
git clone https://github.com/natsaros7/specter.git ~/tools/specter && cd ~/tools/specter
python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs                 # exit 0: structure and REQ traceability
python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs --cites         # exit 0: every citation resolves
python3 kit/scripts/spec_lint.py --specs examples/cite-demo/.specs --cites         # exit 1, on purpose: broken citations
python3 kit/scripts/spec_view.py --specs examples/acme-shop/.specs --all --out-dir /tmp/specs   # exit 0: one page per feature
python3 -m webbrowser file:///tmp/specs/ord-120-service-transaction-boundary.html  # any OS with a browser
```

[`examples/acme-shop/.specs/`](examples/acme-shop/.specs/README.md) is a full spec tree for a fictional shop with real
citations; [`examples/cite-demo/`](examples/cite-demo/) is a fixture whose citations break.

<p align="center"><img src="docs/assets/spec-page.png" alt="Two decisions on the spec page for a feature, each as option cards with the recommended and the picked option marked" width="80%"></p>
<p align="center"><i>Decisions on the page <code>spec_view.py</code> writes for specter's own v230 feature, with no AI involved.</i></p>

## Set it up on your project

Open your agent (Codex, Claude Code, Cursor, Copilot, Gemini CLI…) **in your project** and paste:

```text
Follow ~/tools/specter/GO.md for this project.
```

The agent looks at the project, says what it would set up, and asks before changing anything. It then asks a few
questions (`ok` accepts every default) and writes the specs. Commit `.specs/`; teammates get it with the repo and never
need specter itself.

<p align="center"><img src="docs/assets/go-flow.svg" alt="Paste one line; the agent finds the project, looks, proposes, installs on your yes, interviews you and writes the specs, then wraps up" width="100%"></p>

- Without AI: `~/tools/specter/install.sh ~/code/my-project` (add `--dry-run` to see every path first).
- Upgrade: run `install.sh` again on the project. Uninstall: `install.sh <project> --uninstall`.
- Your project already has specs? See [the reference](docs/reference.md#adding-specter-to-a-project-that-already-has-specs).
- Next: [`PHILOSOPHY.md`](PHILOSOPHY.md), sixteen short principles behind the kit. Kit only? Stop there: the table below is your daily reference.

## What it does on every change

<p align="center"><img src="docs/assets/daily-loop.svg" alt="Every change, two ways: by hand (spec, plan, build, gates, review, PR) or through the factory (approved spec, specter-run, PR), each with a red-gate fix loop" width="100%"></p>

Say these to your agent (or `/spec-first …` in Claude Code, `$spec-first …` in Codex):

| Say | What happens |
|---|---|
| **"Spec this: <change>"** | requirements → design → tasks with traceable `[REQ-…]` IDs, lint, then it waits for your approval |
| **"Next task on <feature>"** | One task, the project's gate, tick the box |
| **"Sync specs, <feature> landed"** | Marks it done, folds the change into the as-built `domains/` docs, updates traceability and drift |
| **"Refresh the specs"** | Re-reads the latest code and logs new drift |

To read a spec as a page instead of Markdown, run `python3 .specs/kit/scripts/spec_view.py <feature>`: what changes, each
open decision as option cards to pick, the task graph and the requirements. Your picks come back as one block to paste to
the agent.

Small changes (one file, no contract change) skip the spec and go straight to code. Each task runs as a Planner →
Builder → Inspector loop: one agent plans, one writes the code and its failing test first, and an Inspector in a fresh
context, on a different model, checks it against the spec. A red gate gets one fix round and a review blocker up to two;
then the task goes to a manager's seat: Build for a red gate, Inspection for a review blocker (see Where it is going).

### The trust layer

Four things run offline against your own profile, `.specs/steering/autonomy.md`. Each tier (a named group of paths) says
how much human review its changes need: `required`, `spot` or `none`. Details are in [`docs/guardrails.md`](docs/guardrails.md).

1. **A risk label per change** (`tiers.py`): the strictest tier among the files it touches.
2. **A rule for when a human must look** (`ready.py`): reads the PR text and says `ready` or not.
3. **A head check at the merge** (`provenance.py`): the head must be the one the PR body says was reviewed and gated.
4. **Review sized for a human** (`sort_diff.py`): hot, logic and mechanical files, with line ranges for where to look.

## The factory (optional, beside the kit)

<p align="center"><img src="docs/img/story-journey.svg" alt="The whole journey of a story: pick, the spec written and approved, each task run and merged at the bar, the story closed and merged to main by you, with the escalation exit" width="100%"></p>

The factory is a script, not an agent, and it is optional. From a picked card it writes the spec for your approval, builds each task in a container,
checks it and opens a PR into the story's branch. A script merges that PR at the bar, and you merge the story PR into `main`; STOP halts it.

Ten roles run it, and a problem climbs one rung at a time to the Maintainer. Start with [`docs/how-it-works.md`](docs/how-it-works.md), or the [explainer](docs/overview/factory.html) for the same story in pictures; look terms up in the [glossary](docs/glossary.md) and the roster in [`kit/roles/README.md`](kit/roles/README.md). The Inspector runs on Sonnet, and on Opus when a task's risk label asks for a deep review. `orchestrator/organize.py` carries a card you label `specter:pick` from spec PR to a filled draft story PR, one step per call; an agent, or the driver `line.py`, restarts it at each wait point, and you merge the story PR. `orchestrator/specter_run.py serve` opens the [control room](orchestrator/README.md#control-room-serve), a local page that follows one task through the factory, live or replayed. To run it on your own repository, follow [`docs/run-the-factory.md`](docs/run-the-factory.md).

## Where it is going

The goal is a code factory for any existing repository, driven by a goal and a spec: humans set the goal, approve the spec and the rules, and decide only what the rules send them. It gets there one stage at a time ([Kiro's five-stage ladder](docs/research/README.md)), each earned from evidence:

| Stage | Who coordinates | Status |
|---|---|---|
| 3: memory, scheduled chores, the spec loop | a human reads every change | shipped, 0.6 to 0.8 |
| 4: a pipeline; humans set goals and rules | the trust layer decides which changes need a human | shipped, 0.9 to 0.15; Human `none` stays off until it is verified live |
| 5: an orchestrator runs the agents from the goal and spec | the orchestrator; the Maintainer approves goals, specs and the final PR; manager seats answer halts on platform runs in the container runtime; the organizer carries a picked card to a story PR | slice 1 and the operating model in 0.13, the organizer in 0.14, the lean factory on a real repository in 0.15 (on url-shortener it carried a first whole card from spec to a merged story PR on 2026-12-22, three tasks with no fix round), a control room that follows one task in 0.16, the factory on more repositories in 0.17 (any default branch, a Linux host, offline gate caches), the seats and parallel builders in 0.18.0 (the Board in the factory, the final step without a session, limits for an unattended host); a code story the maintainer grades is the 1.0 test |

The orchestrator earns each step on the eval set: dry run (R0), sandbox shadow runs (R1), real PRs on a sandbox repository (R2), real repositories (R3). The [roadmap](docs/roadmap.md) has what shipped, what comes next and the vision.

## Decisions

- Markdown and stdlib Python only: no service, no lock-in, nothing to pay for.
- Risk is read from paths and from the base commit, never from the change under review, so a change cannot rewrite its own rules.
- The kit stays orchestrator-free. The orchestrator lives beside it in [`orchestrator/`](orchestrator/README.md) and is optional. An agent never merges; a script merges task PRs at the bar into a story branch.
- `human: none` is earned from merged history, per tier, and a human edits the profile to grant it. It covers only small changes a reviewer calls trivial.

The full list is in [the reference](docs/reference.md#decisions-names-deploy-impact-gates), the method in [`PHILOSOPHY.md`](PHILOSOPHY.md).

## How it compares

| | [Spec Kit](https://github.com/github/spec-kit) | [OpenSpec](https://github.com/Fission-AI/OpenSpec) | [Kiro](https://kiro.dev) | **specter** |
|---|---|---|---|---|
| Form | CLI (`uv`, Python 3.11+) | CLI (npm, brew…) | IDE | Markdown + stdlib Python scripts, copied into `.specs/` |
| Starts from | A feature, a bug fix or an idea, with a how-to for existing projects | A change proposal | A prompt in the IDE | Your existing code: setup writes as-built docs first |
| Specter adds | | | | Lint-checked `path:line` citations, a Drift Register, `UNKNOWN` instead of guesses, risk labels and a readiness verdict, a pre-commit hook that warns when code changes without its spec |

Forms as read on 2026-12-11 (Spec Kit; the others [2026-11-25](docs/research/2026-11-25-readme.md)). Pick Spec Kit or OpenSpec for a CLI
or a large community, Kiro if you want the IDE. Specter fits a system that already runs, where the docs have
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
| Anything else | `AGENTS.md` | none | After install, paste "Follow `.specs/kit/playbooks/…`" |

## Limits: when not to use specter

- **`human: none` is built but off.** No repository runs it; it stays off until it is verified on a live host. Today
  every change still gets a human check. Each of eleven review rounds in [`docs/reviews/`](docs/reviews/) found a way
  to reach `none` without a human; those were fixed, and the reports are public (a new one goes to a private
  advisory first).
- **The GitLab recipe is an untested sketch**, and the GitHub one has not run live
  ([`kit/docs/review-loop.md`](kit/docs/review-loop.md)).
- **The factory is not in the kit.** The kit has no orchestrator, queue or scheduler. Only two things run without you:
  the pre-commit spec-sync hook, which a fresh install in a git repo adds (adopting an existing project skips it unless you
  pass `--hook`), and the auto-merge workflow, if you copy its template; `merge_bar.py` runs when the driver calls it. The orchestrator lives in
  [`orchestrator/`](orchestrator/README.md), runs one task at a time in a sandbox by default (up to three of a story at once when configured, each on its own copy), and on a real repository it has carried one whole card to a merged story PR so far ([explainer](docs/overview/factory.html)).
- **The trust layer is not a security boundary.** It guards the profile (read at the base commit) and the evidence
  (read from merged history). It does not stop an agent with push rights, a repo that disables the hook, or tiers
  you set wrong.
- **Four of the six listed agents are best-effort** (table above). The installer wires them, but only Codex and
  Claude Code are checked.

## Security

Report a bypass of the human check privately: see [`SECURITY.md`](SECURITY.md). The installer writes `.specs/kit/`, marker blocks in agent
files and a pre-commit hook (a fresh install in a git repo; adopting adds it only with `--hook`). `install.sh <project> --dry-run` lists every path first; `--uninstall` removes them.

## Docs

Read in this order (kit only? stop after step 3):
1. This README: [Try it](#try-it-in-2-minutes-no-install), then [Set it up](#set-it-up-on-your-project).
2. [`GO.md`](GO.md): your agent follows it and you answer its questions.
3. [`PHILOSOPHY.md`](PHILOSOPHY.md): why the method is shaped this way.
4. [How it works](docs/how-it-works.md): the optional factory, a story, a task run, where you act; the [explainer](docs/overview/factory.html) tells it in pictures.
5. [Run the factory](docs/run-the-factory.md) on your own repository, and watch a task in [the control room](orchestrator/README.md#control-room-serve), live or replayed.
6. The [roadmap](docs/roadmap.md), then [the overview](docs/overview/README.md): where it is going, the deck, and how to demo it.

Look things up as you go: the [glossary](docs/glossary.md) (each term in one line); the [roster](kit/roles/README.md), [`kit/CHARTER.md`](kit/CHARTER.md) and the [org chart](kit/docs/org-chart.html); the [reference](docs/reference.md) (the spec tree, every script and key, upgrade and uninstall); the [guardrails](docs/guardrails.md) (every check) and the [lifecycle](docs/lifecycle.md) (every step of a task); [`spec-driven.md`](kit/docs/spec-driven.md), [`chores.md`](kit/docs/chores.md) and [`parallel.md`](kit/playbooks/parallel.md) (the method, spec health, several agents at once); [research](docs/research/README.md) and the [CHANGELOG](CHANGELOG.md).

## Contributing

Issues and PRs are welcome. Every change passes the gates in [`AGENTS.md`](AGENTS.md#working-on-specter-itself): `sh tests/gates.sh` runs
them offline (`--docker` in a container), and `git config core.hooksPath .githooks` runs them before each push. Specter is built with
specter: its own specs are in [`.specs/`](.specs/).

## License and credits

[MIT](LICENSE). Inspired by [Kiro](https://kiro.dev)'s requirements → design → tasks triplet and steering files. The
rest came from running the method on a multi-service production system. Kiro is a trademark of its owner; specter is
independent, not affiliated with or endorsed by Amazon or the Kiro team, and uses no Kiro code, text or assets.
