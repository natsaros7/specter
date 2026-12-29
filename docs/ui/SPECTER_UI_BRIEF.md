# specter UI brief

**Superseded.** This brief is a snapshot of 2026-11-30 and is kept as history. The board has since been redrawn twice (v240,
then v380: the control room's floor and trace), and the quest map is retired. The current board is in
[`orchestrator/README.md`](../../orchestrator/README.md#factory-board).

Facts about what specter records, does and allows today, for a UI designer. No UI suggestions. State as of `main` at `43e509b`
(2026-11-30). **Read sections 0, 7 and 7.3 first.**

Marks: **exists**, **partial**, **does not exist**. Sources are `path#symbol`, relative to the repo root. `~/.specter-run/` is on
the operator's machine, outside any repo.

## 0. The 60-second picture

- **Kit** (`kit/`): markdown rules plus stdlib Python scripts, copied into a project's `.specs/kit/` by `install.sh`. **Orchestrator**
  (`orchestrator/`, Gates & tools): a Python CLI that runs one spec task through three LLM agents. It is not installed into projects
  (`orchestrator/README.md`).
- **Roster** (the approved operating model, #343, `kit/roles/README.md`): Planner deep, Builder light (deep for trust-layer tasks),
  Inspector standard (deep on the trust layer),
  Gates & tools script. Code uses the role ids `planner`/`builder`/`inspector`
  (old keys warn); the shipped configs run the Builder on Haiku and the Inspector on Sonnet (Opus when the label asks for deep).
- **Planned, not built** (v150): task PRs merge into the story's integration branch at the bar (a script) and the maintainer
  reviews and merges one final story PR; a stuck task goes to the Build manager first (ladder: manager, board, maintainer).
- One run = one task of one feature, in a local sandbox clone, on one machine. It ends in a branch pushed to a local bare repo,
  never a GitHub PR (`orchestrator/task.py#TaskRun.push`).
- The orchestrator records append-only JSONL plus files under `~/.specter-run/`. There is no database, server, API, auth or
  multi-user model. Since 0.15.0 one local server exists: `specter_run.py serve` serves the board on `127.0.0.1` for one
  operator, with a per-start token on its one write, the STOP file (`orchestrator/board_live.py`; orchestrator README,
  "Control room").
- Two local HTML pages existed at this snapshot: the **factory board** (renderer in the repo) and the **quest map** (outside the
  repo). Section 7. The quest map has since been retired for a local status page, also outside the repo (2026-12-14),
  and the board has been redrawn twice (section 7.1), so some board symbols cited here are gone.
- Issue #210 describes a future team service: label and /command triggers, per-task sandboxes, a state store, `.specter/`
  overrides, team budgets, dashboards. **None of it exists.**

## 1. Entities and fields

Orchestrator entities (one run = one task):

- **Run** **exists**: `run_id` = `YYYYMMDDTHHMMSS-<pid>` (UTC), one journal `~/.specter-run/journal/<run_id>.jsonl`
  (`specter_run.py#main`). Board model (`board_model.py#build_run`):
  - identity: `id: str`, `feature: str|"?"`, `n: int|"?"`
  - status: `outcome: "running"|"PR pushed"|"escalated"|"stopped"|"stale"|"unreadable"`, `live: bool`
  - time and effort: `start: epoch|None`, `wall: float s`, `rounds: int`, `dispatches: int`, `cost: float USD`, `costs: [(epoch, usd)]`
  - content: `steps: [Step]`, `work: str|None`, `models: {role: model id}`; end: `reason`, `category`, `action`: `str|None`
- **Step** ("stage") **exists**, derived at render time, not stored (`board_model.py#_step`):
  - `kind: "preflight"|"passlist"|"build"|"fix"|"verify"|"gates"|"review"|"pr"|"escalated"|"stopped"`, `label: str`
  - `role: "planner"|"generator"|"reviewer"|None` (None = Gates & tools, the scripted line), `round: int|None`, `state: "live"|"ok"|"bad"|"todo"`, `note: str`
  - `start`, `seconds`, `cost`, `tokens`, `rc` (numbers or None), `gates: [(name, "ok"|"bad"|"todo")]|None`, `events`, `paths`
- **Iteration** (fix round) **exists**: `round: int` 0 to 2 (0 Builder, 1 Builder fix, 2 Planner fix, reached by review blockers only); red gates and review
  blockers spend the same counter (`task.py#ROUNDS`).
- **Dispatch** (one agent run) **exists**: roles `planner`/`generator`/`reviewer`, shown as Planner/Builder/Inspector, Gates & tools = the
  orchestrator (`board_view.py#AGENT`); files `passlist`, `generator-N`, `planner-fix-N`, `review-N` (`core.py#run_role`).
- **Review** **exists**: `reports/review-N.md`, one table `| Severity | Location | Evidence | Trigger | Consequence | Fix |`,
  severity `blocker|advisory`, `- complexity: trivial|non-trivial` (`task.py#parse_review`).
- **Risk tier** **exists** (`tier` event, `tiers.py#label`): `tier: str`, `reviewer: "standard"|"deep"`,
  `human: "none"|"spot"|"required"`, `set_by: {file, glob}`, `counts`, `guardrails`, `reasons: [str]`, `profile_commit`, `labels_only: false`.
- **PR text** **exists** as a file, not a GitHub PR: `~/.specter-run/runs/<run_id>/pr.md` with `### Behaviour`, `### Where to look`,
  `### Gates`, `### Risk tier`, `### Review`, then ready.py's `### Readiness` (`task.py#TaskRun.pr`). The kit also defines
  `### Verification`; the orchestrator does not write it ([`docs/how-it-works.md`](../how-it-works.md)).
- **Escalation** **exists**: `escalated` event and `~/.specter-run/work/<run_id>/escalation.md` with `## What happened`, `## Do this`,
  `## Evidence`, `## Proposed fix (...)`, `## Paths`, `## Gate outputs` (`task.py#run_task`, `escalation.py`).
- **Runner config** **exists**, one per operator: `~/.specter-run/config.json` (section 4).
- **Repo** **partial**: the `--sandbox <dir>` clone plus `<sandbox>.git`; no repo name or URL is journaled (`task.py#TaskRun.setup`).
- **Budget** **does not exist**: cost is recorded, never capped. **User, team, CODEOWNER** **do not exist**: no run records who
  started it (`task.py#run_setup`).

Spec and kit entities (per repo):

- **Feature** **exists**: `.specs/features/<kebab-name>/` (`requirements.md`, `design.md`, `tasks.md`, `done-<n>.md` = the pass list of task n);
  `Status:` `Proposed|In progress|Blocked|Done|Dropped` plus optional date (`spec_lint.py#STATES`).
- **Task** **exists**: a checkbox line in `tasks.md`: `n: int`, `ticked: bool`, text, optional `after: <n>[, <n>]`; an unticked
  `DECISION` blocks the run; `Touches:` in `design.md` (`core.py#task_items`, `#ready_tasks`, `#touches`).
- **Gate** **exists**: a row of the `Gates` table in `.specs/steering/spec-rules.md`; result `- <label>: pass (<last line>)|FAIL (exit N)|not run`,
  `commit: <sha>[+dirty]`, `verdict: ready (N passed)|not ready (...)` (`kit/scripts/gates.py`).
- **Rule set** **exists**: `.specs/kit/`, `.specs/steering/*.md`, `.specs/spec-kit.json` (section 4).
- **Eval** **partial**: hand-written markdown tables in `docs/evals/` (golden goals E1 to E5).

Copies of GitHub data:

- **Queue item** **exists**, read-only (`~/.specter-run/queue.json`, `board_queue.py#_item_of`): `number: int|None`, `title` (≤300),
  `url`, `status`, `milestone`, `prs: [str]` (≤10).
- **Open PR** **exists**, from a delivered run's journal at a human tier, or refreshed by `board --refresh-prs` (`~/.specter-run/prs.json`, `board_prs.py#waiting`): `number`, `title`, `url`, `author`, `why`, its list's age.
- **Issue status** **exists** (`kit/scripts/track.py#STATUSES`): `backlog|progress|review|waiting|blocked|done`; labels
  `status: in progress|in review|waiting on maintainer|blocked`.

### 1.1 Journal events

Every event has `ts: str` (UTC `YYYY-MM-DDTHH:MM:SSZ`, 1 s resolution) and `event: str` (`core.py#Journal.write`). Checked against
19 real journals and the code.

| Event | Fields | Source |
|---|---|---|
| `run_setup` (first) | `runtime: "host"\|"container"`, `runners: {role: {model, cmd: [str], env_pass: [str]}}` (secrets redacted), `box_image`, `gate_image: str\|null`, `config` (path), `config_sha256`, `specter: str\|null` (commit, `-dirty`) | `task.py#run_setup` |
| `task_start` | `feature: str`, `n: int`, `base: str` (sha), `work: str` (path) | `task.py#TaskRun.setup` |
| `preflight` | `cmd: [str]`, `rc: int`, `output: str` | `task.py#TaskRun.preflight` |
| `dispatch` / `dispatched` / `dispatch_failed` | `role`; `pid: int`, `pgid: int\|null`, `timeout_s: int` / `rc: int`, `seconds: float`, `timed_out: bool`, `report_exists: bool` / `reason: str` | `core.py#run_role` |
| `tools` | `role`, `dispatch`, `source: "stream-json"\|"json"\|"none"`, `counts: {tool: int}\|null`, `bash: [{cmd, ok: bool\|null, rc?, denied?, piped?}]`, `denials`, `stream_ok: bool` | `task.py#read_stdout` |
| `usage` | `role`; optional `input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens` (each only when reported as an int) and `total_cost_usd` (only a finite, non-negative number). The event is absent when nothing was reported | `task.py#read_stdout`, `#TaskRun.usage` |
| `trust_check` / `trust_check_error` | `files: int`, `guarded: [str]` / `error` | `task.py#TaskRun.trust_check` |
| `gate` / `gates_green` | `rc`, `round`, `output` (path to `gate-N.out`) / `round`, `base`, `head` | `task.py#TaskRun.gates` |
| `tier` / `review` | `rc`, `tier: dict` (section 1) / `round`, `blockers: int`, `advisories: int` | `task.py#TaskRun.tier`, `#TaskRun.review` |
| `commit`, `kit`, `masked`, `withheld` | `round`, `message`, `head` / `script`, `rc` / `file`, `lines`, `reason` | `task.py#TaskRun.commit`, `#TaskRun.kit`, `#TaskRun.screened` |
| `pr` / `pushed` | `path`, `ready_rc: int` / `branch` (`orch/<feature>/task-<n>`), `remote`, `head` | `task.py#TaskRun.pr`, `#TaskRun.push` |
| `escalated` / `stopped` | `reason`, `round`, + `category`, `action` (journals before #125 lack them) / `reason`, `round` | `task.py#run_task` |

## 2. State machines

### 2.1 Run — **exists**

```mermaid
stateDiagram-v2
    [*] --> running: run_setup
    running --> PR_pushed: pushed (exit 0)
    running --> escalated: escalated (exit 1)
    running --> stopped: STOP file (exit 3)
    running --> stale: no end event for 4 h (board only)
```

- Bad input (exit 2) or failed preconditions (exit 1: feature not `In progress`, unticked `DECISION`, task not ready, spec_lint fails)
  write no journal (`task.py#run_task`, `core.py#preconditions`).
- `escalated` comes from any `Halt(1, kind)` or an unhandled exception; `stopped` from `~/.specter-run/STOP` before a dispatch
  (`task.py#TaskRun.dispatch`); `stale` is `board_model.py#STALE_S`; `unreadable` is a journal the board cannot model.
- No `queued`, `paused`, `cancelled`, `retrying` or `resumed` state. A retry is a new, unlinked run (`escalation.py#AGAIN`).

### 2.2 Pipeline and step state — **exists**

Every step, check and exit of one task run: [`task-flow.html`](../overview/task-flow.html), drawn from [`lifecycle.md`](../lifecycle.md).

Who does each step, and what each failure does, is in the Actor, Role and On failure columns of [`lifecycle.md`](../lifecycle.md).

Step states: `todo` (projected) → `live` → `ok`|`bad` (`board_model.py#_step`, `#project`). On `escalated` or `stopped` the live step
turns `bad`; in a stale run it turns `bad` with the note "no closing event" (`board_model.py#_end`, `#build_run`). Caps: 3 rounds,
`max_dispatches` agent runs (default 7: pass list + 3 builds + 3 reviews); retries (network, pass-list citation, reformat) and manager
seats run outside it.

### 2.3 Escalation categories — **exists**

`escalation.py#KINDS` maps each `Halt` kind to a category and one fixed "Do this" action:

| Category (journal `category`) | Kinds |
|---|---|
| infra fault | `infra`, `docker`, `preflight` |
| gates red after the cap | `gates` (action becomes "edit the spec" when the last red gate is a spec check), `gate-limit` (timeout, output > 10 MB, export > 4 GB) |
| gates red the same way twice | `gates-repeat` (two red rounds in a row with the same failure, before the cap; v264) |
| review blockers | `review` |
| trust or security tripwire | `tripwire` (change outside the worktree, guarded path, symlink, nested repo, planted report), `guarded-task` (the task's own Touches name the guarded path: deliver it by hand) |
| AI-run budget spent | `budget-build` (build manager), `budget-review` (inspection manager): `max_dispatches` reached before that step |
| decision needed | `decision` (vague pass list, missing kit file, not ready, unsafe remote), `box-path` (a path the box never writes, `.github/workflows`: a human lands the file; maintainer rung, #830) |
| unexpected state | `unexpected`, `review-shape` |

### 2.4 Feature, task, PR, queue

| Thing | States | Status / notes | Source |
|---|---|---|---|
| Feature `Status:` | Proposed, In progress, Blocked, Done, Dropped | **partial**: humans edit it; no transition is enforced; runs need `In progress` | `spec_lint.py#STATES` |
| Task | blocked, ready, ticked | **partial**: the orchestrator never ticks a task (`tasks.md` is guarded from workers) | `core.py#ready_tasks`, `task.py#GUARD_EXTRA` |
| Risk tier human | `required`, `spot`, `none` | **exists**: strictest file wins; guarded paths take the last row; `none` reads `spot` unless Guardrails are declared, evidence is `eligible`, the change is under the size cap and edits no test line | `tiers.py#AUTONOMY` |
| Trust-layer verdicts | readiness `ready`/`not ready` (`--auto-merge`: exit 0 or `auto-merge: no (<why>)`); provenance PASS/fail; tier evidence `eligible`/`hold`/`breach` → a `demote:` line a human applies | **exists** | `ready.py`, `provenance.py`, `tiers.py --evidence` |
| GitHub PR | draft → ready_for_review → approved → auto-merged; approval dismissed on a new commit | **partial**: workflow template, "Not yet run live"; Human `none` is off for factory PRs | `kit/templates/github/specter-auto-merge.yml` |
| Project queue | five columns: In progress, In review, Waiting on Nikos, Blocked, Backlog; Done is shown only as a count | **exists**, display only; the orchestrator does not pick work from it | `board_queue.py#ORDER` |

## 3. Actions

Everything runs as the operator's OS user unless noted.

| Action | How | Status |
|---|---|---|
| Plan (list ready tasks) / start a run | `specter_run.py plan <feature>` / `specter_run.py task <feature> <n> --sandbox <dir>` | **exists** |
| Stop | create `~/.specter-run/STOP`: checked before each dispatch, the running agent finishes, exit 3; nothing deletes the file, so later runs stop too | **exists** |
| Kill | Ctrl-C / SIGTERM: kills the agent's process group or `docker kill`s its box | **exists** |
| Retry | rerun `task` from the sandbox's current base; no resume | **exists** |
| Handle an escalation (the maintainer) | read `escalation.md`, fix in the sandbox, commit, rerun | **exists** |
| Board | `specter_run.py board [--open] [--demo] [--refresh-queue]` | **exists** |
| Move an issue (anyone with `gh` write) | `track.py ISSUE STATUS` / `--audit` | **exists** |
| Merge (the maintainer) | human approval, `provenance.py`, then `gh pr merge --match-head-commit <sha>` | **exists** |
| Auto-approve a `none` PR (approver App) | workflow runs `ready.py --auto-merge`; same-repo PRs by OWNER/MEMBER/COLLABORATOR only | **partial** |
| Edit rules, tiers, Gates (the maintainer) | PR to `.specs/steering/*`, `.specs/kit/*`, `spec-kit.json`; always the human-required tier | **exists** |
| Install / upgrade / uninstall | `install.sh <target> [--dry-run\|--fresh\|--hook\|--uninstall]` | **exists** |
| Trigger by label or `/command`; pause, resume, reprioritise, cancel from a UI | | **does not exist** (#210) |

Sources: `specter_run.py#main`, `core.py#stop_requested`, `#run_role`; `escalation.py#AGAIN`; `docs/how-it-works.md`; `tiers.py#GUARDED`.
The orchestrator has no authorization. "Agents cannot approve or merge" is a declared Guardrail the platform enforces, not specter
code (`kit/templates/steering/autonomy.md` § Guardrails).

## 4. Limits and config

| Location | Scope | Holds | Status |
|---|---|---|---|
| `~/.specter-run/config.json` | one operator, all repos, unversioned | runners, `runtime`, `timeout_s`, `max_dispatches`, box sizing, `preflight`, `queue` | **exists** |
| `<repo>/.specs/spec-kit.json` | one repo, versioned | globs, `spec_sync`, `spec_threshold_loc`, `merged_ref`, `drift_max_age_days`, ... | **exists** |
| `<repo>/.specs/steering/autonomy.md`, `spec-rules.md` | one repo, versioned | Tiers, Guardrails, Evidence, Tests, Chores tables; the Gates table | **exists** |
| `<repo>/.specs/kit/` | one repo, a copy of `kit/` | rules, roles, playbooks, scripts | **exists** |
| Shared rules repo + `<repo>/.specter/` overrides | team | | **does not exist** (#210) |

| Limit | Value | Set in |
|---|---|---|
| Agent runs per task | 7 (1 to 7) | config `max_dispatches` |
| Timeout per dispatch and per gate run | 2700 s (60 to 14400); box ends itself at `timeout_s + 30`; SIGTERM grace 10 s | config `timeout_s`; `core.py#box_cmd` |
| Fix rounds | 2; `ready.py` refuses `rounds` > 2 | `task.py#ROUNDS` |
| Inspector model ≠ Builder model | enforced | config |
| Box | `4g`, 2 CPUs, 1024 pids, open egress | config `box_memory`, `box_cpus`; `#box_cmd` |
| Fix prompt | last gate output's last 64 000 bytes; planner diff cut at 200 000 bytes | `task.py#GATE_OUT_MAX`, `#DIFF_MAX` |
| `none` tier size cap | 3 files, 50 lines, 4000 bytes | `autonomy.md` Evidence columns |
| Board | newest 50 journals; stale after 4 h | `board_model.py#MAX_RUNS`, `#STALE_S` |
| Locks | none: parallel runs are separate processes; only the auto-merge workflow serialises per PR | `specter-auto-merge.yml` |
| Per-repo lock, queue, token cap, team budget | | **does not exist** (#210) |

## 5. Data recorded vs not

**Recorded (exists):** the event log per run (1.1); tokens and cost per dispatch when the CLI reports them, the run total, and "today"
across shown runs (`board_model.py#summarize`); exact agent `seconds`, other durations from `ts` deltas at 1 s (**partial**); models,
runtime, config hash and specter commit (`run_setup`); agent tool calls and Bash commands (`tools`, evidence only); prompts, reports,
stdout/stderr and gate outputs in `runs/<id>/dispatch/`, never pruned (`task.py#TaskRun.keep`); gate rows per gate; tier and
readiness; escalation category and action. Review finding text is in `review-N.md` only; the journal has counts (**partial**).

**Not recorded (does not exist):** who started a run; repo name or URL; GitHub PR URL, state and merged/rejected/abandoned outcome
(`prs.json` lists only open PRs that wait for a human, refreshed by command); retry lineage; live agent output on the board; budgets or spend
alerts; machine-readable eval results.

## 6. Roles

| Request's role | Today | Reads today |
|---|---|---|
| Task author | **partial**: the maintainer writes and approves specs; a planner agent may draft | `.specs/features/*`, `plan` output, `report.html` |
| Reviewer / CODEOWNER | **partial**: the Inspector reviews every task; the maintainer approves `required` and `spot` PRs; `CODEOWNERS` is only a guarded path | `pr.md` |
| Rules owner | **partial**: the maintainer; rule files are guarded, so every edit is human-tier | `autonomy.md`, `spec-rules.md`, `demote:` lines |
| Team lead | **does not exist** | |
| Operator: the maintainer, or the session acting as organizer (a Claude session that dispatches agents, by convention in `AGENTS.md`) | **exists** | both pages, `escalation.md`, issues |

Non-human actors: Planner, Builder, Inspector (separate headless `claude -p` runs that read only their prompt and `kit/roles/` brief)
and Gates & tools (deterministic Python). Two GitHub Apps are **partial**: the factory App (may write `orch/*` branches and open PRs,
cannot approve or merge; no orchestrator code uses it yet) and the approver App for the `none`-tier
auto-merge test (`tests/live/github/README.md`).

## 7. Existing surfaces

| Surface | Status | Stack |
|---|---|---|
| Factory board `~/.specter-run/board.html` | **exists**; renderer in the repo, tested by G6 (`o8`) | Python string templates, one self-contained page, no framework or build, inline CSS, two hashed inline scripts under a CSP (`default-src 'none'`), meta refresh, works without JS (`orchestrator/board_view.py#render`) |
| Quest map `~/.specter-run/quest-map.html` | **existed** at this snapshot, since retired; outside the repo, untested | Python string template, inline CSS and one script, no CSP, meta refresh, embedded woff2 font (`~/.specter-run/questmap.py#TEMPLATE`) |
| Spec report `report.html` | **exists** per project | Python, self-contained (`kit/scripts/spec_report.py`) |
| Overview explainer, deck | **exists** | static HTML + `factory.css` (`docs/overview/factory.html`); hand-built HTML deck (`docs/overview/deck/specter-overview.html`) and its PDF |
| React / Next / component library | **does not exist** | |

### 7.1 Factory board

Since this snapshot the board was redrawn twice: in the one specter look (v240, 0.14.0), then to follow one task
through the factory, the floor and the trace (v380, on main 2026-12-23). The facts below are the
2026-11-30 board, and some of their symbols are gone. The current board: `orchestrator/README.md`, Factory board.

| Fact | Value | Source |
|---|---|---|
| Purpose | which run is live, where it is in the pipeline, what it cost, what waits on the operator | `orchestrator/README.md` § Factory board |
| Data | the newest 50 journals, each escalated run's `escalation.md`, `gate-N.out`, `run_setup` models; optional `prs.json`, `queue.json`. No network except `--refresh-queue` and `--refresh-prs` | `board_model.py#collect`, `board_queue.py#refresh`, `board_prs.py#refresh` |
| Rebuilt | on `task_start`, `dispatch`, `dispatched`, `dispatch_failed`, `gate`, `review`, `pr` and the end events; reloads every 5 s while a run is live, 15 s idle | `core.py#RENDER_ON`, `board_view.py#render` |
| Layout | after the GitHub Actions run page. Top bar: Live/Idle and a "Waiting on you" count. Left rail: Project board link, then Runs (live first) with "Today: N · $X". Main: the run header (feature, status pill, task, run id, elapsed, total cost) and the Pipeline graph, one row per fix round. A side panel per step, and an annotation box for an escalation | `board_view.py#topbar`, `#rail_item`, `#run_section`, `#graph` |
| Views (URL hash) | `#run-<run_id>`, `#d-<run_id>-<i>` (step panel), `#waiting`, `#queue` | `board_view.py#dom_id`, `#SCRIPT` |
| States drawn | runs: Running, PR pushed, Escalated, Stopped, Stale, Unreadable; steps: live (pulsing ring), ok, bad, todo (dashed) | `board_view.py#STATUS` |
| Screenshots | from `board --demo` (synthetic runs, so no local paths show) | `orchestrator/board.py#demo` |

The board's screenshots were removed on 2026-12-24: this board is retired (see the note above).

Tokens (`board_view.py#CSS`); light/dark from `prefers-color-scheme` only:

| Token | Light | Dark | Token | Light | Dark |
|---|---|---|---|---|---|
| `--canvas` | `#fff` | `#0d1117` | `--ok` | `#1a7f37` | `#3fb950` |
| `--subtle` | `#f6f8fa` | `#151b23` | `--bad` | `#d1242f` | `#f85149` |
| `--inset` | `#eff2f5` | `#010409` | `--live` | `#bf8700` | `#d29922` |
| `--line` | `#d1d9e0` | `#3d444d` | `--live-text` | `#9a6700` | `#d29922` |
| `--line-muted` | `#d8dee4` | `#2f353d` | `--skip` | `#818b98` | `#9198a1` |
| `--fg` | `#1f2328` | `#f0f6fc` | `--sel` | `#818b9826` | `#656c7633` |
| `--muted` | `#59636e` | `#9198a1` | `--focus` | `#0969da` | `#4493f8` |

Fonts: `--sans` system stack and `--mono`; sizes 11, 12, 13, 14, 16, 20 px. Radius 6 px. Graph node 132 × 52 px, gaps 20 / 40 px.
One breakpoint at 720 px (the graph becomes a list). `prefers-reduced-motion` stops the pulse. Inline SVG icons: `ok`, `bad`, `live`,
`todo`, `skip`, `loop`, `x` (`board_view.py#ICONS`).

### 7.2 Quest map

Purpose: where the project stands against its goal (the plan's ladder, the current game's tasks, parked side quests, factory runs in
short). `~/.specter-run/questmap.py` (stdlib Python) calls `gh` at rebuild time; the session acting as organizer rebuilds it at every PR landing and
the page reloads every 60 s. Hardcoded: `PLAN = 76`, `GAME` (label `v110`, issue 110, `cut: 14`, `cut_on: 2026-11-30`, task short
names), `HIS` (the tasks the maintainer merges), `NEXT_WORLD` (a summary of #210), the "found today" date. `localStorage`
`specter-quest-states` marks a task whose state changed in the last hour (`questmap.py#GAME`, `#HIS`, `#TEMPLATE`).

Visual direction: a night-sky star atlas. The #76 ladder is a hand-inked constellation (two pen passes per stroke); a ghost marks the
current star, which pulses gold; #210 sits on the horizon as "the next world". Indigo night palette (green done, blue in review,
gold now), a pale day-chart light mode, a handwriting face (Architects Daughter, embedded) and a serif display face
(`questmap.py#ink_line`, `#chart`).

| Data source | Fields read | Symbol |
|---|---|---|
| #76 body | `Goal:` line; `\| Rung \| State \|` rows → `{name, state}` (`done`/`passed`/`mostly done` → done, `now` → now, else todo) | `#plan`, `#kind` |
| `v110` issues and `feat/v110-tN-*` PRs | issue `number`, `title`, `state`, labels `status: in progress`/`in review`; PR `number`, `state`, `url` | `#game` |
| Other open issues | `number`, `title`, labels `bug`/`retro`, `createdAt`; excludes #76, #110, `v110` | `#side` |
| Journals | per run: `id`, task and `ts` from `task_start`, the last event | `#factory` |

Task state: merged (issue closed or PR merged), in review, building (in-progress label or open PR), to do (`#tstate`).

| View | Answers | Symbol |
|---|---|---|
| `#map` | goal and why; the ladder with the current level; the next world; panels for the current level, the factory and side quests | `#levels`, `#level_panel` |
| `#lvl-N`, `#lvl-next` | one level's panel (`next` = #210) | `#chart` |
| `#game` (`#t<N>`) | #110 tasks 1 to 14: state, issue and PR links, who merges (maintainer for `HIS`, else the session acting as organizer), counts; tasks 15 to 23 dimmed as deferred, per D3 in `.specs/features/v110-quality/requirements.md` § Decisions | `#meter`, `#task_rows` |
| `#side` | "Found on the way" (open `bug` issues since 2026-11-30) vs "The camp" (the rest); #210 excluded | `#page` |
| Factory panel | run counts (total, pushed, escalated, other), one mark per run, the last run, a link to `board.html` | `#page` |

The quest map's screenshots were removed on 2026-12-24: the page is retired.

Tokens (`questmap.py#TEMPLATE`); dark is the default; light from `prefers-color-scheme: light` or `:root[data-theme="light"]`:

| Token | Dark | Light | Token | Dark | Light |
|---|---|---|---|---|---|
| `--sky` | `#0e1430` | `#eef2fb` | `--done` | `#7fdcae` | `#157a55` |
| `--sky-2` | `#141b3c` | `#fbfcff` | `--review` | `#93b6ff` | `#2a55c4` |
| `--sky-3` | `#1b2450` | `#e2e8f7` | `--now`, `--build`, `--trust` | `#ffc75e` | `#9a5800` |
| `--line` | `#2b3767` | `#c9d1ea` | `--todo`, `--faint` | `#8892bd` | `#5d6795` |
| `--ink` | `#e8ebf8` | `#161e48` | `--ghost` | `#e6f2ff` | `#6a7fc4` |
| `--muted`, `--move` | `#aab2d4` | `#454f80` | `--glow` | `#bcd6ff` | `#7d95d8` (`#b9c6ee` via `data-theme`) |
| `--dim` | `#56608c` | `#a2abcb` | `--focus` | `#ffc75e` | `#2a55c4` |
| `--bad` | `#ff9a8a` | `#b3392b` | `--sel` | `#ffc75e55` | `#2a55c433` |

Fonts: `--serif` (`"Iowan Old Style", "Palatino Linotype", Palatino, Georgia`) for headings; `--hand` (embedded Architects Daughter,
then `"Bradley Hand"`, `"Segoe Print"`) for chart labels; `--sans` body at 16 px / 1.55; `--mono`; tabular numerals. Breakpoints 860 and
640 px (the constellation turns vertical). `prefers-reduced-motion` stops the halo and ghost.

### 7.3 Coherence gaps (facts)

| # | Gap | Fact |
|---|---|---|
| C1 | Palettes | board: GitHub-like neutrals, `--ok`/`--bad`/`--live` (green, red, amber); map: indigo sky, `--done`/`--review`/`--now` (mint, blue, gold). No token is shared by name and value |
| C2 | State words | board steps `live/ok/bad/todo`, runs Running/PR pushed/Escalated/Stopped/Stale; map tasks merged/in review/building/to do; queue columns (2.4); `track.py` backlog/progress/review/waiting/blocked/done |
| C3 | Type | board: system sans and mono only; map: serif display, a handwriting face, sans, mono |
| C4 | Theming | board: `prefers-color-scheme` only; map: dark by default, `data-theme` override |
| C5 | Data model | the board parses journals in `board_model.py`; the map re-parses them in `questmap.py#factory` (only `task_start` and the last event) and adds GitHub data the board lacks |
| C6 | Trust posture | the board escapes every value, keeps only http(s) links and sets a CSP; the map escapes text, no CSP |
| C7 | Home and tests | the board's renderer is in the repo, under G6; the map, its generator and its font live in `~/.specter-run/`, untested |
| C8 | Refresh | board: on step events, reload 5 s / 15 s; map: rebuilt at each PR landing, reload 60 s |
| C9 | Two queues | board: Project columns from `queue.json`; map: issues by label from live `gh`. They can disagree |
| C10 | More palettes | `spec_report.py` and `docs/overview/factory.css` (`--accent:#bf4520`) each have their own |

## 8. Open questions and gaps not stated above

1. The board leaves off runs past the newest 50, including an older escalation still waiting and today's totals beyond 50
   (`board_model.py#MAX_RUNS`).
2. The board footer says models come from the current `config.json`, but runs now read them from `run_setup` (`board_view.py#render`).
3. Which of #210's pieces come first is open: its rollout order is a parked idea, not a plan.

Already stated above: run-to-PR outcome cannot be joined (0, 5); no identity or team model (3, 6); cost is never limited (4, 5);
hardcoded names (2.4, 7.2); the two surfaces' coherence gaps (7.3).
