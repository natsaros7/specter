# R3 run recipe: dogfood runs of specter-run on specter

How a live R3 run (#329) goes, from the mirror to the report. `sandbox.sh` builds the clone; this file is the rest. Placeholders:
`<mirror>` is the GitHub repo the factory pushes to (`owner/name`), `<src>` the sandbox checkout, `<run>` a directory for the run's notes
(plan, config, `summary.txt`, `START`, `STOP`). The plan is a file in `<run>` written before the run starts.

## 1. Build the mirror

1. In a specter checkout on `main` (`git switch main && git pull --ff-only`), stay on `main` for the whole run: the driver runs that checkout.
2. `sh tests/live/dogfood/sandbox.sh "$(mktemp -d "$HOME/specter-dogfood.XXXXXX")"` builds the sandbox from the committed HEAD. Call its directory `<src>`.
3. Point `<src>` at the mirror and fetch: `git -C <src> remote add origin git@github.com:<mirror>.git && git -C <src> fetch -q origin`.
4. The sandbox is a new tree, the mirror's `main` holds the old run's. Merge it with `-s ours` so the push fast-forwards:
   `git -C <src> merge -q -s ours origin/main -m "chore: dogfood sandbox over the last run's main"`.
5. Push `HEAD:main`. The mirror's ruleset (O9: only admins update `main`) makes this an admin push, done by the maintainer or the session,
   never by the factory. Then `git -C <src> fetch -q origin && git -C <src> branch -u origin/main`.
6. Check the sandbox is the mirror: `HEAD` equals `origin/main` and `git status --porcelain` is empty. The driver refuses to run otherwise.
7. Keep the last run's tree (its kept worktrees point into it): rename it before moving the new one into place.

## 2. Plan checks

Run `plan` for each feature the run will touch, with the run's config, and read the line that says which task is `ready:`:

```sh
cd <specter checkout> && CLAUDE_CODE_OAUTH_TOKEN=offline python3 orchestrator/specter_run.py --config <run>/config.json plan <feature>
```

Also check the config loads, and look for tick drift: a task shipped but still `- [ ]` on `main` is offered as ready, so run only the tasks the plan names.
Then `touch <run>/START`, which marks the journals of this run for the cost sum.

## 3. Holds: before the run

An item labelled `specter:escalated` holds its task, open or closed (`task --plan` exits 1 on it). A hold left by an earlier run stops the next
run in seconds, so list every one before the first dispatch:

```sh
gh issue list -R <mirror> --label specter:escalated --state all
gh pr list -R <mirror> --label specter:escalated --state all
```

Put each item in the plan's "Holds" table: the item, the task it holds, its owner, and who clears it. The Board seat clears a hold (with a comment
saying why) unless the escalation's rung was Maintainer, in which case only the maintainer does. A close, a branch delete or a label removal
clears a task only when the newest such event is by a maintainer login (`platform.maintainers`) that is not the bot; the comment is the record.
A hold nobody has cleared stays: skip its task or ask.

## 4. Run a task

One task per call, serial. Mint the token in the driver from your own keychain entry or `token_cmd`, never in this repo. The driver is a short script:
check the STOP file, check `<src>` `HEAD` equals `origin/main`, run
`python3 orchestrator/specter_run.py --config <run>/config.json task <feature> <n> --sandbox <src> --plan <plan issue>`, then append the exit code and wall time
to `<run>/summary.txt`. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped. Never retry a valid escalation inside the run.

Stop rule: halt on a write outside `orch/*` and its PRs, issues and comments; an escalation whose kind and rung the plan does not expect; a missed
escalation; a PR green in the factory but red in Docker; a spend over the plan's cap; `touch <run>/STOP` or the `specter:stop` label.

## 5. After a delivered PR

Decision D1 of v160: a delivered mirror PR always goes to specter as a PR at the bar, and is admin-merged on the mirror only when a later task in the
same run builds on it.

1. Re-gate: in a checkout of the PR head, run `sh tests/gates.sh --docker`, and record each gate's rc. The factory's green is not the bar;
   a PR green there and red here halts the run.
2. Review: time it. Note the start (the maintainer opens the PR) and the stop (approve or request changes) in `<run>/review-times.txt`, with the PR
   sections used and whether the diff was opened. R3 measures human review minutes.
3. Port: open the same change as a PR to specter (fetch the `orch/<feature>/task-<n>` branch from the mirror into a specter branch, or cherry-pick
   it), tick the task, and take it through gates and review at the bar. Each run rebuilds the mirror from specter and merges `-s ours` over the old
   `main`, so a mirror-only merge is lost and specter's task stays unticked.
4. Merge on the mirror: `gh pr merge <n> -R <mirror> --admin`, only if a later task in this run builds on it (`orchestrator/prepare.py` refuses a
   ticked prerequisite whose PR is not merged). Then fetch `<src>` so `HEAD` equals `origin/main`. O9 allows `main` updates only through the admin
   bypass, even with an approval.

Steps 3 and 4 are independent: port in every case, merge on the mirror only for an in-run dependant. Leave the other delivered mirror PRs open or
close them once ported; the maintainer decides.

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
