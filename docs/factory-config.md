# Factory config reference

Every key `specter-run` reads from its config: JSON at `~/.specter-run/config.json`, or the file `--config` names.
Start from `orchestrator/config.example.json` (host runtime) or `orchestrator/config.container.example.json` (container
runtime and platform mode). `orchestrator/config.py#load_config` reads the file: an unknown key prints a warning and is
ignored, a bad value exits 2 naming the key. `tests/docs_check.py` (G4) fails when this table and the code disagree on
a key, a top-level or `organize.*` default, or a `a..b` range. A Default of `-` means none: the key is optional and off.

| Key | Default | Range | What |
|---|---|---|---|
| `runtime` | `"host"` | `host` or `container` | Where agent dispatches and gates run. `container` needs `container_allowed` and `CLAUDE_CODE_OAUTH_TOKEN` in the environment; platform mode needs it. |
| `container_allowed` | - | a string `<YYYY-MM-DD> <who>` with a real date | The recorded OK for the container runtime: when and who approved it. |
| `timeout_s` | `2700` | `60..14400` | Seconds one agent dispatch or one gate run may take; in a box `timeout` also ends it at `timeout_s + 30`. |
| `max_dispatches` | `7` | `1..7` | Agent runs per task: the pass list, the build round, two fix rounds and three reviews. Retries do not count. |
| `max_agents` | `1` | `1..3` | Tasks of one feature that may run at once (v090 slice 3). `plan` prints the first batch, ready tasks whose Touches do not overlap; the organizer's task loop runs that batch at once, each task on its own clone of the sandbox, cut to the members whose boxes, one toolchain install and one gate round fit the Docker VM's memory (`box_memory`). Above 1, every task run gets `--batch` and its PR carries no tick; the organizer ticks merged tasks when the story closes (v490). |
| `runners` | required | `planner`, `builder` and `inspector` | One runner per role. The retired names `runners.generator` and `runners.reviewer` are read as `builder` and `inspector` for one release. |
| `runners.planner` | required | an object | The last fix round and every manager seat; must be a deep model for a seat to run. |
| `runners.builder` | required | an object | The build round and the first fix round. |
| `runners.inspector` | required | an object | The pass list and the review; its model must differ from the builder's. A review whose risk label asks for a deeper tier than this model runs this `cmd` on `runners.planner.model` (which must reach that tier and differ from the builder's, else the run halts as `decision`). |
| `passlist_model` | - | a full model id, not `runners.builder.model` | Unset: the pass list runs on `runners.inspector`. Set: the pass list's model only: the inspector's command with its `--model` swapped (a command with none halts as a decision). Reviews keep `runners.inspector` and the tier rule. For a trial of a cheaper pass list (#656 P2). |
| `runners.<role>.cmd` | required | a non-empty list of strings | The agent command; the prompt goes on stdin. On the host it may not hold `Bash`, `bypassPermissions` or `--dangerously-skip-permissions`. |
| `runners.<role>.model` | required | a full model id like `claude-opus-5-5` | Must equal the `--model` in `cmd` when `cmd` names one; the PR's reviewer line and the family check read it. |
| `runners.<role>.report` | `"file"` | any | Accepted and ignored: a report is always a file. |
| `runners.<role>.env_pass` | `[]` | a list of environment variable names | Variables the runner may inherit beyond `PATH`, `HOME`, `LANG` and `TERM`. With a platform it may not name a GitHub token variable. |
| `box_image` | `"specter-box:0.2"` | an image reference, no leading dash | The agent box image (`orchestrator/container/Dockerfile`). |
| `gate_image` | - | an image reference, no leading dash | The gate container's image; none means `box_image`. |
| `box_memory` | `"4g"` | a string like `4g` or `512m` | Memory of each box and gate container; above `max_agents: 1` it also sets how many tasks of a batch fit the Docker VM. |
| `box_cpus` | `2` | above 0, up to 64 | CPUs of each agent box. |
| `gate_cpus` | = `box_cpus` | above 0, up to 64 | CPUs of each gate container. `tests/gates.sh` shards G3 and G6 only at 4 or more; more than the VM has makes `docker run` fail. |
| `gate_docker` | `false` | `true` or `false` | Each gate run gets its own rootless Docker daemon in a sidecar (`orchestrator/gatebox.py#sidecar`), for Testcontainers and compose gates; Gates rows may then name `docker`. Needs `runtime: container` and a `gate_image` with the docker CLI (`specter-gate:0.2`). |
| `gate_cache` | - | a Docker volume name (`[a-z0-9][a-z0-9_.-]{1,63}`), not `specter-box-m2`, `specter-jdk`, `specter-node` or a run's name | The project's own gate dependency cache (`orchestrator/depcache.py`): `m2/` (Maven's `~/.m2` with the wrapper's distributions) and `npm/` (`~/.npm`). Every gate mounts it read-only and copies it into HOME; without `gate_docker` it also sets `npm_config_offline` and `MAVEN_ARGS=--offline`. Needs `runtime: container`. None: no cache is mounted. |
| `preflight` | - | a non-empty list of strings | A command (for example `["docker", "info"]`) run once with the gates' environment before the first dispatch; a non-zero exit halts `preflight`. |
| `egress_allow` | `["api.anthropic.com"]` | 1 to 10 lowercase DNS names | The only names a box may reach, on port 443, through the egress relay (`orchestrator/egress.py#allow`). |
| `box_refuses` | `[]` | up to 20 globs like `*.sh`; `*` crosses `/`, so no `**/` prefix, and not `*` alone | Paths the box's account refuses to write, beyond CI workflows (`orchestrator/workspace.py#box_refused`): a managed `ask` rule that a headless run cannot answer. A task whose Touches name one is a by-hand task: the spec PR and `plan` say so, and its run halts `box-path` before any dispatch. |
| `queue` | - | `{"owner": "<login>", "project": <number>}` | The GitHub Project the board's Project board pane shows (`orchestrator/board_queue.py#queue_of`). |
| `platform` | - | an object | Platform mode for `task --plan`; none keeps every run offline (`orchestrator/platform_gh.py#parse`). |
| `platform.repo` | required | `owner/name` | The repository the bot pushes to and posts on. |
| `platform.token_cmd` | required | a non-empty list of strings | A command (no shell, 30 s, run from an empty directory) that prints one installation token. |
| `platform.bot` | required | a login | The bot's login. |
| `platform.maintainers` | required | a list of logins | Who may release a hold: only their removal of the `specter:escalated` label counts; closing the labelled issue or PR keeps the hold. A bot PR closed without merge starts afresh only when one of them closed it and deleted its branch. |
| `platform.remote` | - | a URL or path, no leading dash | Where to push instead of `https://github.com/<repo>.git`. |
| `platform.bot_user_id` | - | a positive integer | The bot's GitHub user id, so commits are attributed to `<bot>[bot]`; without it they are `specter-run@localhost`. |
| `organize` | - | an object | Settings of `orchestrator/organize.py`. |
| `organize.story_usd` | `15` | `1..200` | The USD budget of one story, checked before every agent run of it, so it is passed by at most one run (`orchestrator/spend.py#refuse`). At the budget the story waits. |
| `organize.day_usd` | - | a number from 1 to 1000 | The USD limit of one UTC day over every journal on this host, all repositories. Needs `--max-budget-usd` on every runner. |
| `organize.month_usd` | - | a number from 1 to 10000 | The same for one UTC calendar month. |
| `organize.more_usd` | `3` | `1..200` | What each `specter:more-budget` label a maintainer adds to a picked issue adds to that story's budget. |
| `organize.pick_label` | `"specter:pick"` | a label that starts with `specter:pick` | The label this factory picks by; an issue that carries two such labels is skipped. |
| `organize.control_issue` | - | an issue number | The issue whose `specter:stop` label stops every run, and where `orchestrator/control.py` keeps the status comment. |
| `organize.status_issue` | - | an issue number | Where the story-end digest is posted; none means the picked card (`orchestrator/organize.py#main`). |
| `organize.final` | - | an object | Turns the final step on (`orchestrator/final.py`): the factory proves, reviews and marks a finished story's PR ready. None: it stops at the filled draft. |
| `organize.final.proof` | required | a non-empty list of strings, the first an absolute path | The host's command that runs the check: `<command> <repo dir> <base sha> <head sha> <check file> <out dir>`. Its exit: 0 the check fails at the base and passes at the head, 1 it fails at the head, 3 it already passes at the base; anything else, or `timeout_s`, is a broken command. PNG files it leaves in the out dir become the story's pictures. |
| `organize.final.proof_guide` | - | an absolute path | A text file that tells the check's author how a check for this project is written. None: a Playwright test that reads `BASE_URL`. |
| `organize.final.checks` | `[]` | a list of names | GitHub check runs that must have succeeded at the story's tip. The App needs the permission Checks: read, and `platform.token_cmd` the last argument `checks` (`orchestrator/app-token.sh`). |
| `organize.final.checks_wait_min` | `60` | `1..1440` | Minutes after the story's own gates that a running or missing check is waited for, or one that GitHub skipped, cancelled or never started. |

## Environment

Read from the operator's shell, never from the config:

- `CLAUDE_CODE_OAUTH_TOKEN`: the model credential for `runtime: container`, passed to the box by name only;
  `orchestrator/config.py#load_config` exits 2 when it is unset, except for `organize.py --survey` and `--dry-run`, which
  dispatch no agent.
- `SPECTER_EGRESS_WAIT_S`: seconds a container task waits for the egress relay's ready line (default 10, range above 0 up to
  300); a bad value halts `infra` before anything is made (`orchestrator/egress.py#start`).
- `SPECTER_APP_KEY_FILE` and `CREDENTIALS_DIRECTORY`: where `orchestrator/app-token.sh` finds the GitHub App's key off the
  Keychain, a chmod-600 PEM file or a systemd unit's credentials folder; `orchestrator/platform_gh.py#mint` hands both to
  `token_cmd`, paths only, never the key.
- `SPECTER_BOX_GONE_S`: seconds a killed box may take to stop before the run halts (default 5, range 0 to 300; any other
  value keeps 5). A shorter wait only halts sooner (`orchestrator/core.py#_box_kill`); the selftest sets 0.5.

## Runner notes

The headless `claude` CLI as probed on 2026-11-29 (claude 2.1.332), the record behind the runner configs:

- Print mode: `claude -p` reads the prompt on stdin. `--model <full id>`, `--permission-mode acceptEdits`,
  `--allowedTools Read Edit Write Glob Grep` (variadic, so keep it last), `--output-format stream-json --verbose` (without
  `--verbose` print mode refuses stream-json; probed 2026-11-30 in `specter-box:0.2`). Its last line is the same result object
  `json` prints; the lines before it carry every tool call and result.
- Lean runners (v263, #664): the examples add `--tools <the --allowedTools list, comma-separated>`, `--disable-slash-commands`
  and `--strict-mcp-config`, so a dispatch is offered only its tools (no WebSearch, WebFetch, ScheduleWakeup or Monitor), no
  skills and no MCP servers. Without them each first turn wrote about 6k more tokens, and builders could sleep. Add the
  three flags to an existing config by hand; a runner that needs a new tool names it in both lists.
- The runner's `model` key must equal the `--model` (or `--model=`) in its `cmd`, when `cmd` names one: the PR's
  `reviewer:` line and the inspector-differs-from-builder check read `model`.
- Auth: on macOS the CLI reads its login from the Keychain, found through `HOME` plus **`USER`**. With only the default
  allowlist (no `USER`) it prints `Not logged in`; `LOGNAME` alone does not help. So `config.example.json` sets
  `env_pass: ["USER"]`. On Linux it reads `~/.claude/.credentials.json` through `HOME`; `USER` does no harm there. No API key or token variable is needed or passed. Never print or log a credential.
- Print mode denies, it does not prompt: `Bash` (even `ls`) is denied under that allowlist and listed in
  `permission_denials` of the JSON result. The agents get file tools only; the orchestrator runs the gates.
- The result object reports tokens (`usage.input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`,
  `output_tokens`) and `total_cost_usd`; it lands in `<report>.stdout`. A stderr line about enterprise-blocked claude.ai
  MCP servers is harmless noise in `<report>.stderr`.
- Probed 2026-11-29: under that allowlist the agent can Read and Write files outside its cwd, both under `/private/tmp` and
  under `~/.specter-run/`. No `--add-dir` is needed for the report path or `{basewt}`.
- Known limit: the headless agent loads the operator's user-scope `~/.claude/CLAUDE.md` and settings (it addressed the
  user by name), so factory agents inherit personal instructions. shortcut: agents load the operator's user-scope CLAUDE.md
  and settings; the container runtime (clean HOME) removes it.
- No `--dangerously-skip-permissions` or other bypass flag anywhere.
