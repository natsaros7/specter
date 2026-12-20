# R3 run recipe: runs of specter-run on specter

How a live R3 run (#329) goes on specter itself, from the sandbox to the report. Specter is installed in itself (`.specs/kit`
links to `../kit`), so the factory needs no copy: it pushes to `natsaros7/specter`. Placeholders: `<src>` the sandbox (a plain clone
of specter), `<clone>` the driver's second clone, `<run>` a directory for the run's notes (plan, config, `summary.txt`, `START`,
`STOP`). The plan is a file in `<run>` written before the run starts.

## 1. Prepare the sandbox and the clone

1. In a specter checkout on `main` (`git switch main && git pull --ff-only`), stay on `main` for the whole run: the driver runs that checkout.
2. Check the box image on the Docker profile the run will use (the Colima profile, `DOCKER_CONTEXT` or `DOCKER_HOST` of the shell that
   starts the driver): `docker image inspect specter-box:0.2 >/dev/null`. When it is missing, build it from this checkout:
   `docker build -t specter-box:0.2 orchestrator/container`. A new profile needs this once: each profile has its own images. The tag
   follows `box_image` in `<run>/config.json` (default `specter-box:0.2`); use that tag in both commands. Skipped, the first dispatch
   fails (`Unable to find image 'specter-box:0.2' locally`) and the organizer holds the picked card (`specter:escalated`).
3. `git clone -q git@github.com:natsaros7/specter.git "$(mktemp -d "$HOME/specter-sandbox.XXXXXX")"` makes the sandbox; call its directory
   `<src>`. The link and the in-container rule of `tests/gates.sh` do the rest: no install, no Gates edit.
4. Check specter is set up for the factory: the factory App is installed on it (the App's page, or
   `gh api repos/natsaros7/specter/installation` with the App's JWT) and its four rulesets exist
   (`gh api repos/natsaros7/specter/rulesets --jq length` prints 4). Create the `specter:*` labels once:
   `gh label create <name> --repo natsaros7/specter` for each of `specter:pick`, `specter:escalated`, `specter:follow-up` and
   `specter:stop` (`orchestrator/prepare.py` and `orchestrator/organize.py` stop on a missing one).
5. Write `<run>/config.json` from `orchestrator/config.container.example.json`: `platform.repo` is `natsaros7/specter`,
   `platform.token_cmd` runs `orchestrator/app-token.sh` with the factory App's ids, `"runtime": "container"` and
   `"container_allowed": "<YYYY-MM-DD> <who>"`, and the box token is in the shell's environment (`orchestrator/core.py#load_config`
   exits 2 without them; the orchestrator README, Container runtime). A config copied from a run on an earlier scratch copy gets
   `app-token.sh`'s 4th argument (the repo name) wrong: it is `specter`. Check `platform.maintainers`, the logins that may clear a
   hold on specter. `platform.bot` belongs to the App, so it stays the same when the same App is installed on specter. A config
   written fresh from the example has no `platform.bot_user_id`: set it to the bot's GitHub user id, or the factory's commits come
   out as `specter-run@localhost` and are not attributed (#283).
6. Make the driver's `<clone>`: a second clone of specter, clean at `origin/main`, neither `<src>` nor a worktree of it
   (`line.py` refuses both): `git clone -q git@github.com:natsaros7/specter.git "$(mktemp -d "$HOME/specter-clone.XXXXXX")"`.
7. A kit script run by hand on specter passes `--specs .specs` (`python3 .specs/kit/scripts/<script> --specs .specs ...`): through
   the link its default is the repo root, not `.specs/`.
8. Check the sandbox is clean on specter's `main`: `HEAD` equals `origin/main` and `git status --porcelain` is empty. The driver refuses to run otherwise.
9. Do not delete or move the last run's tree: its kept worktrees point into it.

## 2. Plan checks

Run `plan` in the sandbox `<src>` for each feature the run will touch, with the
run's config, and read the line that says which task is `ready:`:

```sh
cd <src> && CLAUDE_CODE_OAUTH_TOKEN=offline python3 orchestrator/specter_run.py --config <run>/config.json plan <feature>
```

Also check the config loads, and look for tick drift: a task shipped but still `- [ ]` on `main` is offered as ready, so run only the tasks the plan names.
Then `touch <run>/START`, which marks the journals of this run for the cost sum.

## 3. Holds: before the run

An item labelled `specter:escalated` holds its task, open or closed (`task --plan` exits 1 on it). A hold left by an earlier run stops the next
run in seconds, so list every one before the first dispatch:

```sh
gh issue list -R natsaros7/specter --label specter:escalated --state all --limit 200
gh pr list -R natsaros7/specter --label specter:escalated --state all --limit 200
```

Put each item in the plan's "Holds" table: the item, the task it holds, its owner, and who clears it.

Only removing the label clears a hold. Closing the item or commenting does not (a closed PR or issue with the label still holds), and the next
run's `task --plan` exits 1 on it. Remove it from a `platform.maintainers` login that is not the bot:

```sh
gh issue edit <n> -R natsaros7/specter --remove-label specter:escalated
gh pr edit <n> -R natsaros7/specter --remove-label specter:escalated
```

For a PR the close and the branch delete must come from such a login too. Any other actor makes the next run escalate `unexpected`; that check
runs only when this machine's journal holds the escalation (otherwise the task starts fresh). Add a comment saying why, as the record.
Who may decide is policy, not code: the Board seat clears a board-rung hold, and today that seat is the session acting on the maintainer's login
(`orchestrator/escalation.py`); a maintainer-rung hold is the maintainer's alone. An uncleared hold stays: skip its task or ask.

## 4. Run a task

The organizer's hand driver is `tests/live/factory/line.py` (v210). It runs `orchestrator/organize.py` for the card the maintainer
labelled `specter:pick` and, each time a task PR waits, runs the unchanged `merge_bar.py` on it as the caller's gh login. Start it from a
clean `--clone` of specter at `origin/main`, once per wait point (the pick, the spec merge, a cleared hold):
`python3 tests/live/factory/line.py --config <run>/config.json --sandbox <src> --clone <clone>`. Its exit code is organize's, except 1 for
a refused merge (the task PR is labelled `specter:escalated`) and 2 for a bad clone or config, or a PR of another feature or not into its integration branch. It never retries a hold; the maintainer
or the session clears it. A card or task touching `kit/` is guarded on specter (the link's target; `orchestrator/operations.py#card_guarded`):
its hand-off to the maintainer is expected, not a surprise hold. The rest of this section is the manual path, for one task without a story: use it to rerun one task or
to debug.

One task per call, serial. The GitHub token comes from the config's `platform.token_cmd`; the driver only exports `CLAUDE_CODE_OAUTH_TOKEN` (the
runtime container needs it), never in this repo. The driver is a short script:
check the STOP file; fetch `<src>` and check out `origin/orch/<feature>/integration` detached when specter has it, else `origin/main`
(`orchestrator/prepare.py` refuses any other `HEAD`); run
`python3 orchestrator/specter_run.py --config <run>/config.json task <feature> <n> --sandbox <src> --plan <plan issue>`, then append the exit code and wall time
to `<run>/summary.txt`. After an exit 0, merge the task PR into the integration branch at the bar from `<src>` (a clone of the PR's
base): `python3 .specs/kit/scripts/merge_bar.py <pr> --repo natsaros7/specter --specs .specs --skip-track`, record its exit code, then fetch `<src>` again. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped. Never retry a valid escalation inside the run, with one
exception: a task a manager seat released (journal `released`, no maintainer event) is rerun once, at the end of the run.

Stop rule: halt on a write outside `orch/*` and its PRs, issues and comments; an escalation whose kind and rung the plan does not expect; a missed
escalation; a PR green in the factory but red in Docker; a spend over the plan's cap; `touch <run>/STOP` (the driver, between tasks), `touch
~/.specter-run/STOP` (a running task) or the `specter:stop` label.

## 5. After a delivered PR

Decision D1 of v160, amended by v200: a delivered task PR merges into `orch/<feature>/integration` on specter at the bar (section 4),
so an in-run dependant needs no admin merge. The story PR from that branch to `main` is the maintainer's merge (`merge_bar.py` refuses
a PR into the default branch).

1. Re-gate: in a checkout of the PR head, run `sh tests/gates.sh --docker`, and record each gate's rc. The factory's green is not the bar;
   a PR green there and red here halts the run.
2. Review: time it. Note the start (the maintainer opens the PR) and the stop (approve or request changes) in `<run>/review-times.txt`, with the PR
   sections used and whether the diff was opened. R3 measures human review minutes.

An open `orch/` task PR of a ticked prerequisite blocks its dependants (#157): close one that will not merge rather than leave it open;
closed unmerged, it counts (#407).

## 6. After the run

- Cost: sum `total_cost_usd` over the journal files newer than `<run>/START`:

  ```sh
  python3 -c 'import json,sys
print(round(sum(json.loads(l).get("total_cost_usd",0) for f in sys.argv[1:] for l in open(f) if "\"usage\"" in l),2))' \
    $(find "$HOME/.specter-run/journal" -name '*.jsonl' -newer <run>/START)
  ```
- The board: `python3 orchestrator/specter_run.py board` writes `~/.specter-run/board.html`.
- Stop the local container runtime you started and close the plan issue in the report.
- Write the run's report in `docs/evals/`: hold table, rung times, cost, re-gate rcs.
