# line.py: the organizer's hand driver

`line.py` drives `orchestrator/organize.py` on one repository until every picked story waits on a person. How to onboard a repository,
write the config, prepare a story, release holds and stop a run: [`docs/run-the-factory.md`](../../../docs/run-the-factory.md).
This page holds only what is specific to the driver, with that guide's placeholders: `<specter>`, `<run>` and the sandbox `<src>`.

## What it does

Run it from a specter checkout on `main`:

```sh
python3 tests/live/factory/line.py --config <run>/config.json --sandbox <src> --clone <clone>
```

It runs `organize.py` for the oldest card a maintainer labelled `specter:pick`. Each time organize exits 4 (a task PR waits for
the bar), it runs the repository's own installed merge bar, `.specs/kit/scripts/merge_bar.py` of `<clone>`
(`tests/live/factory/line.py#merge_cmd`), on that PR as the caller's `gh` login, then runs organize again. Any other exit ends
it. organize gets the run's environment names (the box token, every runner's `env_pass`), never a platform token.

## The clone

`<clone>` is a second clone of `platform.repo` (its origin that repository, or `platform.remote`), at `origin/<default branch>`
with a clean tree, and neither `<src>` nor a worktree of it. `tests/live/factory/line.py#check_clone` checks this before
organize runs and again before each merge; a failure exits 2.

## Exit codes

organize's own: 0 waiting on a person or nothing picked, 1 held, 2 bad input, 3 stopped. And:

- 1: a refused merge, or a merge bar exit 3 whose `--audit` still fails after five tries 30 s apart. The task PR gets a comment
  and `specter:escalated`, and one line goes on the picked issue, so the organizer holds that task.
- 2: a bad `--clone` or `--config`, or a PR that is not an open `orch/<feature>/task-<n>` PR into its integration branch.

It never retries a hold. The agent starts it again at each wait point: the pick, the spec merge, a released hold. A card that
names only guarded paths gets one bot comment and is skipped before any spend (`orchestrator/operations.py#card_guarded`):
the factory does not build that change.

## Recording an eval run

For a run that gets a report in `docs/evals/`, also:

1. `touch <run>/START` before the first call; after the run, sum the cost of the journals newer than it:

   ```sh
   python3 -c 'import json,sys
print(round(sum(json.loads(l).get("total_cost_usd",0) for f in sys.argv[1:] for l in open(f) if "\"usage\"" in l),2))' \
     $(find "$HOME/.specter-run/journal" -name '*.jsonl' -newer <run>/START)
   ```
2. Re-gate each delivered task PR at its head with the repository's own Gates and record each rc. The factory's green is not
   the bar: a PR green there and red here halts the run.
3. Time each review, from the moment the maintainer opens the PR to the approve or request changes, in `<run>/review-times.txt`.
4. Write the report: the holds, the rung times, the cost and the re-gate rcs. Name the repository only when it is public.
