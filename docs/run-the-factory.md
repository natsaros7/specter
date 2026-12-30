# Run the factory on your repository

How specter's factory runs on a GitHub repository, from onboarding to the story PR. An agent does every step here when it is
told "onboard <repo>" or "run <story> on <repo>". The maintainer does four things: set the goal, approve the spec, decide the
escalations, and merge the story PR. The worked example is `natsaros7/url-shortener`. What the factory does inside a run is in
[how it works](how-it-works.md); every config key is in [factory-config.md](factory-config.md).

The factory runs on macOS, with its secrets in the Keychain and Docker in Colima, and on Linux (Ubuntu 24.04, a VPS for
instance), with plain Docker and its secrets in files only the factory's user can read. Where a step differs, it gives both.
On Linux only the gates have run so far (bare Ubuntu 24.04): no task run has yet read its secrets from the key files or a
systemd credential end to end.
Start it from a Claude Code session in a specter checkout with one line: *"Follow docs/run-the-factory.md: onboard
<owner>/<repo>"*.

Four one-time steps need the maintainer's own login, and the agent asks for each when it gets there: create the factory's
GitHub App (step 3 below), create the Claude token (`claude setup-token`) and store it (step 4), store the App's private
key (step 3; `orchestrator/app-token.sh`'s header says how), and answer GitHub's password or 2FA prompt when the agent
installs the App on a repository.

The agent works with the maintainer's `gh` login (an admin of the repository) and these placeholders: `<specter>` a specter
checkout on `main` (`git pull --ff-only`; it drives every run, so it stays on `main`), `<owner>/<repo>` the repository,
`<run>` a folder for the run's notes and config.

## Before the first run (once per machine)

1. Docker. On Linux it is the system service: `sudo systemctl enable --now docker`, with the factory's user in the `docker`
   group; the state folder (`~/.specter-run`) and the checkouts sit on the host's own disk, so nothing below about mounts
   applies. On macOS it is Colima; the agent starts the VM when it is down, outside its own process tree, so that a restart
   ending the agent's session does not end the VM mid-run (#782): `python3 -c "import subprocess; subprocess.Popen(['colima',
   'start', '<profile>'], start_new_session=True, stdin=subprocess.DEVNULL, stdout=open('$HOME/.specter-run/colima-start.log',
   'w'), stderr=subprocess.STDOUT)"` (macOS has no `setsid`: `colima` gets its own session and launchd as parent). Then it
   checks `colima status <profile>` every 10 s, for at most 5 minutes, until it exits 0; past that, the start failed: the
   agent reads `~/.specter-run/colima-start.log` and reports it as an environment failure. A plain `colima start` from the
   session can go down with it. The Docker VM shares
   `~/.specter-run` (the factory's state folder) read-write: the containers write only under `~/.specter-run/work/<run-id>/`.
   With Colima, the `mounts` list in `~/.colima/<profile>/colima.yaml` shows it. The checkouts (`<specter>`, the sandbox, the
   second clone) can live anywhere.
2. The agent box image, once per Docker profile, from `<specter>`: `docker build -t specter-box:0.2 orchestrator/container`
   (the tag is `box_image` in the config). Without it the first dispatch fails with `Unable to find image`. A repository
   that pins its JDK in a root `.sdkmanrc`, or whose gates need Docker (Testcontainers, compose), also needs
   `specter-toolchain:0.2` and `specter-gate:0.2` from `orchestrator/container/gate.Dockerfile`, `"gate_image":
   "specter-gate:0.2"`, and for Docker `"gate_docker": true` (both need `"runtime": "container"`). The run installs the pinned
   JDK once into the `specter-jdk` volume. The build commands are in step 1 of the
   [container runtime](../orchestrator/README.md#container-runtime-trial), the keys and what `gate_docker` opens up in
   [factory-config.md](factory-config.md). The box itself has no Docker and reaches only the `egress_allow` hosts: its builder
   compiles and tests only from what its build cache already holds, and otherwise writes the code and leaves the build to the
   gates (#759).
3. The factory's GitHub App, the bot. The maintainer creates it once, in the browser: Settings, Developer settings,
   GitHub Apps, New. Repository permissions: Contents, Pull requests and Issues, each read and write (the three
   `orchestrator/app-token.sh` asks for; Checks, read-only, too for `organize.final.checks`). Uncheck Webhook. On the App's page, note the App ID (`<app id>` below) and
   generate a private key (`.pem`). On macOS, store it in the Keychain as `app-token.sh`'s header says, then delete the file.
   On Linux, keep it as a file only the factory's user reads, `install -d -m 700 ~/.specter-keys && install -m 600 <key>.pem
   ~/.specter-keys/factory-app.pem`,
   and name it in the run's environment, `SPECTER_APP_KEY_FILE=~/.specter-keys/factory-app.pem` (under systemd,
   `LoadCredential=<key item>:<path>` in the unit does the same; `app-token.sh` refuses a key file that is a symlink, another
   user's, or has any group or other permission or an ACL). The
   App's bot login is `<app slug>[bot]`. Then it is installed on the repository. The maintainer's `gh` login can't add a repository to the
   App (the API wants a GitHub App user token), so the agent does it in the maintainer's browser with Claude in Chrome: it opens
   `https://github.com/apps/<app slug>/installations/new` (the Configure page when the App is already on the account), picks
   "Only select repositories", adds `<repo>` and saves; the maintainer answers a password or 2FA prompt if GitHub shows one.
   `onboard.py` (below) then checks that the App can read the repository. `orchestrator/app-token.sh` mints the bot's tokens
   (contents, pull requests and issues write) from that key; the key never goes on argv or into the output. The
   installation id (`<installation id>` below) is the number at the end of the installation's Configure page address.
4. A Claude login for the box: the agent reads the token in the same command that starts a run, never printing it:
   `CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s <item> -w) python3 ...` on macOS (the first read can raise
   the Keychain dialog; the maintainer allows it once), `CLAUDE_CODE_OAUTH_TOKEN=$(cat ~/.specter-keys/claude-token) python3
   ...` on Linux, the file written once by the maintainer, who pastes the token `claude setup-token` printed into
   `(umask 077; mkdir -p ~/.specter-keys; cat > ~/.specter-keys/claude-token)` and ends with Ctrl-D
   (`orchestrator/config.py#load_config` exits 2 without it).

## Onboard a repository ("onboard <repo>")

1. The agent writes `<run>/config.json` from `<specter>/orchestrator/config.container.example.json`:
   - `platform.repo`: `<owner>/<repo>`.
   - `platform.token_cmd`: `["sh", "<specter>/orchestrator/app-token.sh", "<app id>", "<installation id>", "<key item>",
     "<repo>"]`, absolute paths; `<key item>` is the Keychain item or the systemd credential's name (with
     `SPECTER_APP_KEY_FILE` set it is not read), and the last argument is the repository's name without the owner.
   - `platform.bot`: the App's bot login; `platform.bot_user_id`: its user id
     (`gh api 'users/<app slug>[bot]' --jq .id`), or the factory's commits are not attributed.
   - `platform.maintainers`: the logins whose approvals and hold releases count.
   - `container_allowed`: the date and who approved running agents in containers.
   - `organize.story_usd`: the cost cap of one story. For a factory nobody watches also `organize.day_usd`, `organize.month_usd` and
     `organize.control_issue` (below, An unattended factory).
2. From `<specter>`: `python3 orchestrator/onboard.py <owner>/<repo> --config <run>/config.json` (`--dry-run` first to see
   what it would create). It checks that the App can read the repository and prints the install link when it cannot (the agent
   then installs the App, step 3 above, and runs it again). It stops with a `FAIL actions` line when the repo's CI could hand a
   factory branch a secret or a write token: change the settings it names and run it again. Then it creates any missing `specter:*` label and any of the four
   rulesets. It is idempotent. Details: [Onboard a repo](../orchestrator/README.md#onboard-a-repo-onboardpy).
3. The agent turns on merge commits (`gh api -X PATCH repos/<owner>/<repo> -F allow_merge_commit=true`): the merge bar
   merges with a merge commit only.
4. The agent installs or upgrades the kit (`sh <specter>/install.sh <checkout>`), opens a PR with it and merges it with the
   maintainer's login (`gh pr merge <n> --merge --admin`: the default branch's rulesets let only an admin merge) before the first run,
   because until it lands the default branch has no `.specs/kit/scripts/` for the factory to run. The factory runs the
   repository's own `.specs/kit/scripts/` at the base: the gates (`orchestrator/gatebox.py#argv`), the guarded paths
   (`tiers.py`) and the merge bar (`tests/live/factory/line.py#merge_cmd`); its preflight stops on a kit contract it cannot
   drive. The setup must be complete ([GO.md](../GO.md)): a Gates table of non-interactive commands in
   `.specs/steering/spec-rules.md`, and `python3 .specs/kit/scripts/spec_lint.py` passes.
5. A repository whose gates fetch dependencies (Maven, npm) under `"runtime": "container"`: the agent sets `"gate_cache":
   "specter-<repo>-cache"` in the config and fills it from a checkout of the default branch: `cd <src> && python3
   <specter>/orchestrator/specter_run.py --config <run>/config.json cache` (`--ref <sha>` for a commit the maintainer trusts;
   never a commit a task run produced). The fill is the one networked gate run; every gate after it reads a copy of the cache
   offline. Fill again when a lock file (`pom.xml`, `package-lock.json`, `.nvmrc`) changes on the default branch (the journal's
   `dep_cache` row says `stale`) or when a run holds on `gate cache miss`. A root `.nvmrc` with one exact version gives the gate
   that Node (`specter-toolchain:0.2`). A frontend build that fetches at build time (web fonts, telemetry) fails offline: turn
   the fetch off in the build or vendor the asset. Details: [factory-config.md](factory-config.md), `gate_cache`.

## Prepare a story

1. The maintainer sets the goal. The agent opens one issue for the story, the card, with the maintainer's login: a `Spec:`
   line counts only in a card a login in `platform.maintainers` wrote (`orchestrator/organize.py#feature`).
2. The spec: with a line `Spec: <feature>` in the card's body, the factory runs that spec from the default branch; it needs
   `Status: In progress` in requirements.md (`orchestrator/core.py#status_fail`). Without the line, the factory's spec station
   writes the spec as a PR. Either way the maintainer approves the spec: by merging the spec PR, or by the PR that brought
   the spec to the default branch. A spec PR has three answers: merge it to approve, submit a "Request changes" review to send it back
   (the factory revises the spec on the same PR, at most twice; a third request holds the story for you), or close it to stop.
3. No task issues: the factory reads `tasks.md` at its base. A task is ready when each of its `after:` tasks is ticked or
   its task PR merged, and at once with `after: none`; a task without `after:` waits for every lower-numbered open task
   (`orchestrator/core.py#ready_tasks`). With `max_agents` above 1, ready tasks whose design Touches do not overlap run at once. A last task whose line
   names the story PR and whose `after:` lists every other task is not run (`orchestrator/task_loop.py#story_task`).
4. Before the run the agent checks the spec from the sandbox (below), `cd <src> && python3
   <specter>/orchestrator/specter_run.py --config <run>/config.json plan <feature>`, which prints `preconditions: ok` and
   the `ready:` tasks, and lists the holds a past run left, each of which stops its task:
   `gh issue list -R <owner>/<repo> --label specter:escalated --state all`, and the same with `gh pr list`.

## Run a story ("run <story> on <repo>")

The agent makes two plain clones of the repository at `origin/<default branch>` (`main`, `master` or any other name) with clean trees: the sandbox `<src>`, where the factory
works, and `<clone>`, from which the merge bar runs; `<clone>` may be neither `<src>` nor a worktree of it
(`tests/live/factory/line.py#check_clone`). Before each start of the driver, and before `plan`, it moves both to the tip:
`git -C <x> fetch -q origin && git -C <x> checkout -q --detach origin/<default branch>` for `<src>` and `<clone>`; the driver refuses a
`<clone>` whose `HEAD` is not `origin/<default branch>`, and the default branch moves at every spec merge. It labels the card `specter:pick` with the maintainer's login: only a pick by a
login in `platform.maintainers` counts (`orchestrator/organize.py#picked`).

First open the control room, so the maintainer can watch the run: from `<specter>`, `python3 orchestrator/specter_run.py
serve --detach`, then `http://127.0.0.1:8765/` in a browser. It listens on 127.0.0.1 only; on a remote host, open a tunnel
from your own machine first, `ssh -N -L 8765:127.0.0.1:8765 <host>`, and use the same address. It opens on the stories: what waits on
you, what is worked on now, what finished today, each with its five stations, their times and costs. Open a story for its tasks, and
a task's **Tool calls and replay** for its run: the floor of stations, and a trace that puts each agent's tool calls on a time axis. Drag
the playhead to replay; `/?run=<run-id>` opens a finished run. **Stop the line** halts the line. `serve --stop` ends it. Details: [control room](../orchestrator/README.md#control-room-serve).

![The control room on synthetic runs: the floor of stations, a task at Build in fix round 1, and the trace with its playhead](overview/screenshots/08-control-room.png)

To watch from a phone or any browser without a tunnel of your own, give the control room [a web address](#watch-from-any-browser) once.

Then start the driver, from `<specter>`:

```sh
python3 tests/live/factory/line.py --config <run>/config.json --sandbox <src> --clone <clone>
```

The driver runs until every picked story waits on a person or one is on a hold (a story only the maintainer can move is passed
by for the next pick: organize's last line `next-pick: --past <issues>`), and merges each task PR into `orch/<feature>/integration`
(`orchestrator/prepare.py#integration`) at the bar. The agent starts it again at each wait point: after the pick, after the
spec merge, after a released hold. A task that changed a gate script or toolchain pin it names (`scripts/`, `mvnw`,
`.sdkmanrc`) ends on a draft task PR for the maintainer (`orchestrator/publish.py#hold`): the agent tells the maintainer,
who reads the diff, marks the PR ready and merges it into the integration branch, and the next start goes on. Driver details: [the driver's README](../tests/live/factory/README.md).

To rerun or debug one task, the agent uses any open issue as the plan issue `<N>` (the factory posts its plan and escalation
comments there and reads its `specter:stop` label, `orchestrator/platform_gh.py#start`), detaches `<src>` at `origin/<default branch>` or
at the integration branch's tip once it exists (`orchestrator/prepare.py#precheck` refuses any other `HEAD`), and runs
`python3 orchestrator/specter_run.py --config <run>/config.json task <feature> <n> --sandbox <src> --plan <N>` from
`<specter>`. After exit 0 it merges the task PR at the bar from a clone of the PR's base:
`python3 .specs/kit/scripts/merge_bar.py <pr> --repo <owner>/<repo> --specs .specs --skip-track`.

## Watch from any browser

The control room answers on the factory host only. With a small web server and a name of your own, it gets an address such as
`https://factory.example.com` that opens after a GitHub sign-in, for the logins you name and nobody else. You can look, not steer:
**Stop the line** is refused there. The factory host opens no port. It keeps an SSH tunnel to the web server, and that tunnel's key can do
nothing else there.

You need a Linux web server with systemd, SSH, Docker with its compose plugin, Python 3 and ports 80 and 443. It may run other sites
already. The factory host needs Linux with systemd and Docker, and a control room that runs (`serve`) unless the address shows one repository.

1. **Name.** Point an `A` record at the web server.
2. **Sign-in.** On GitHub, Settings, Developer settings, OAuth Apps, register an app with the callback `https://<address>/oauth2/callback`.
3. **Settings.** Copy `orchestrator/remote/remote.env.example`, fill it in, and put the same copy on both servers. It holds no secret. Copy
   the folder `orchestrator/remote/` to the web server too.
4. **Key.** Factory host: `sudo ./factory.sh key <env file>` prints the tunnel's public key. Save it in a file on the web server.
5. **Web server.** `sudo ./web.sh setup <env file> <key file>`. If a Caddy container already runs there, name it in `PROXY_CONTAINER`, mount
   `SITES_DIR` in it and add `import /etc/caddy/sites/*.caddy` to its Caddyfile first. Otherwise `setup` starts one.
6. **Secret.** `sudo ./web.sh login <env file>` asks for the app's client ID and secret. Type the secret there yourself and nowhere else.
7. **Tunnel.** Factory host: `sudo ./factory.sh start <env file>`.
8. **Check.** Open the address signed out, then signed in, then with a GitHub account that isn't on the list: only the second may show stories.

**More projects.** An address without `REPO` shows every repository of the factory. To give one project its own address and its own logins, make a
second file with another `NAME`, `ADDRESS`, `ROOM_PORT` and `VIEW_PORT`, and with `REPO`. Each address needs its own OAuth app.

What lands on each server, why, and the upkeep: [the web address](../orchestrator/remote/README.md).

**Changes.** Each script is safe to repeat. After an edit to the file, run `setup` and `start` again. A sign-in lasts 7 days, and it can
outlive a login's removal from `GITHUB_USERS`: run `login` again to end every session. `remove` on both hosts takes the address away and leaves the others.

| You see | Look at |
|---|---|
| 502 after signing in | on the factory host, `systemctl status control-room-<NAME>-tunnel control-room-<NAME>-view`, then whether `serve` answers |
| 500 after GitHub | `docker logs control-room-<NAME>-login` on the web server; "missing github user" means a login that isn't on the list |
| a certificate error | the DNS record, then the Caddy container's log |
| the tunnel's key is refused | `FACTORY_IP`, and an `AllowGroups` rule in the web server's sshd settings, which the scripts don't change |

## After a run

- **The story PR.** The organizer opens and fills a draft story PR from the integration branch to the default branch. The agent reviews it
  and marks it ready (with `organize.final` the factory does both, below); the maintainer merges it. The merge bar refuses a PR into the default branch, and the rulesets let only
  admins update the default branch. `main_bar.py`, the one-command bar into the default branch, runs the Gates rows where
  it runs, so it is not for the story PR: the factory gates the story's tip in the gate container
  (`orchestrator/operations.py#tip_gates`).
- **After the story PR merges.** The next `organize` run skips the story and prints `story #<card>: done`, naming the cleanup
  the bot may not do (it never closes an issue or deletes a branch). The agent does it with the maintainer's login: it closes
  the card with a comment linking the story PR (`gh issue close <card> -R <owner>/<repo> --comment "Done in #<story PR>."`)
  and deletes the merged story branches from `<clone>` (`git -C <clone> push origin --delete orch/<feature>/integration`, and
  `orch/<feature>/spec` when a spec PR made one), each only when `git -C <clone> merge-base --is-ancestor origin/<branch>
  origin/<default branch>` holds after `git -C <clone> fetch -q --prune origin`: a branch with commits past its merge stays, for the maintainer. A branch the platform
  already deleted needs nothing. Then it moves both checkouts to the tip.
- **Holds.** An issue or PR labelled `specter:escalated` holds its task or story, open or closed, until a login in
  `platform.maintainers` that is not the bot removes the label (`orchestrator/resume.py#resume`). Closing it or commenting does
  not release it. The agent brings the maintainer the hold's comment: the reason, the rung and the one next action. On the
  maintainer's decision it removes the label (`gh issue edit <n> -R <owner>/<repo> --remove-label specter:escalated`, or
  `gh pr edit`) with a comment saying why, and starts the driver again.
- **A task finished by hand.** When the maintainer lands an escalated task by hand, the agent settles its escalated run, so it
  leaves Waiting on you on the board: `python3 orchestrator/specter_run.py settle <run-id> --note "landed by hand in #<PR>"`
  from `<specter>`. The run id is the `- run:` line of the escalation's `## Paths`, or the journal's file name. It writes one
  local `settled` line that only the board reads: resume and the `specter:escalated` hold are untouched, and the label is
  released as under Holds (#808).
- **Stop.** `~/.specter-run/STOP`, or the `specter:stop` label on the plan issue (the card, for the organizer), halts before
  the next dispatch and the next write. Removing it lets the next run go on.
- **A limit.** At the story's budget, the day's or the month's limit no agent starts: the run exits 3 and says so in one comment on
  the card, with no hold to release. The next start of the driver goes on once there is budget. To give one story more, a maintainer
  adds the label `specter:more-budget` to its card (each time adds `organize.more_usd`). When the Claude allowance is used up, no agent
  starts for 30 minutes, then 60, then 120, until one succeeds. The amounts are Claude Code's own estimates, not a bill, and a limit
  can be passed by the one run that crosses it.
- **The board.** The control room (above) replays any run whose journal is in `~/.specter-run/journal/`, at `/?run=<run-id>`. `python3
  orchestrator/specter_run.py board --open` writes the same page as a file.
- **What a green run ran.** Each run keeps its agents' files and gate output in `~/.specter-run/runs/<run-id>/dispatch/`. In
  `gate-<n>.out`, each passing row's output (the build's test counts, skipped tests included) sits indented under
  `== <gate>: output ==`, above the `### Gates` block (#770).

## An unattended factory

Set `organize.day_usd`, `organize.month_usd` (both need `--max-budget-usd` on every runner) and `organize.control_issue`, an open issue
nobody works on. Then run `python3 <specter>/orchestrator/control.py --config <run>/config.json` every minute from a timer. While that
issue carries `specter:stop`, no agent starts and nothing is written to the platform, and the timer's next pass ends the running
organizer with its agent. Anyone who can label can stop; only a maintainer's removal of the label lifts it. `control.py` keeps one
comment there: the last check, running, waiting or stopped, and today's and this month's spend. A last check older than about 15
minutes means the host or the timer is down. It ends only runs of the organizer: a task started by hand stops at its next agent run.
The issue is read in `platform.repo`, so on a host with several repositories each config names its own.
Two factories on one repository each need their own `organize.pick_label`.

**The final step.** With `organize.final` the organizer goes on after the story PR is filled, one part per start: the named GitHub checks,
the proof, the review of the whole story by another model than the builder's, then it marks the PR ready and posts one comment on the card that
mentions the maintainers. The maintainer still merges. A finding the factory can fix becomes a task on the story, at most two; after that, and for
a finding in guarded files or a check that never started, the PR stays a draft and the comment says why. A proof that fails goes back to its
author once before it counts as a finding. A commit after ready makes it a
draft again and the step starts over. Each part leaves one comment on the story PR, so a reboot or a limit loses nothing.

The proof command is yours: `organize.final.proof` in [the config reference](factory-config.md). It gets a clone without a remote, and an
environment without the GitHub or Claude token. **The check it runs is written by an agent, so run it in a container that does not mount the
host's home folder**; specter cannot see inside your command. Pictures go to the branch `orch/<feature>/evidence`: the comment and the PR link
them, so deleting that branch breaks the pictures.

## When something goes wrong

- **Exit codes.** `specter_run.py`: 0 done, 1 escalated, 2 bad input, 3 stopped. The organizer adds 4 (a task PR waits for the
  bar); `line.py` exits 1 for a refused merge and 2 for a bad clone, config or PR.
- **Exit 2** prints what to fix: a dirty sandbox, the wrong `HEAD`, a missing label (with the `gh label create` lines), a task
  not ready.
- **The journal.** One JSON line per event in `~/.specter-run/journal/`; a run's files (PR text, dispatches) in
  `~/.specter-run/runs/<run-id>/`. Leftover containers: [container runtime](../orchestrator/README.md#container-runtime-trial).
- **A gate fails with `Connection refused` on a localhost port** (Testcontainers' Postgres or Ryuk, in a re-gate on the Mac):
  Colima's port forward to the Mac lags while another gate container loads the VM. The factory's own gates run in a sidecar
  daemon and do not use that forward. The agent reruns the gate once when no other gate run uses the VM; a second failure on
  a quiet VM is a real red (#782).
- **A factory bug.** The agent files it on specter (`gh issue create -R natsaros7/specter`) with the command, its exit code,
  the journal lines around the failure and specter's commit (`git -C <specter> rev-parse HEAD`), without tokens or private code.

Next: watch a run in the [control room](../orchestrator/README.md#control-room-serve), then read the
[roadmap](roadmap.md) for where the factory goes next.
