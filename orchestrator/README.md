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
escapes (host mode; the container runtime kills by container name). `env_pass` lists the variable names a runner may inherit.
The gates child (and `preflight`) also inherits `DOCKER_HOST`, `DOCKER_CONTEXT` and `DOCKER_CONFIG` when set; agents and the
tier and ready children do not. This split is hygiene, not isolation: agent-written gate code reaches the host daemon until the
container runtime (#103). A gate that fails with a known container or runtime fault ("Cannot connect to the Docker
daemon" and similar) escalates at once as `environment (gate output, quoted): '<line>' (gate-N.out)`, with no fix round. The optional `preflight` (a command as a
list, e.g. `["docker", "info"]`) runs once with the gates environment before the first dispatch; a non-zero exit escalates
`environment: preflight failed`. After each dispatch the journal gets a `usage` event (tokens and `total_cost_usd`, read from
the runner's JSON stdout when present); `escalation.md` shows the run's cost so far.

## Factory board

`python3 orchestrator/specter_run.py board [--open]` writes `~/.specter-run/board.html` from the journals (and each escalated
run's `escalation.md`): **Now** (the unfinished run as a step pipeline with elapsed time and cost), **Waiting on you**
(escalations; open PRs when `~/.specter-run/prs.json` exists, the output of `gh pr list --json number,title,url,author`, which
you refresh yourself: the board never runs `gh` or uses the network) and **Runs**. `Journal.write` rewrites it after every event (and
escalation does once `escalation.md` exists); a failure there is swallowed. The page refreshes itself every 5 seconds while a run is
unfinished; a run with no final event for 4 hours reads as stale. Journal text is HTML-escaped.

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

## Container runtime (trial)

Principle: freedom inside the box, strict at the exit. With `"runtime": "container"` each agent dispatch runs in a throwaway
`docker run --rm` and may use Bash and run the tests itself. Everything that decides trust stays on the host in the Foreman:
the gates from the trusted base copy, the invariants (`verify`), the trust-file check, review parsing, the push guard.
`config.container.example.json` is the config; it needs `container_allowed` (a date and who approved it).

1. Build the image (once, and after a version bump): `docker build -t specter-box:0.1 orchestrator/container`. It holds a
   glibc JDK 21, git, python3 and the Claude Code CLI pinned in the Dockerfile (`CLAUDE_VERSION`). No docker CLI, no socket,
   a clean `HOME` (`/home/agent`, so no operator CLAUDE.md or settings).
2. Seed the box's Maven cache once, by copying the gates' cache into the box's own volume. The box never mounts
   `specter-acme-m2` (an agent could plant a jar that the trusted gates would later run), only `specter-box-m2`:
   `docker run --rm -v specter-acme-m2:/from:ro -v specter-box-m2:/to specter-box:0.1 sh -c 'cp -a /from/. /to/'`
   (the volume is created on first use; if it is root-owned, add `--user 0`). Re-seed it when the dependencies change.
3. Set the token in your shell only, from Keychain, never in a file: `export CLAUDE_CODE_OAUTH_TOKEN=$(security
   find-generic-password -s specter-factory-claude -w)`. The Foreman passes it as `-e CLAUDE_CODE_OAUTH_TOKEN` (name only,
   Docker reads the value from its own environment), so it is not on argv, in the config or in the journal. `load_config`
   exits 2 when it is unset.
4. Config keys: `runtime`, `container_allowed`, `box_image` (default `specter-box:0.1`), `box_memory` (default `4g`),
   `box_cpus` (default `2`). The runner `cmd` stays agent-neutral; the Foreman prepends the docker prefix:
   `docker run --rm -i --init --name specter-<run>-<role>-<n> --user <uid>:<gid> --memory .. --cpus .. --pids-limit 1024
   --network bridge --cap-drop ALL --security-opt no-new-privileges -e CLAUDE_CODE_OAUTH_TOKEN <mounts> -w <cwd>
   -v specter-box-m2:/home/agent/.m2 <image> timeout -k 10 <timeout_s+30> <cmd>`. `env_pass` reaches only the docker client,
   never the box (the token goes in by name).
   Mounts, each at the same absolute path, nothing else from the host: `base/` read-only; the `task/` worktree read-write for
   the generator and planner; `review/` and `inputs/` (the review patch) read-only for the reviewer; and one fresh, empty
   `outbox/<dispatch>/` read-write, where the report goes (the prompt's `REPORT:` path). The Foreman's own files (prompts,
   stdout and stderr, gate outputs, `escalation.md`) are in `reports/` and never mounted. The Foreman reads the report with
   `O_NOFOLLOW`, as a regular file of at most 1 MB, and halts when the outbox already exists. The passlist dispatch runs in its outbox.
5. Runner flags for the box (see the example): planner and generator use `--permission-mode bypassPermissions` plus `Bash`
   in the allowed tools; the reviewer stays as in host mode. If the org policy refuses bypass, the fallback is
   `--permission-mode acceptEdits` with `--allowedTools Read Edit Write Glob Grep Bash`. The trial shows which one works.
   A host-mode config that lists `Bash`, `bypassPermissions` or `--dangerously-skip-permissions` is refused.
6. Deadline and kill: `timeout` inside the box ends the agent at `timeout_s + 30` even if the Foreman is gone. On a timeout,
   SIGTERM or Ctrl-C the Foreman runs `docker kill <name>`, then `docker container inspect` must say the box is gone, else the
   task escalates (`still running`) before anything else runs. STOP is only checked between dispatches, so it waits for the
   current one to end. A SIGKILLed Foreman cannot kill the box; the in-box `timeout` is what stops it.
7. Gate scripts: the gates run on the host, so the scripts a Gates row runs are trust files. `scripts/*`, `mvnw`, `mvnw.cmd` and
   `.mvn/*` are guarded (a change halts before any gate), and a Gates row that runs a repo-relative script (`sh X`, `./X`,
   `bash X`, `python3 X`) that is not guarded is refused before the first dispatch. This is a stopgap for both runtimes;
   the real fix is running the gates in a gate container (`gate_image`), tracked in #103. acme-shop's `mvnw-docker.sh` mounts
   `specter-acme-m2` read-only and copies it per run; `ACME_M2_SEED=1` is the one run that fills it.

Isolated: the host filesystem (only the mounts above), the
operator's HOME, config and keychain, the docker socket, the gates' Maven cache, Linux capabilities, memory and CPU. Not
isolated: the network is the open default bridge for the trial, so the agent can reach the internet and the Mac's loopback
services (through the VM's host gateway), and the token lives in its environment. shortcut: open egress, upgrade to an allowlist proxy before any repo beyond the sandbox.
Also not isolated: `specter-box-m2` is shared and writable across runs, so one run can poison the box cache of later runs
(boxes only, never the gates). shortcut: shared box cache, re-seed it per run when that matters. The sandbox repo is not mounted,
so `git` inside the box finds no repository; agents are told not to use it anyway.

## Threat model (host runtime)

Containment on the host detects a buggy or over-eager agent. It is not a guarantee against a deliberate adversary
running as the same user. After every dispatch and gate run, and before every commit and trust check, `task` compares
the shared repository's config, hooks and `info/`, every ref, the sandbox tree, a sha256 manifest of the whole trusted
base worktree, both worktrees' HEAD and the task worktree's `.git` file with what it recorded at setup. Its own git
calls ignore hooks, fsmonitor, global and system git config, and use an explicit git dir per worktree. Any difference
escalates.

Knowingly left to the container runtime (below) in host mode: a descendant that calls `setsid`, network access and
`git push` with keychain credentials, writes anywhere outside the sandbox and the run dir, tampering with the journal and
reports, object-store tampering, interference with other same-user processes. The gate run has a timeout (`timeout_s`);
the gates child honours the user's global and system git config, so a gate is worker-influenced code that `verify` only
checks afterwards.
