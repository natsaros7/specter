# specter UI brief

Facts about what specter records, does and allows today, for a UI designer. It makes no UI suggestions. State as of `main` at
`701a3ba` (2026-11-30).

Every item is marked **exists**, **partial** or **does not exist**. Sources are `path#symbol` or a path, relative to the repo root.
Paths under `~/.specter-run/` are on the operator's machine, outside any repo.

## 0. The 60-second picture

- specter is two things. The **kit** (`kit/`) is markdown rules plus stdlib Python scripts, copied into a project's `.specs/kit/`
  by `install.sh`. The **orchestrator** (`orchestrator/`, Gates & tools) is a Python CLI that runs one spec task through three LLM
  agents. It is not installed into projects (`orchestrator/README.md`).
- **Roster** (the approved operating model, #343, `kit/roles/README.md`): Planner deep, Builder light (deep for trust-layer tasks),
  Inspector standard (deep on the trust layer),
  Gates & tools script. Code uses the role ids `planner`/`builder`/`inspector`
  (old keys warn); the shipped configs run the Builder on Haiku, and until the runner split the Inspector on Opus.
- **Planned, not built** (v150): task PRs merge into the story's integration branch at the bar (a script) and the maintainer
  reviews and merges one final story PR; a stuck task goes to the Build manager first (ladder: manager, board, maintainer).
- One orchestrator run means one task of one feature, in a local sandbox clone, on one machine. Its result is a pushed branch in a
  local bare repo, never a GitHub PR (`orchestrator/task.py#TaskRun.push`).
- Everything the orchestrator records is append-only JSONL plus files under `~/.specter-run/`. There is no database, server, API,
  auth or multi-user model.
- Two static HTML pages exist, both local files. The **factory board** (`~/.specter-run/board.html`) has its renderer in the repo: Python
  writes it after every journal event and the browser reloads it (`orchestrator/board.py`, `board_model.py`, `board_view.py`).
  The **quest map** (`~/.specter-run/quest-map.html`) is outside the repo: the goal, the plan's ladder, the current game's tasks
  and side quests, from GitHub and the journals. Section 7 describes both, with screenshots.
- Issue #210 describes a future team service (label and /command triggers, per-task cloud sandboxes, a state store, `.specter/`
  overrides, team budgets, dashboards). **None of it exists.**

## 1. Entities and fields

### 1.1 Orchestrator entities (journal-backed)

| Entity | Status | Identity / where | Fields (type) | Source |
|---|---|---|---|---|
| Run | **exists** | `run_id` = `YYYYMMDDTHHMMSS-<pid>` (UTC); one file `~/.specter-run/journal/<run_id>.jsonl` | see the board's run model below | `orchestrator/specter_run.py#main`, `#Journal` |
| Run (board model) | **exists**, derived at render time, not stored | dict per journal | `id: str`, `feature: str`, `n: int`, `outcome: "running"\|"PR pushed"\|"escalated"\|"stopped"\|"stale"\|"unreadable"`, `live: bool`, `start: epoch float\|None`, `wall: float s`, `rounds: int`, `dispatches: int`, `cost: float USD`, `costs: [(epoch, usd)]`, `steps: [Step]`, `work: str path\|None`, `models: {role: model id}`, `reason: str\|None`, `category: str\|None`, `action: str\|None` | `orchestrator/board_model.py#build_run`, `#unreadable_run` |
| Task | **exists** | a checkbox line in `.specs/features/<feature>/tasks.md` | `n: int`, `ticked: bool`, item text `str`; optional `after: <n>[, <n>]` (prerequisites); the word `DECISION` in an unticked task blocks the run; `Touches:` bullet in `design.md` `### Task N` | `orchestrator/specter_run.py#task_items`, `#ready_tasks`, `#touches`, `#preconditions` |
| Feature | **exists** | kebab-case folder `.specs/features/<feature>/` | `requirements.md`, `design.md`, `tasks.md`, `done.md` (the pass list, written in round 0); `Status:` line, one of `Proposed`, `In progress`, `Blocked`, `Done`, `Dropped` (+ optional date) | `kit/scripts/spec_lint.py#STATES`, `#feature_status`; `orchestrator/task.py#TaskRun.__init__` |
| Step ("stage") | **exists**, derived, not stored | one per journal event family | `kind: "preflight"\|"passlist"\|"build"\|"fix"\|"verify"\|"gates"\|"review"\|"pr"\|"escalated"\|"stopped"`, `label: str`, `role: "planner"\|"generator"\|"reviewer"\|None` (None = Gates & tools, the scripted line), `round: int\|None`, `state: "live"\|"ok"\|"bad"\|"todo"`, `note: str`, `start: epoch\|None`, `seconds: float\|None`, `cost: float\|None`, `tokens: int\|None`, `gates: [(name, "ok"\|"bad"\|"todo")]\|None`, `rc: int\|None`, `events: [journal event]`, `paths: [str]` | `orchestrator/board_model.py#_step`, `#LABEL`, `#HANDLERS` |
| Iteration (fix round) | **exists** | `round: int` 0, 1, 2 | round 0 = Builder, round 1 = Builder fix, round 2 = Planner fix; gate failures and review blockers spend the same counter | `orchestrator/task.py#ROUNDS`, `#TaskRun.to_green` |
| Dispatch (one agent run) | **exists** | journal `dispatch` + `dispatched` pair; files `<template>-<round>` (`passlist`, `generator-N`, `planner-fix-N`, `review-N`) | see events table | `orchestrator/specter_run.py#run_role` |
| Agent role | **exists** | config `runners.<role>` | `planner` / `generator` / `reviewer`; display names Planner / Builder / Inspector, Gates & tools for the orchestrator | `orchestrator/board_view.py#AGENT` |
| Gate | **exists** | a row of the `Gates` table in `.specs/steering/spec-rules.md` | `#` (optional), `Gate: str`, `Command: str` (one code span); result row `- <label>: pass (<last line>)\|FAIL (exit N)\|not run`, then `commit: <sha>[+dirty]`, `verdict: ready (N passed)\|not ready (F failed, R not run)` | `kit/scripts/gates.py` (docstring), `orchestrator/board_model.py#GATE_ROW` |
| Review | **exists** | `reports/review-N.md`; journal `review` | journal: `blockers: int`, `advisories: int`, `round: int`. Report: one table `\| Severity \| Location \| Evidence \| Trigger \| Consequence \| Fix \|`, severity `blocker`\|`advisory`; `- complexity: trivial\|non-trivial` | `orchestrator/task.py#parse_review`, `#HEADER` |
| Risk tier | **exists** | journal `tier` event, `tier` field (from `tiers.py --json`) | `tier: str` (profile-defined name), `reviewer: "standard"\|"deep"`, `human: "none"\|"spot"\|"required"`, `set_by: {file, glob}`, `counts: {tier: int}`, `guardrails: dict`, `reasons: [str]`, `profile_commit: str`, `labels_only: bool` (always false) | `kit/scripts/tiers.py#label`; real journal |
| PR text | **exists** (a file, not a GitHub PR) | `~/.specter-run/runs/<run_id>/pr.md`, `advisories.md` | blocks `### Behaviour`, `### Where to look`, `### Gates`, `### Risk tier`, `### Review`, `### Verification`, `### Readiness` | `kit/docs/pipeline.md` § The PR blocks; `orchestrator/task.py#TaskRun.pr` |
| Escalation | **exists** | journal `escalated`; `~/.specter-run/work/<run_id>/escalation.md` | `reason: str`, `round: int`, `category: str`, `action: str` (journals before #125 lack `category`/`action`); brief sections `## What happened`, `## Do this`, `## Evidence`, `## Proposed fix (...)`, `## Paths`, `## Gate outputs` | `orchestrator/task.py#run_task`, `orchestrator/escalation.py#KINDS` |
| Repo | **partial** | the `--sandbox <dir>` local git clone, plus `<sandbox>.git` bare remote | no repo name or URL is journaled; `task_start` has `base` (sha) and `work` (path); only `pushed.remote` names the bare remote path | `orchestrator/task.py#TaskRun.setup`, `#push` |
| Rule set | **exists** per repo | `.specs/kit/` (installed rules, roles, scripts), `.specs/steering/*.md` (project rules), `.specs/spec-kit.json` (config) | see section 4 | `kit/spec-kit.json`, `kit/templates/steering/` |
| Runner config | **exists**, one per operator | `~/.specter-run/config.json` (or `--config`) | see section 4 | `orchestrator/specter_run.py#load_config` |
| Queue item | **exists**, read-only copy of a GitHub Project | `~/.specter-run/queue.json` | `number: int\|None`, `title: str` (≤300 chars), `url: str`, `status: str`, `milestone: str`, `prs: [str]` (≤10) | `orchestrator/board_queue.py#_item_of` |
| Open PR | **exists**, hand-made cache | `~/.specter-run/prs.json` (output of `gh pr list --json number,title,url,author`) | `number`, `title`, `url`, `author` (login) | `orchestrator/board_model.py#load_prs` |
| Issue status | **exists** (kit) | GitHub label + Project column | `backlog\|progress\|review\|waiting\|blocked\|done`; labels `status: in progress`, `status: in review`, `status: waiting on maintainer`, `status: blocked` | `kit/scripts/track.py#STATUSES`, `#LABELS` |
| Eval | **partial** | markdown reports in `docs/evals/`; golden goals E1 to E5 on the acme-shop example | per task row: outcome, expected, dispatches, fix rounds, tier/human, ready, wall time, cost USD (hand-written tables, not machine-readable) | `docs/evals/2026-11-30-acme-r1-run3.md` |
| Budget | **does not exist** | | cost is recorded, never capped; only `max_dispatches` and `timeout_s` bound a run | `orchestrator/specter_run.py#load_config` |
| Team, user, CODEOWNER | **does not exist** in the orchestrator | | the run records no identity of who started it | `orchestrator/task.py#run_setup` |

### 1.2 Journal events (one JSON object per line)

Every event has `ts: str` (UTC, `YYYY-MM-DDTHH:MM:SSZ`, second resolution) and `event: str` (`orchestrator/specter_run.py#Journal.write`).
Types below are from the code and checked against 19 real journals.

| Event | Fields (type) | When | Source |
|---|---|---|---|
| `run_setup` | `runtime: "host"\|"container"`, `runners: {role: {model: str, cmd: [str], env_pass: [str]}}` (secrets redacted), `box_image: str`, `gate_image: str\|null`, `config: str` (path), `config_sha256: str`, `specter: str\|null` (commit, `-dirty`) | first event | `task.py#run_setup` |
| `task_start` | `feature: str`, `n: int`, `base: str` (sha), `work: str` (path) | after worktrees | `task.py#TaskRun.setup` |
| `preflight` | `cmd: [str]`, `rc: int`, `output: str` (path) | optional, before first dispatch | `task.py#TaskRun.preflight` |
| `dispatch` | `role: str`, `pid: int`, `pgid: int\|null`, `timeout_s: int` | agent started | `specter_run.py#run_role` |
| `dispatched` | `role`, `rc: int`, `seconds: float`, `pid: int`, `timed_out: bool`, `report_exists: bool` | agent ended | `specter_run.py#run_role` |
| `dispatch_failed` | `role`, `reason: str` | agent could not start | `specter_run.py#run_role` |
| `tools` | `role`, `dispatch: str`, `source: "stream-json"\|"json"\|"none"`, `counts: {tool: int}\|null`, `bash: [{cmd: str, ok: bool\|null, rc?: int, denied?: bool, piped?: bool}]`, `bash_dropped?: int`, `denials: [obj]`, `stream_ok: bool`, `truncated?: bool` | after each dispatch | `task.py#read_stdout`, `#TaskRun.usage` |
| `usage` | `role`, `input_tokens: int`, `output_tokens: int`, `cache_read_input_tokens: int`, `cache_creation_input_tokens: int`, `total_cost_usd: float` | after each dispatch, when the CLI reported it | `task.py#TaskRun.usage` |
| `masked` / `withheld` | `file: str`, `lines: int`, (`withheld`) `reason: str` | flagged text hidden from the reviewer | `task.py#TaskRun.screened` |
| `commit` | `round: int`, `message: str`, `head: str` | Gates & tools commits the agent's work | `task.py#TaskRun.commit` |
| `trust_check` / `trust_check_error` | `files: int`, `guarded: [str]` / `error: str` | after each commit | `task.py#TaskRun.trust_check` |
| `gate` | `rc: int`, `round: int`, `output: str` (path to `gate-N.out`) | after gates | `task.py#TaskRun.gates` |
| `gates_green` | `round`, `base`, `head` | gates exit 0 | `task.py#TaskRun.to_green` |
| `kit` | `script: str`, `rc: int` | each kit script child | `task.py#TaskRun.kit` |
| `tier` | `rc: int`, `tier: dict` (section 1.1) | before review | `task.py#TaskRun.tier` |
| `review` | `round`, `blockers: int`, `advisories: int` | after review | `task.py#TaskRun.review` |
| `pr` | `path: str`, `ready_rc: int` | pr.md written | `task.py#TaskRun.pr` |
| `pushed` | `branch: str` (`orch/<feature>/task-<n>`), `remote: str`, `head: str` | end, success | `task.py#TaskRun.push` |
| `escalated` | `reason`, `round`, `category`, `action` | end, exit 1 | `task.py#run_task` |
| `stopped` | `reason`, `round` | end, exit 3 | `task.py#run_task` |

## 2. State machines

### 2.1 Run (process exit and board outcome) — **exists**

```mermaid
stateDiagram-v2
    [*] --> rejected: bad input (exit 2) or preconditions FAIL (exit 1), no journal
    [*] --> running: run_setup written
    running --> PR_pushed: pushed (exit 0)
    running --> escalated: escalated (exit 1)
    running --> stopped: STOP file before a dispatch (exit 3)
    running --> stale: no final event for 4 h
    PR_pushed --> [*]
    escalated --> [*]
    stopped --> [*]
```

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | not recorded | sandbox not a clean git repo, task not ready, feature not `In progress`, unticked `DECISION`, spec_lint fails | `task.py#run_task`, `specter_run.py#preconditions` |
| running | PR pushed | `ready.py` says ready, branch pushed to `<sandbox>.git` | `task.py#TaskRun.push` |
| running | escalated | any `Halt(1, kind)` or unhandled exception (kind `unexpected`) | `task.py#run_task` |
| running | stopped | `~/.specter-run/STOP` exists when the next dispatch would start | `task.py#TaskRun.dispatch` |
| running | stale | board only: no `pushed`/`escalated`/`stopped` and last event older than 4 h | `board_model.py#STALE_S` |
| any | unreadable | board only: journal cannot be modelled | `board_model.py#unreadable_run` |

There is no `queued`, `paused`, `cancelled`, `retrying` or `resumed` state. A retry is a new run with a new id, not linked to the
old one (`escalation.py#AGAIN`).

### 2.2 Pipeline stages and step state — **exists**

Step states: `todo` (projected, not reached) → `live` → `ok` | `bad` (`board_model.py#_step`, `#project`). A step left `live` when the
run ends or goes stale becomes `bad` ("no closing event").

```mermaid
stateDiagram-v2
    [*] --> Preflight: optional
    Preflight --> PassList
    [*] --> PassList
    PassList --> Build: round 0
    Build --> Verify
    Verify --> Gates
    Gates --> Review: green
    Gates --> Build: red, round 1
    Gates --> PlannerFix: red, round 2
    Review --> PR: no complete blocker
    Review --> Build: blockers, round 1
    Review --> PlannerFix: blockers, round 2
    PlannerFix --> Verify
    PR --> [*]: pushed
    Gates --> Escalated: red after round 2
    Review --> Escalated: blockers after round 2
```

| Stage (`kind`) | Done by | Ends `ok` when | Ends `bad` when | Source |
|---|---|---|---|---|
| Preflight | Gates & tools | command rc 0 | rc ≠ 0 → escalated (`preflight`) | `task.py#TaskRun.preflight` |
| Pass list | Inspector | a numbered list is written and committed | empty or not numbered → escalated (`decision`) | `task.py#TaskRun.to_green` |
| Build / Planner fix | Builder / Planner | agent rc 0 and a report | timeout, rc ≠ 0, no report → escalated (`infra`) | `board_model.py#_close_dispatch` |
| Verify | Gates & tools (`trust_check`) | no guarded path touched | guarded path touched → escalated (`tripwire`) | `board_model.py#_add_verify` |
| Gates | Gates & tools (`gates.py`) | rc 0 | rc ≠ 0 → next round or escalated (`gates`) | `board_model.py#_add_gate` |
| Review | Inspector (fresh context) | `blockers == 0` | blockers → next round or escalated (`review`) | `board_model.py#_add_review` |
| PR | Gates & tools (`ready.py`, push) | `ready_rc == 0`, then `pushed` | not ready → escalated (`decision`) | `board_model.py#_add_pr` |

Caps on this loop: at most 3 rounds (2 fix rounds) and at most `max_dispatches` agent runs (default 7: pass list + 3 builds + 3 reviews);
retries (network, pass-list citation, reformat) and manager seats run outside it.

### 2.3 Escalation kind → category — **exists**

Each `Halt(1, ...)` carries a `kind`; `escalation.py#KINDS` maps it to a category and one fixed next action (`## Do this`).

| Kind | Category (journal `category`) | Typical trigger |
|---|---|---|
| `infra` | infra fault | timeout, agent exit ≠ 0, git or worktree failure |
| `docker` | infra fault | gate output shows a Docker endpoint fault |
| `preflight` | infra fault | preflight command failed |
| `gates` | gates red after the cap | gates still red after round 2 (action becomes "edit the spec" when the last red gate is a spec check) |
| `gate-limit` | gates red after the cap | gate timed out, output over 10 MB, export over 4 GB |
| `review` | review blockers | blockers remain after round 2 |
| `budget-build` | AI-run budget spent | `max_dispatches` reached before a build; its build manager seat decides |
| `budget-review` | AI-run budget spent | `max_dispatches` reached before a review; its inspection manager seat decides |
| `review-shape` | unexpected state | review report not in the table shape |
| `tripwire` | trust or security tripwire | worker changed something outside its worktree, guarded path touched, symlink, nested repo, planted report |
| `decision` | decision needed | vague pass list, missing kit file, not ready, unsafe sandbox remote |
| `unexpected` | unexpected state | gates neither green nor red, internal error |

### 2.4 Feature and task — **partial**

| Thing | States | Transitions enforced? | Source |
|---|---|---|---|
| Feature `Status:` | Proposed, In progress, Blocked, Done, Dropped | no; humans edit the line. The orchestrator only runs an `In progress` feature; `spec_lint` warns on mismatches (all tasks ticked but not Done, etc.) | `spec_lint.py#STATES`; `specter_run.py#preconditions` |
| Task | open + blocked (unticked `after:` or a lower open task), open + ready, ticked | the orchestrator never ticks a task: `tasks.md` and `requirements.md` are guarded from workers | `specter_run.py#ready_tasks`; `task.py#GUARD_EXTRA` |

### 2.5 PR (trust layer) — **partial**

The orchestrator never opens a GitHub PR. The kit scripts judge PR *text* and git, for a human or a platform job:

| Dimension | Values | Decided by | Source |
|---|---|---|---|
| Risk tier human level | `required` → `spot` → `none` (strictest file wins; guarded paths always the last row; `none` is reported as `spot` unless every Guardrail is declared, evidence is `eligible`, the change is under the size cap and edits no test line) | `tiers.py` | `kit/scripts/tiers.py` (docstring), `#AUTONOMY` |
| Reviewer depth | `standard`, `deep` | `tiers.py` | same |
| Readiness | `ready` (exit 0) / `not ready` (exit 1) | `ready.py` | `kit/scripts/ready.py` |
| Auto-merge eligibility | `auto-merge: no (<why>)` / exit 0 | `ready.py --auto-merge` | same |
| Provenance | PASS (prints head sha) / fail | `provenance.py` | `kit/scripts/provenance.py` |
| Tier evidence (per tier, after merges) | `eligible`, `hold (<why>)`, `breach (<metric>)` → a `demote:` line a human applies | `tiers.py --evidence` | `kit/scripts/tiers.py` |
| GitHub PR lifecycle | draft → ready_for_review → approved → auto-merged, approval dismissed on a new commit | the platform; template workflow listens to `opened, synchronize, reopened, edited, ready_for_review`; "Not yet run live" | `kit/templates/github/specter-auto-merge.yml` |

Human `none` is off for factory PRs until evals justify it (`docs/overview/factory-cast.svg`; README § Where it is going).

### 2.6 Work queue (issues) — **exists**, outside the orchestrator

GitHub Project columns, in board order: In progress, In review, Waiting on Nikos, Blocked, Backlog, Done (`board_queue.py#ORDER`,
the column name is hardcoded). `track.py` moves an issue between `backlog|progress|review|waiting|blocked|done` and audits drift
(open but not on the board, label vs column mismatch, closed not in Done, Blocked with all blockers closed) (`kit/scripts/track.py`).
The orchestrator does not read the queue to pick work.

## 3. Actions

| Action | How | Who can, today | Status | Source |
|---|---|---|---|---|
| Plan a feature (list ready tasks) | `specter_run.py plan <feature>` | anyone with a shell as the operator's OS user | **exists** | `specter_run.py#plan` |
| Start a run | `specter_run.py task <feature> <n> --sandbox <dir> [--config f]` | same | **exists** | `specter_run.py#main` |
| Stop a run (graceful) | create `~/.specter-run/STOP`; checked before each dispatch, the current agent finishes; exit 3, worktrees cleaned. Nothing deletes the file, so later runs stop too until it is removed | same | **exists** | `specter_run.py#stop_requested`, `task.py#TaskRun.dispatch` |
| Kill a run | Ctrl-C / SIGTERM on the orchestrator: kills the agent's process group or `docker kill`s its box | same | **exists** | `specter_run.py#run_role`, `#_box_kill` |
| Retry | rerun `task`; starts from the sandbox's current base, kept worktree lost | same | **exists** (no resume) | `escalation.py#AGAIN` |
| Act on an escalation | read `escalation.md`, fix in the sandbox, commit, rerun | the maintainer | **exists** | `escalation.py#KINDS` |
| Render / open the board | `specter_run.py board [--open] [--demo] [--refresh-queue]` | same | **exists** | `specter_run.py#main` |
| Move an issue's status | `track.py ISSUE STATUS` / `--audit` | anyone with `gh` write access | **exists** | `kit/scripts/track.py` |
| Merge a PR | human approval; `provenance.py` then `gh pr merge --match-head-commit <sha>` | the maintainer | **exists** (manual) | `kit/docs/pipeline.md` |
| Auto-approve a `none` PR | workflow runs `ready.py --auto-merge`, approves as a GitHub App, enables auto-merge; only for OWNER/MEMBER/COLLABORATOR same-repo PRs | the approver App | **partial** (template, not run live) | `kit/templates/github/specter-auto-merge.yml` |
| Edit rules, tiers, Gates table | PR to `.specs/steering/*`, `.specs/kit/*`, `spec-kit.json`; always the last (human-required) tier | the maintainer | **exists** | `tiers.py#GUARDED` |
| Install / upgrade / uninstall the kit | `install.sh <target> [--dry-run\|--fresh\|--hook\|--uninstall]` | anyone | **exists** | `install.sh` |
| Trigger by label (`factory:build`) or `/plan`, `/review` comment | | | **does not exist** | issue #210 |
| Cancel from a UI, pause, resume, reprioritise | | | **does not exist** | |

Authorization: the orchestrator has none; whoever can run it as the OS user can start, stop and read everything. Agents cannot
approve or merge: that is a declared Guardrail the platform enforces, not code in specter (`kit/templates/steering/autonomy.md`
§ Guardrails). The board never runs `gh` or uses the network except `--refresh-queue` (`orchestrator/README.md` § Factory board).

## 4. Limits and config

### 4.1 Where config lives

| Location | Scope | Versioned? | Holds | Status |
|---|---|---|---|---|
| `~/.specter-run/config.json` | one operator, every repo | no | runners, `runtime`, `timeout_s`, `max_dispatches`, box sizing, `preflight`, `queue` | **exists** |
| `<repo>/.specs/spec-kit.json` | one repo | yes | `code_globs`, `ignore_globs`, `spec_sync`, `spec_threshold_loc`, `req_id_pattern`, `merged_ref`, `drift_max_age_days`, `steering_max_lines`, `hot_globs`, ... | **exists** |
| `<repo>/.specs/steering/autonomy.md` | one repo | yes | Tiers, Guardrails, Evidence, Tests, Chores tables | **exists** |
| `<repo>/.specs/steering/spec-rules.md` | one repo | yes | the Gates table (what runs) | **exists** |
| `<repo>/.specs/kit/` | one repo, a copy of specter's `kit/` | yes | rules, roles, playbooks, scripts | **exists** |
| Constants in code | specter itself | yes | caps below | **exists** |
| Shared rules repo + `<repo>/.specter/` overrides | team | | | **does not exist** (issue #210; `.specs/kit` is today's equivalent) |

### 4.2 Caps, timeouts, locks

| Limit | Value | Set in | Source |
|---|---|---|---|
| Agent runs per task | default 7, 1 to 7 | config.json `max_dispatches` | `specter_run.py#load_config` |
| Per-dispatch and per-gate-run timeout | default 2700 s, 60 to 14400 | config.json `timeout_s` | same |
| Fix rounds | 2 (3 rounds) | code; `ready.py` also refuses `rounds` > 2 | `task.py#ROUNDS`, `kit/scripts/ready.py` |
| Inspector model ≠ Builder model | enforced | config.json | `specter_run.py#load_config` |
| Box memory / CPUs | `4g` / `2` (≤64) | config.json `box_memory`, `box_cpus` | same |
| Box pids, network, kill | 1024 pids; `bridge` (open egress); in-box `timeout` at `timeout_s + 30`; SIGTERM grace 10 s | code | `specter_run.py#box_cmd`, `#run_role` |
| git call timeout | 600 s | code | `specter_run.py#_git` |
| Report / stdout / kept file | 1 MB / 32 MB parsed / 2 MB per kept file | code | `task.py#REPORT_MAX`, `#STREAM_MAX`, `#KEEP_MAX` |
| Gate output / export | 10 MB / 4 GB | code | `orchestrator/gatebox.py#OUT_MAX`, `#EXPORT_MAX` |
| Flagged lines before a report is withheld | 5 | code | `task.py#MASK_MAX` |
| `none` tier size cap | 3 files, 50 lines, 4000 bytes (defaults) | `autonomy.md` Evidence columns | `kit/scripts/tiers.py` |
| Board: runs shown / stale after / reload | 50 / 4 h / 5 s live, 15 s idle | code | `board_view.py#MAX_RUNS`, `board_model.py#STALE_S`, `board_view.py#render` |
| Queue items | 500 | code | `board_queue.py#MAX_ITEMS` |
| Locks / concurrency | none in the orchestrator; parallel runs are separate processes with separate journals. The sandbox must be clean, each outbox fresh. Only the auto-merge workflow serialises per PR (`concurrency` group) | | `task.py#run_task`; `specter-auto-merge.yml` |
| Per-repo lock, queue, token cap, team budget | | | **does not exist** (issue #210) |

## 5. Data recorded vs not

| Data | Status | Where | Source |
|---|---|---|---|
| Event log per run | **exists** | `~/.specter-run/journal/<id>.jsonl` | section 1.2 |
| Tokens and cost per dispatch | **exists** when the CLI reports it; cost "unknown" otherwise | `usage` events; run total on the board and in `escalation.md` | `task.py#TaskRun.usage` |
| Cost today (all runs, local day) | **exists** | board rail | `board_model.py#summarize` |
| Durations | **partial**: agent `seconds` exact; other steps derived from `ts` deltas, 1 s resolution | journal | `board_model.py#build_steps` |
| Models, runtime, config hash, specter commit | **exists** | `run_setup` | `task.py#run_setup` |
| Agent tool calls and Bash commands | **exists** (evidence only, box-reported) | `tools` events | `orchestrator/README.md` § What a run records |
| Prompts, reports, stdout/stderr, gate outputs | **exists** | `runs/<id>/dispatch/` (every outcome, nothing prunes it) | `task.py#TaskRun.keep` |
| Gate rows per gate | **exists** | parsed from `gate-N.out` | `board_model.py#read_gate_rows` |
| Review finding text | **partial**: journal has counts only; rows are in `review-N.md` | reports | `task.py#TaskRun.review` |
| Risk tier, readiness | **exists** | `tier`, `pr` events; `pr.md` | |
| Escalation category and next action | **exists** (since #125) | `escalated` event, `escalation.md` | |
| Live agent output stream | **does not exist** on the board (stdout file grows on disk) | | |
| Who started a run | **does not exist** | | |
| Repo name / URL per run | **does not exist** | | |
| GitHub PR URL, state, merged / rejected / abandoned | **does not exist** for runs (`prs.json` is a hand-refreshed list of open PRs, not linked to runs) | | `board_model.py#load_prs` |
| Retry lineage between runs | **does not exist** | | |
| Budgets, quotas, spend alerts | **does not exist** | | |
| Machine-readable eval results | **does not exist** (markdown reports) | `docs/evals/` | |

## 6. Roles

| Request's role | Today | What they read today | Source |
|---|---|---|---|
| Task author | **partial**: the maintainer writes specs and tasks (or a planner agent drafts them), approves the spec | `.specs/features/*`, `plan` output, `spec_report.py`'s `report.html` | `kit/docs/pipeline.md` § When the human enters |
| Reviewer / CODEOWNER | **partial**: the Inspector agent reviews every task; the maintainer approves and merges `required` and `spot` PRs. `CODEOWNERS` is only a guarded path; no code reads it | `pr.md` blocks (Behaviour, Where to look, Gates, Risk tier, Review, Readiness) | `tiers.py#GUARDED`, `#AUTONOMY` |
| Rules owner | **partial**: the maintainer; rule files are guarded, so every edit is human-tier | `autonomy.md`, `spec-rules.md`, `tiers.py --evidence` `demote:` lines | `kit/templates/steering/autonomy.md` |
| Team lead | **does not exist** | | |
| Operator (the maintainer, or a session acting as organizer) | **exists**: runs `task`, watches the board, handles escalations | board: runs, pipeline graph, step panel (agent, model, duration, tokens, cost, gates, files, raw journal), "Waiting on you" (escalations + open PRs), queue pane | `orchestrator/README.md` § Factory board |
| Controller (a Claude session that dispatches agents) | **exists** by convention, not in code | issues, journals, board | `AGENTS.md` |
| Factory agents: Planner, Builder, Inspector | **exists**; separate headless `claude -p` runs | their prompt and role brief only | `kit/roles/`, `orchestrator/prompts/` |
| Gates & tools | **exists**; deterministic Python, not an agent | | `orchestrator/task.py` |
| Factory GitHub App | **partial**: an identity that may write `orch/*` branches and open PRs, cannot approve or merge; no orchestrator code uses it yet (pushes stay local) | | `docs/overview/factory-cast.svg`; `task.py#TaskRun.push` |
| Approver App | **partial**: separate identity for the `none`-tier auto-merge test | | `tests/live/github/README.md` |

## 7. Existing surfaces

Two working surfaces exist, both local static HTML pages that rebuild themselves from local state. Neither has a server.

| Surface | Status | Stack | Source |
|---|---|---|---|
| Factory board `~/.specter-run/board.html` | **exists**; renderer in the repo, tested by G6 (`o8`) | Python string templates, one self-contained page, no framework or build, inline CSS, two hashed inline scripts under a CSP (`default-src 'none'`), meta refresh, works without JS | `orchestrator/board_view.py#render`, `#SCRIPT` |
| Quest map `~/.specter-run/quest-map.html` | **exists**, outside the repo, untested | Python string template, inline CSS and one inline script, no CSP, meta refresh, an embedded woff2 font | `~/.specter-run/questmap.py#TEMPLATE` |
| Spec report `report.html` | **exists** (per project) | Python, self-contained page | `kit/scripts/spec_report.py` |
| Overview explainer | **exists** | static HTML + `factory.css`, SVG diagrams | `docs/overview/factory.html` |
| Deck | **exists** | hand-built HTML, PDF exported with Playwright | `docs/overview/deck/specter-overview.html` |
| React / Next / component library | **does not exist** | | |

### 7.1 Factory board

| Fact | Value | Source |
|---|---|---|
| Purpose | watch the orchestrator's runs: which run is live, where it is in the pipeline, what it cost, what waits on the operator | `orchestrator/README.md` § Factory board |
| Data source | `~/.specter-run/journal/*.jsonl`, each escalated run's `escalation.md`, `gate-N.out` files, `run_setup` models; optional `prs.json` and `queue.json`. Never the network (except `--refresh-queue`) | `board_model.py#collect`, `board_queue.py#refresh` |
| Rebuilt | after every journal event (`Journal.write`); reloads every 5 s while a run is live, 15 s idle | `specter_run.py#Journal.write`, `board_view.py#render` |
| Layout | after the GitHub Actions run page: top bar (Live/Idle, "Waiting on you" count), left rail (Queue link, Runs: newest 50, live first, "Today: N · $X"), main (run header: feature, status pill, task, run id, elapsed or duration, total cost; Pipeline graph, one row per fix round), side panel per step, annotation box for an escalation | `board_view.py#topbar`, `#rail_item`, `#run_section`, `#graph` |
| Views (URL hash) | `#run-<run_id>` selects a run; `#d-<run_id>-<i>` opens a step's panel; `#waiting`; `#queue` | `board_view.py#dom_id`, `#SCRIPT` |
| States drawn | run: Running, PR pushed, Escalated, Stopped, Stale, Unreadable; step: live (pulsing ring), ok, bad, todo (dashed) | `board_view.py#STATUS`, `#OUTCOME` |
| Demo | `specter_run.py board --demo` writes `board-demo.html` from synthetic runs (the screenshots below use it, so no local paths show) | `orchestrator/board.py#demo` |

| Running run, dark | Escalated run, light |
|---|---|
| ![Factory board, a live run in fix round 1, dark mode](img/board-running-dark.png) | ![Factory board, an escalated run, light mode](img/board-escalated-light.png) |

Board tokens (`board_view.py#CSS`), light / dark via `prefers-color-scheme` only (no toggle):

| Token | Light | Dark | Token | Light | Dark |
|---|---|---|---|---|---|
| `--canvas` | `#fff` | `#0d1117` | `--ok` | `#1a7f37` | `#3fb950` |
| `--subtle` | `#f6f8fa` | `#151b23` | `--bad` | `#d1242f` | `#f85149` |
| `--inset` | `#eff2f5` | `#010409` | `--live` | `#bf8700` | `#d29922` |
| `--line` | `#d1d9e0` | `#3d444d` | `--live-text` | `#9a6700` | `#d29922` |
| `--line-muted` | `#d8dee4` | `#2f353d` | `--skip` | `#818b98` | `#9198a1` |
| `--fg` | `#1f2328` | `#f0f6fc` | `--sel` | `#818b9826` | `#656c7633` |
| `--muted` | `#59636e` | `#9198a1` | `--focus` | `#0969da` | `#4493f8` |

Also: `--sans` system stack (`-apple-system, ..., Arial`), `--mono` (`ui-monospace, ..., Consolas`); font sizes 12, 13, 14, 16, 20 px;
radius 6 px; graph node 132 × 52 px, gaps 20 / 40 px; one breakpoint at 720 px (graph becomes a vertical list); `prefers-reduced-motion`
stops the live pulse; inline SVG icons `ok`, `bad`, `live`, `todo`, `skip`, `loop`, `x` (`board_view.py#ICONS`).

### 7.2 Quest map

| Fact | Value | Source |
|---|---|---|
| Purpose | where the project is against its goal: the plan's ladder of levels, the current game's tasks, parked side quests, and a summary of factory runs | `~/.specter-run/questmap.py` (module docstring) |
| Generator | `~/.specter-run/questmap.py`, stdlib Python, **not in the repo, not tested**; the session acting as organizer rebuilds it at every PR landing; the page reloads every 60 s | module docstring, `#TEMPLATE` |
| Network | runs `gh` (60 s timeout per call) at rebuild time; the page itself reads nothing | `questmap.py#gh` |
| Hardcoded | the plan issue (`PLAN = 76`), the current game (`GAME`: label `v110`, issue 110, `cut: 14`, `cut_on: 2026-11-30`, task short names), the maintainer-merged task set (`HIS`), the "why" text, the next world (a summary of #210), the "found today" date `2026-11-30` | `questmap.py#GAME`, `#HIS`, `#WHY`, `#NEXT_WORLD`, `#side` |
| Visual direction (finished redesign) | a night-sky star atlas. The #76 ladder is a hand-inked constellation (two pen passes per stroke); a ghost marks the current star, which pulses gold; #210 sits on the horizon as "the next world" (a nebula). Indigo night palette (green done, blue in review, gold now), a pale day-chart light mode, a handwriting face (Architects Daughter, embedded as base64 woff2) and a serif display face | `questmap.py#ink_line`, `#chart`, `#page`, `#TEMPLATE` |
| Browser storage | `localStorage` key `specter-quest-states` marks a task whose state changed in the last hour, across reloads | `questmap.py#TEMPLATE` (script) |

Data sources and fields:

| Source | Fields read | Source symbol |
|---|---|---|
| Plan issue #76 body | `Goal: <text>` line; `\| Rung \| State \|` table → `[{name: str, state: str}]`; a state starting `done`/`passed`/`mostly done` reads done, `now` reads now, else todo | `questmap.py#plan`, `#kind` |
| Game task issues | `gh issue list --label v110 --state all`: `number`, `title` (`v110 task N:`), `state` (OPEN/CLOSED), labels `status: in progress`, `status: in review` | `questmap.py#game` |
| Game task PRs | `gh pr list --search head:feat/v110-t`: `number`, `state` (OPEN/CLOSED/MERGED), `headRefName` (`feat/v110-tN-*`), `url`; a non-closed PR wins over a closed one | `questmap.py#game` |
| Other open issues (side quests) | `number`, `title`, labels `bug` / `retro`, `createdAt`; excludes #76, #110, #210 and `v110` issues | `questmap.py#side` |
| Factory journals `~/.specter-run/journal/*.jsonl` | per run: `id` (file stem), task (`<feature> task <n>` from `task_start`), `ts` of `task_start`, last event (`pushed`, `escalated`, ...) | `questmap.py#factory` |

Derived task state: `done` (issue closed or PR merged), shown "merged"; `review` (label in review); `building` (label in progress or an
open PR); else `todo` (`questmap.py#tstate`, `#LABEL`).

Views (URL hash; tabs Map, Game, Side quests, Factory board):

| View | Answers | Source |
|---|---|---|
| `#map` | the end goal and why; the ladder of levels (rungs) from #76 as a constellation, with the current one; the next world (#210); panels for the current level, "The factory" and "Side quests" | `questmap.py#levels`, `#chart`, `#level_panel` |
| `#lvl-N`, `#lvl-next` | one level's panel (the rung's name, state and description; `next` is #210) | `questmap.py#chart`, script `show()` |
| `#game` (and `#t<N>` anchors) | the current game (#110), tasks 1 to 14: per task state, issue link, PR link and state, who merges (the maintainer for trust-layer tasks in `HIS`, the session acting as organizer for the rest); counts merged / in review / building / to do; tasks 15 to 23 in a dimmed "Deferred to the backlog" block (decision D3 per the maintainer; the code holds only `cut: 14` and `cut_on`) | `questmap.py#meter`, `#task_rows`, `#level_panel` |
| `#side` | "Found on the way" (open `bug` issues created on or after 2026-11-30) vs "The camp" (every other open issue, `bug`/`retro` tags) | `questmap.py#page` |
| Factory panel (on `#map`) + tab link | total runs, pushed / escalated / other counts, one mark per run, the last run's task, end event and time; links to `board.html` | `questmap.py#page` |

| Map, dark | Map, light |
|---|---|
| ![Quest map, map view, dark](img/quest-map-dark.png) | ![Quest map, map view, light](img/quest-map-light.png) |

| Game, dark | Side quests, dark | Map, phone width |
|---|---|---|
| ![Quest map, game view, dark](img/quest-game-dark.png) | ![Quest map, side quests, dark](img/quest-side-dark.png) | ![Quest map, map view at phone width](img/quest-m-map.png) |

Quest map tokens (`questmap.py#TEMPLATE`). Dark is the default; light comes from `prefers-color-scheme: light` or `:root[data-theme="light"]`
(`data-theme="dark"` pins dark):

| Token | Dark (default) | Light | Token | Dark (default) | Light |
|---|---|---|---|---|---|
| `--sky` | `#0e1430` | `#eef2fb` | `--done` | `#7fdcae` | `#157a55` |
| `--sky-2` | `#141b3c` | `#fbfcff` | `--review` | `#93b6ff` | `#2a55c4` |
| `--sky-3` | `#1b2450` | `#e2e8f7` | `--now` / `--build` | `#ffc75e` | `#9a5800` |
| `--line` | `#2b3767` | `#c9d1ea` | `--todo` | `#8892bd` | `#5d6795` |
| `--ink` | `#e8ebf8` | `#161e48` | `--ghost` | `#e6f2ff` | `#6a7fc4` |
| `--muted` | `#aab2d4` | `#454f80` | `--glow` | `#bcd6ff` | `#7d95d8` (`#b9c6ee` under `data-theme`) |
| `--faint` | `#8892bd` | `#5d6795` | `--trust` | `#ffc75e` | `#9a5800` |
| `--dim` | `#56608c` | `#a2abcb` | `--move` | `#aab2d4` | `#454f80` |
| `--bad` | `#ff9a8a` | `#b3392b` | `--focus` | `#ffc75e` | `#2a55c4` |
| `--sel` | `#ffc75e55` | `#2a55c433` | | | |

Fonts: `--serif` (`"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif`) for headings, `--hand` (`"Hand"` = embedded
Architects Daughter, then `"Bradley Hand"`, `"Segoe Print"`, cursive) for chart labels, `--sans` (system stack) for body at 16 px / 1.55,
`--mono`; tabular numerals. Breakpoints 860 px and 640 px (the constellation turns vertical); `prefers-reduced-motion` stops the halo and
ghost animation.

### 7.3 Coherence gaps (facts)

| # | Gap | Fact |
|---|---|---|
| C1 | Different palettes | board: GitHub-like neutrals with `--ok`/`--bad`/`--live` (green, red, amber); map: indigo night sky with `--done`/`--review`/`--now` (mint, blue, gold). No token is shared by name and value |
| C2 | Different state vocabularies | board steps: `live`/`ok`/`bad`/`todo`, runs: Running/PR pushed/Escalated/Stopped/Stale; map tasks: merged/in review/building/to do; queue columns: In progress/In review/Waiting on Nikos/Blocked/Backlog/Done; `track.py`: backlog/progress/review/waiting/blocked/done |
| C3 | Different type | board: system sans + mono only, 12 to 20 px; map: serif display, embedded handwriting face, system sans, mono |
| C4 | Different theming | the board follows `prefers-color-scheme` only, with no override; the map defaults to dark and honours a `data-theme` override |
| C5 | No shared data model | the board parses journals in `board_model.py`; the map re-parses the same journals in its own `factory()` (only `task_start` and the last event) and adds GitHub data the board does not have |
| C6 | Different trust posture | the board escapes every value, keeps only http(s) links and sets a CSP; the map escapes text but sets no CSP |
| C7 | Location and tests | the board is in the repo and covered by G6; the map, its generator and its font live in `~/.specter-run/` with no tests |
| C8 | Refresh models | board: rewritten on every journal event, reload 5 s / 15 s; map: rebuilt by hand at each PR landing, reload 60 s |
| C9 | Two queues | the board's Queue pane shows GitHub Project columns from `queue.json`; the map's Game and Side quests views show issues by label from live `gh` calls. They can disagree |
| C10 | Other palettes | `spec_report.py` (`--bar:#2e6bd6`, `--warn:#b54708`, ...) and `docs/overview/factory.css` (`--accent:#bf4520`, serif display) each have their own tokens |

## 8. Open questions and gaps

| # | Gap | Fact behind it |
|---|---|---|
| 1 | A run ends at a local branch, not a GitHub PR | `push` targets `<sandbox>.git`; no PR URL, state or merge outcome is ever recorded, so run → PR → merged/rejected cannot be joined (`task.py#TaskRun.push`) |
| 2 | No identity or permissions model | no user, team, CODEOWNER or team-lead concept; anyone with the OS user can start or stop runs (`specter_run.py#main`) |
| 3 | Cost is observed, never limited | `usage.total_cost_usd` is summed; no budget, quota or per-repo/team total beyond "today" (`board_model.py#summarize`) |
| 4 | No repo identity or durable state store | journals lack a repo name; state is local files on one machine; a rerun gets a new id with no link to the run it retries (`task.py#TaskRun.setup`, `escalation.py#AGAIN`) |
| 5 | Triggers, queueing and locks do not exist | runs start from a terminal only; the GitHub Project queue is a read-only display; no per-repo lock (issue #210) |
| 6 | Stop is coarse | `STOP` waits for the current agent and persists until someone deletes it (`specter_run.py#stop_requested`) |
| 7 | Hardcoded names | queue column `Waiting on Nikos` (`board_queue.py#ORDER`); the board footer still says models come from the current `config.json`, while runs now read them from `run_setup` (`board_view.py#render` vs `board_model.py#build_run`) |
| 8 | Partial history | older journals have `escalated` without `category`/`action`; review finding text is only in report files |
| 9 | Human `none` and auto-merge unproven | workflow template is "Not yet run live"; `none` is off for factory PRs |
| 10 | Two pages, no shared data model | the board reads journals only; the quest map mixes GitHub (`gh`) and journals with its own parsing; the map is outside the repo and untested (`board_model.py#collect` vs `~/.specter-run/questmap.py#factory`; section 7.3) |
| 11 | Open: which of #210's pieces come first | the rollout order (CI runner, worker service, multi-team) is a parked idea, not a plan |
