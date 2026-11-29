# orchestrator

`specter_run.py` runs a spec's tasks through planner, generator and reviewer agents (Claude only, reviewer on a
different model than the generator). It is not installed: `install.sh` copies nothing from this directory.

Config is JSON at `~/.specter-run/config.json` (or `--config`), journal in `~/.specter-run/journal/`, and a file
`~/.specter-run/STOP` halts the run before the next dispatch. `max_dispatches` (default 7, range 1 to 7) caps agent runs per
task: the pass list, three generator or planner rounds and three reviews. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped.
`plan` works. `task <feature> <n> --sandbox <dir>` (code in `task.py`) runs the pass list, generator rounds and gates in
worktrees under `~/.specter-run/work/<run-id>/`, then the tier label, a review by the reviewer runner in a separate
detached worktree of the head, readiness (`ready.py`) and the PR text. Gate failures and review blockers spend the same
fix-round counter (generator, generator, planner); gates run again before every re-review. When `ready.py` says ready,
the branch `orch/<feature>/task-<n>` is pushed to `<sandbox>.git` (a local bare remote, created if absent) and nothing
else is: exit 0, `pr.md`, `advisories.md` and the journal stay in `~/.specter-run/runs/<run-id>/`, the worktrees and work
dir go. On escalation (exit 1) everything is kept and `escalation.md` is written in the work dir. Every kit script
(tiers, sort_diff, ready) runs from the base worktree as an isolated child.

Fake runners in `fakes/` are POSIX sh: they read the prompt on stdin and take the report path from its
`REPORT: <path>` line. Runner stdout/stderr land beside the report as `<report>.stdout` and `<report>.stderr`.

Runners are killed by process group (also when the orchestrator is interrupted); a descendant that calls `setsid`
escapes, which needs the container runtime of a later slice. `env_pass` lists the variable names a runner may inherit.
The gates child (and `preflight`) also inherits `DOCKER_HOST`, `DOCKER_CONTEXT` and `DOCKER_CONFIG` when set; agents and the
tier and ready children do not. This split is hygiene, not isolation: agent-written gate code reaches the host daemon until the
container runtime (#103). A gate that fails with a known container or runtime fault ("Cannot connect to the Docker
daemon" and similar) escalates at once as `environment (gate output, quoted): '<line>' (gate-N.out)`, with no fix round. The optional `preflight` (a command as a
list, e.g. `["docker", "info"]`) runs once with the gates environment before the first dispatch; a non-zero exit escalates
`environment: preflight failed`. After each dispatch the journal gets a `usage` event (tokens and `total_cost_usd`, read from
the runner's JSON stdout when present); `escalation.md` shows the run's cost so far.

## Factory board

`python3 orchestrator/specter_run.py board [--open]` writes `~/.specter-run/board.html` from the journals, each escalated run's
`escalation.md`, the `gate-N.out` files and the models in `config.json`. It is laid out like a GitHub Actions run page:

- **Runs** (left): the newest 50 runs, running ones first, each with its status, feature, task and duration. The newest
  running run is selected (otherwise the newest run); the selection lives in the URL hash, so it survives the reload.
- **The selected run**: feature, task, run id, status, elapsed time and total cost, then its pipeline as a graph: Pass list,
  Build, Verify, Gates, Review, then PR or Escalated. A red Gates (or a review with blockers) loops into a new row for the
  next fix round (Build r1, Verify r1, Gates r1); the last fix round is an Architect fix. Each node shows its status, name and
  duration; the running one has a pulsing ring, and the steps still to come are dashed.
- **Side panel**: click a node for the agent (Architect = planner, Builder = generator, Inspector = reviewer, Foreman = the
  orchestrator's own checks) and model, duration, tokens, cost, outcome, the gates by name (from `gate-N.out`; only the exit
  code when it can't be parsed), the report and gate file paths, and the raw journal lines. Esc closes it. Without
  JavaScript the same details sit under the graph.
- **Waiting on you** (top bar): escalations with reason and work dir, and open PRs when `~/.specter-run/prs.json` exists (the
  output of `gh pr list --json number,title,url,author`, which you refresh yourself: the board never runs `gh` or uses the
  network).
- **Queue** (left rail, when config.json has `"queue": {"owner": "<login>", "project": <number>}`): the GitHub Project's
  items grouped by status (In progress, In review, Waiting on Nikos, Blocked, Backlog, then any other status), each with its
  number, title, milestone and a linked-PR marker; Done shows only a count. The board reads `~/.specter-run/queue.json` and
  never the network: `specter_run.py board --refresh-queue` runs `gh project item-list` once (read-only), keeps the items
  without their bodies (at most 500; a larger project gets a warning and a note on the pane), writes the file
  atomically and then the page. Only https://github.com/ links are kept, and a title
  `kit/scripts/scan_text.py` flags is shown escaped with a "flagged" marker.

`Journal.write` rewrites the page after every event (and escalation does once `escalation.md` exists); a failure there is
swallowed, and a journal the board cannot read shows as one unreadable run without hiding the others. The page refreshes
itself every 5 seconds while a run is unfinished and keeps the open panel and scroll position; a run with no final event
for 4 hours reads as stale. Every journal, report and gate value is HTML-escaped, only http(s) links are kept, and a CSP
blocks any script but the page's own. `board --demo` writes `board-demo.html` from synthetic runs, to review the design
without a real run; it reads no state and writes nothing else. `board.py` writes the page, `board_model.py` turns journals
into runs and steps, `board_view.py` renders them.

Selftest (gate G6): `sh orchestrator/selftest.sh`; `ORCH_SELFTEST_ONLY=o1` runs one section.

## Headless `claude` CLI (probed 2026-11-29, claude 2.1.332)

- Print mode: `claude -p` reads the prompt on stdin. `--model <full id>`, `--permission-mode acceptEdits`,
  `--allowedTools Read Edit Write Glob Grep` (variadic, so keep it last), `--output-format json`.
- Auth: the CLI reads its login from the macOS keychain, found through `HOME` plus **`USER`**. With only the default
  allowlist (no `USER`) it prints `Not logged in`; `LOGNAME` alone does not help. So `config.example.json` sets
  `env_pass: ["USER"]`. No API key or token variable is needed or passed. Never print or log a credential.
- Print mode denies, it does not prompt: `Bash` (even `ls`) is denied under that allowlist and listed in
  `permission_denials` of the JSON result. The agents get file tools only; the orchestrator runs the gates.
- `--output-format json` reports tokens (`usage.input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`,
  `output_tokens`) and `total_cost_usd`; it lands in `<report>.stdout`. A stderr line about enterprise-blocked claude.ai
  MCP servers is harmless noise in `<report>.stderr`.
- Probed 2026-11-29: under that allowlist the agent can Read and Write files outside its cwd, both under `/private/tmp` and
  under `~/.specter-run/`. No `--add-dir` is needed for the report path or `{basewt}`.
- Known limit: the headless agent loads the operator's user-scope `~/.claude/CLAUDE.md` and settings (it addressed the
  user by name), so factory agents inherit personal instructions. shortcut: agents load the operator's user-scope CLAUDE.md
  and settings; the container runtime (clean HOME) removes it.
- No `--dangerously-skip-permissions` or other bypass flag anywhere.

## Threat model (host runtime)

Containment on the host detects a buggy or over-eager agent. It is not a guarantee against a deliberate adversary
running as the same user. After every dispatch and gate run, and before every commit and trust check, `task` compares
the shared repository's config, hooks and `info/`, every ref, the sandbox tree, a sha256 manifest of the whole trusted
base worktree, both worktrees' HEAD and the task worktree's `.git` file with what it recorded at setup. Its own git
calls ignore hooks, fsmonitor, global and system git config, and use an explicit git dir per worktree. Any difference
escalates.

Knowingly deferred to the container runtime of a later slice: a descendant that calls `setsid`, network access and
`git push` with keychain credentials, writes anywhere outside the sandbox and the run dir, tampering with the journal and
reports, object-store tampering, interference with other same-user processes. The gate run has a timeout (`timeout_s`);
the gates child honours the user's global and system git config, so a gate is worker-influenced code that `verify` only
checks afterwards.
