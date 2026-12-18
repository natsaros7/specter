# Factory config reference

Every key `specter-run` reads from its config: JSON at `~/.specter-run/config.json`, or the file `--config` names.
Start from `orchestrator/config.example.json` (host runtime) or `orchestrator/config.container.example.json` (container
runtime and platform mode). `orchestrator/core.py#load_config` reads the file: an unknown key prints a warning and is
ignored, a bad value exits 2 naming the key. `tests/docs_check.py` (G4) fails when this table and the code disagree on
a key, a top-level or `organize.*` default, or a `a..b` range. A Default of `-` means none: the key is optional and off.

| Key | Default | Range | What |
|---|---|---|---|
| `runtime` | `"host"` | `host` or `container` | Where agent dispatches and gates run. `container` needs `container_allowed` and `CLAUDE_CODE_OAUTH_TOKEN` in the environment; platform mode needs it. |
| `container_allowed` | - | a string `<YYYY-MM-DD> <who>` with a real date | The recorded OK for the container runtime: when and who approved it. |
| `timeout_s` | `2700` | `60..14400` | Seconds one agent dispatch or one gate run may take; in a box `timeout` also ends it at `timeout_s + 30`. |
| `max_dispatches` | `7` | `1..7` | Agent runs per task: the pass list, the build round, two fix rounds and three reviews. Retries do not count. |
| `runners` | required | `planner`, `builder` and `inspector` | One runner per role. The retired names `runners.generator` and `runners.reviewer` are read as `builder` and `inspector` for one release. |
| `runners.planner` | required | an object | The pass list, the last fix round and every manager seat; must be a deep model for a seat to run. |
| `runners.builder` | required | an object | The build round and the first fix round. |
| `runners.inspector` | required | an object | The review; its model must differ from the builder's. |
| `runners.<role>.cmd` | required | a non-empty list of strings | The agent command; the prompt goes on stdin. On the host it may not hold `Bash`, `bypassPermissions` or `--dangerously-skip-permissions`. |
| `runners.<role>.model` | required | a full model id like `claude-opus-5-5` | Must equal the `--model` in `cmd` when `cmd` names one; the PR's reviewer line and the family check read it. |
| `runners.<role>.report` | `"file"` | any | Accepted and ignored: a report is always a file. |
| `runners.<role>.env_pass` | `[]` | a list of environment variable names | Variables the runner may inherit beyond `PATH`, `HOME`, `LANG` and `TERM`. With a platform it may not name a GitHub token variable. |
| `box_image` | `"specter-box:0.2"` | an image reference, no leading dash | The agent box image (`orchestrator/container/Dockerfile`). |
| `gate_image` | - | an image reference, no leading dash | The gate container's image; none means `box_image`. |
| `box_memory` | `"4g"` | a string like `4g` or `512m` | Memory of each box and gate container. |
| `box_cpus` | `2` | above 0, up to 64 | CPUs of each agent box. |
| `gate_cpus` | = `box_cpus` | above 0, up to 64 | CPUs of each gate container. `tests/gates.sh` shards G3 and G6 only at 4 or more; more than the VM has makes `docker run` fail. |
| `preflight` | - | a non-empty list of strings | A command (for example `["docker", "info"]`) run once with the gates' environment before the first dispatch; a non-zero exit halts `preflight`. |
| `egress_allow` | `["api.anthropic.com"]` | 1 to 10 lowercase DNS names | The only names a box may reach, on port 443, through the egress relay (`orchestrator/egress.py#allow`). |
| `queue` | - | `{"owner": "<login>", "project": <number>}` | The GitHub Project the board's Queue pane shows (`orchestrator/board_queue.py#queue_of`). |
| `platform` | - | an object | Platform mode for `task --plan`; none keeps every run offline (`orchestrator/platform_gh.py#parse`). |
| `platform.repo` | required | `owner/name` | The repository the bot pushes to and posts on. |
| `platform.token_cmd` | required | a non-empty list of strings | A command (no shell, 30 s, run from an empty directory) that prints one installation token. |
| `platform.bot` | required | a login | The bot's login. |
| `platform.maintainers` | required | a list of logins | Who may release a hold: only their label removals, closes and deletes count. |
| `platform.remote` | - | a URL or path, no leading dash | Where to push instead of `https://github.com/<repo>.git`. |
| `platform.bot_user_id` | - | a positive integer | The bot's GitHub user id, so commits are attributed to `<bot>[bot]`; without it they are `specter-run@localhost`. |
| `organize` | - | an object | Settings of `orchestrator/organize.py`. |
| `organize.story_usd` | `15` | `1..200` | The USD budget of one story's task runs. |
| `organize.status_issue` | - | an issue number | Where the story-end digest is posted; none means the picked card (`orchestrator/organize.py#main`). |
