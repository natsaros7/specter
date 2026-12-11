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
5. Push `HEAD:main` with `git -C <src> push origin HEAD:main`: a fast-forward, never `--force`. The mirror's ruleset (O9, v090 design.md: only the
   maintainer is in the bypass list) makes it an admin push, done by the maintainer or the session on the maintainer's login, never by the factory.
   Then `git -C <src> fetch -q origin && git -C <src> branch -u origin/main`.
6. Check the sandbox is the mirror: `HEAD` equals `origin/main` and `git status --porcelain` is empty. The driver refuses to run otherwise.
7. Do not delete or move the last run's tree: its kept worktrees point into it.

## 2. Plan checks

Run `plan` in the sandbox `<src>` (the specter checkout has no `.specs/kit`, so its preconditions fail) for each feature the run will touch, with the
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
gh issue list -R <mirror> --label specter:escalated --state all --limit 200
gh pr list -R <mirror> --label specter:escalated --state all --limit 200
```

Put each item in the plan's "Holds" table: the item, the task it holds, its owner, and who clears it.

Only removing the label clears a hold. Closing the item or commenting does not (a closed PR or issue with the label still holds), and the next
run's `task --plan` exits 1 on it. Remove it from a `platform.maintainers` login that is not the bot:

```sh
gh issue edit <n> -R <mirror> --remove-label specter:escalated
gh pr edit <n> -R <mirror> --remove-label specter:escalated
```

For a PR the close and the branch delete must come from such a login too. Any other actor makes the next run escalate `unexpected`; that check
runs only when this machine's journal holds the escalation (otherwise the task starts fresh). Add a comment saying why, as the record.
Who may decide is policy, not code: the Board seat clears a board-rung hold, and today that seat is the session acting on the maintainer's login
(`orchestrator/escalation.py`); a maintainer-rung hold is the maintainer's alone. An uncleared hold stays: skip its task or ask.

## 4. Run a task

The organizer's hand driver is `tests/live/dogfood/line.py` (v210). It runs `orchestrator/organize.py` for the card the maintainer
labelled `specter:pick` and, each time a task PR waits, runs the unchanged `merge_bar.py` on it as the caller's gh login. Start it from a
clean `--clone` of the mirror at its default branch's tip, once per wait point (the pick, the spec merge, a cleared hold):
`python3 tests/live/dogfood/line.py --config <run>/config.json --sandbox <src> --clone <clone>`. Its exit code is organize's, except 1 for
a refused merge (the task PR is labelled `specter:escalated`) and 2 for a bad clone or config. It never retries a hold; the maintainer
or the session clears it. The rest of this section is the manual path, for one task without a story: use it to rerun one task or
to debug.

One task per call, serial. The GitHub token comes from the config's `platform.token_cmd`; the driver only exports `CLAUDE_CODE_OAUTH_TOKEN` (the
runtime container needs it), never in this repo. The driver is a short script:
check the STOP file, check `<src>` `HEAD` equals `origin/main`, run
`python3 orchestrator/specter_run.py --config <run>/config.json task <feature> <n> --sandbox <src> --plan <plan issue>`, then append the exit code and wall time
to `<run>/summary.txt`. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped. Never retry a valid escalation inside the run, with one
exception: a task a manager seat released (journal `released`, no maintainer event) is rerun once, at the end of the run.

Stop rule: halt on a write outside `orch/*` and its PRs, issues and comments; an escalation whose kind and rung the plan does not expect; a missed
escalation; a PR green in the factory but red in Docker; a spend over the plan's cap; `touch <run>/STOP` (the driver, between tasks), `touch
~/.specter-run/STOP` (a running task) or the `specter:stop` label.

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

Steps 3 and 4 are independent: port in every case, merge on the mirror only for an in-run dependant.

Trap: a ported PR left open or closed on the mirror blocks later runs. Once specter's tick reaches the mirror's `main` (the next refresh), the
tick counts only if the task's `orch/<feature>/task-<n>` PR is merged: `unmerged()` in `orchestrator/resume.py` lists those PRs in any state and
`orchestrator/prepare.py` refuses every dependant with exit 2 ("ticked prerequisite ... its PR is not merged"). Merging that PR on the mirror
(step 4) is what satisfies it today, so for a task a later run builds on, ask the maintainer to admin-merge it before that run. D1 does not
cover this cross-run case; the fix is in the code (#407).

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
