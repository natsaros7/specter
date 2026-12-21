# Run the factory on your repository

How to run specter's factory on your own GitHub repository, from onboarding to the story PR you merge. Do the first part once
per repository, the rest once per story. The worked example is `natsaros7/url-shortener`. What the factory does inside a
run is in [how it works](how-it-works.md); every config key is in [factory-config.md](factory-config.md).

Placeholders: `<specter>` a specter checkout on `main` (`git pull --ff-only`; it drives every run, so stay on `main`),
`<owner>/<repo>` your repository, `<run>` a directory for the run's notes and config.

## Before you start

1. Docker, or Colima on macOS. Build the agent box image once per Docker profile, from `<specter>`:
   `docker build -t specter-box:0.2 orchestrator/container` (the tag is `box_image` in the config). Without it the first dispatch
   fails with `Unable to find image`. A repo that pins its JDK in a root `.sdkmanrc`, or whose gates need Docker
   (Testcontainers, compose): also build `specter-toolchain:0.1` and `specter-gate:0.2` from
   `orchestrator/container/gate.Dockerfile` and set `"gate_image": "specter-gate:0.2"`; for Docker add `"gate_docker": true`
   (both need `"runtime": "container"`). The run installs the pinned JDK once into the `specter-jdk` volume. The build
   commands are in step 1 of the [container runtime](../orchestrator/README.md#container-runtime-trial), the keys and what
   `gate_docker` opens up in [factory-config.md](factory-config.md).
2. Paths the Docker VM can see. `<specter>`, the sandbox `<src>` and the second clone `<clone>` must all sit under a path the
   VM mounts; read-only is enough. `~/.specter-run/` must be mounted writable: the containers write only under
   `~/.specter-run/work/<run-id>/`. With Colima, check the `mounts` list in `~/.colima/<profile>/colima.yaml`. A safe place
   for everything is `~/.specter-run/runs/<run>/`. If the VM cannot see `<specter>`, the egress relay's script
   (`orchestrator/container/egress_relay.py`, bind-mounted by `orchestrator/egress.py#start`) arrives as an empty directory
   and the relay dies.
3. A GitHub App of your own: the factory's bot. `orchestrator/app-token.sh` asks for contents, pull requests and issues write,
   and its header says how to keep the App's private key in the macOS keychain, never in a file.
4. A Claude login for the box: `export CLAUDE_CODE_OAUTH_TOKEN=...` in the shell that starts a run, never in a file
   (`orchestrator/core.py#load_config` exits 2 without it).
5. `gh`, logged in as a maintainer of the repository: the merge bar and the hold releases run as you.

## Onboard the repository (once)

1. Install the App on the repository (the App's settings page, Install App). Note its installation id.
2. Allow merge commits on the repository: the merge bar merges with a merge commit only.
3. Create the four labels; `orchestrator/prepare.py#precheck` and the organizer stop on a missing one:

   ```sh
   for l in specter:pick specter:escalated specter:follow-up specter:stop; do gh label create "$l" --repo <owner>/<repo>; done
   ```
4. Copy specter's four rulesets ("main: PR and 1 approval", "bot writes only orch/*", "main: only admins update", "tags: admins
   only"; the admin role, id 5, bypasses each). They keep the bot on `orch/*` branches and `main` in admins' hands:

   ```sh
   for id in $(gh api repos/natsaros7/specter/rulesets --jq '.[].id'); do
     gh api repos/natsaros7/specter/rulesets/$id \
       --jq '{name,target,enforcement,conditions,rules,bypass_actors:[{actor_id:5,actor_type:"RepositoryRole",bypass_mode:"always"}]}' |
       gh api -X POST repos/<owner>/<repo>/rulesets --input -
   done
   gh api repos/<owner>/<repo>/rulesets --jq length   # prints 4
   ```
5. Install or upgrade the kit: `sh <specter>/install.sh <your checkout>`, then commit and merge it. The factory runs your
   repository's own `.specs/kit/scripts/` at the base: the gates (`orchestrator/gatebox.py#argv`), the guarded paths
   (`tiers.py`) and the merge bar (`tests/live/factory/line.py#merge_cmd`). An old kit runs old rules; upgrade with every release.
6. Finish setup ([GO.md](../GO.md)): `.specs/steering/spec-rules.md` needs a Gates table of non-interactive commands, and
   `python3 .specs/kit/scripts/spec_lint.py` passes.
7. Write `<run>/config.json` from `<specter>/orchestrator/config.container.example.json`:
   - `platform.repo`: `<owner>/<repo>`.
   - `platform.token_cmd`: `["sh", "<specter>/orchestrator/app-token.sh", "<app id>", "<installation id>", "<keychain item>",
     "<repo>"]`, absolute paths; the last argument is the repository's name without the owner.
   - `platform.bot`: the App's bot login; `platform.bot_user_id`: its user id
     (`gh api 'users/<app slug>[bot]' --jq .id`), or the factory's commits are not attributed.
   - `platform.maintainers`: the logins that may approve specs and release holds.
   - `container_allowed`: the date and who approved running agents in containers.
   - `organize.story_usd`: the cost cap of one story's task runs.

## Prepare a story

1. Write the spec in `.specs/features/<feature>/` on `main`: requirements, design and tasks, `Status: In progress` in
   requirements.md (`orchestrator/core.py#status_fail`). Or let the organizer write it (below).
2. No task issues are needed: the factory reads `tasks.md` at its base. A task is ready when its `after:` tasks are ticked; a
   task without `after:` waits for every lower-numbered open task (`orchestrator/core.py#ready_tasks`). The organizer leaves
   you the last task when its line names the story PR and its `after:` lists every other task (`orchestrator/task_loop.py#story_task`).
3. Check it from a plain clone of your repository (`<src>`, below):
   `cd <src> && python3 <specter>/orchestrator/specter_run.py --config <run>/config.json plan <feature>` prints
   `preconditions: ok` and the `ready:` tasks.
4. List the holds a past run left; each one stops its task (see After a run):
   `gh issue list -R <owner>/<repo> --label specter:escalated --state all` and the same with `gh pr list`.

## Run it

Make `<src>`, a plain clone of your repository with a clean tree; it is the sandbox the factory works in. Every task PR goes into
`orch/<feature>/integration` (`orchestrator/prepare.py#integration`), which the first task creates at `main`.

**The organizer (a whole story).** Open an issue for the story and label it `specter:pick` from a maintainer login
(`orchestrator/organize.py#picked`). With a line `Spec: <feature>` in its body, written by a maintainer, it runs that spec from
`main`; without one, the spec station writes the spec as a PR, and you approve it by merging that PR. Make a second clone
`<clone>` at `origin/main`, neither `<src>` nor a worktree of it (`tests/live/factory/line.py#check_clone`), then run from
`<specter>`:

```sh
python3 tests/live/factory/line.py --config <run>/config.json --sandbox <src> --clone <clone>
```

It runs until the story waits on you or on a hold, and merges each task PR at the bar as you. Run it again at each wait point:
after the pick, after you merge the spec PR, after you release a hold. Driver details: [the driver's README](../tests/live/factory/README.md).

**One task.** Use any open issue as the plan issue `<N>`: the factory posts its plan and escalation comments there and reads
its `specter:stop` label (`orchestrator/platform_gh.py#start`). Detach `<src>` at `origin/main`, or at the integration branch's
tip once it exists (`orchestrator/prepare.py#precheck` refuses any other `HEAD`), then from `<specter>`:

```sh
python3 orchestrator/specter_run.py --config <run>/config.json task <feature> <n> --sandbox <src> --plan <N>
```

After exit 0, merge the task PR at the bar from a clone at its base:
`python3 .specs/kit/scripts/merge_bar.py <pr> --repo <owner>/<repo> --specs .specs --skip-track`. Fetch `<src>` before the
next task.

## After a run

- **The story PR.** The organizer opens and fills a draft story PR from the integration branch to `main`. Review it, mark it
  ready and merge it yourself: the merge bar refuses a PR into the default branch, and the rulesets let only admins update `main`.
- **Stop.** `touch ~/.specter-run/STOP`, or the `specter:stop` label on the plan issue (the picked issue for the organizer),
  halts before the next dispatch and the next write. Delete the file or remove the label to go on.
- **Holds.** An issue or PR labelled `specter:escalated` holds its task or story, open or closed, until a login in
  `platform.maintainers` that is not the bot removes the label (`orchestrator/resume.py#resume`). Closing it or commenting does
  not release it. Read its comment first: it names the reason, the rung and the one next action. Then
  `gh issue edit <n> -R <owner>/<repo> --remove-label specter:escalated` (or `gh pr edit`), with a comment saying why.
- **The board.** `python3 orchestrator/specter_run.py board --open` draws the runs, their costs and what waits on you.

## When something goes wrong

- **Exit codes.** `specter_run.py`: 0 done, 1 escalated, 2 bad input, 3 stopped. The organizer adds 4 (a task PR waits for the
  bar); `line.py` exits 1 for a refused merge and 2 for a bad clone, config or PR.
- **Exit 2** prints what to fix: a dirty sandbox, the wrong `HEAD`, a missing label (with the `gh label create` lines), a task
  not ready.
- **The journal.** One JSON line per event in `~/.specter-run/journal/`; a run's files (PR text, dispatches) in
  `~/.specter-run/runs/<run-id>/`. Leftover containers: [container runtime](../orchestrator/README.md#container-runtime-trial).
- **A factory bug.** File it on specter (`gh issue create -R natsaros7/specter`) with the command, its exit code, the journal
  lines around the failure and specter's commit (`git -C <specter> rev-parse HEAD`). Leave out tokens and private code.
