# Eval 2026-11-29: first orchestrator shadow run (R1) on E2

Orchestrator slice 1 (`orchestrator/specter_run.py`, branch feat/orchestrator-slice-1) driving real Claude agents on
the E2 goal (ORD-152, duplicate OrderCancelled) in a fresh sandbox, gates in the JDK container, `ACME_NETWORK=none`.
The spec (requirements, design, tasks) was the E2 hand run's, set to `In progress` with its tasks unticked, committed
in the sandbox as the maintainer-approved input. `plan` said `preconditions: ok`, `ready: 1` (task 1). Runners:
reviewer (writes the pass list and reviews) claude-opus-5-5, generator claude-sonnet-5-5, planner claude-opus-5-5, all
`claude -p --permission-mode acceptEdits --allowedTools Read Edit Write Glob Grep --output-format json`.
Run: `task ord-152-duplicate-order-cancelled 1`, one run only.

## Result: escalated, in round 0, after 2 dispatches

Reason: `generator exited 0 without a report`. This is a valid result, not retried: the cause is the model's behaviour
under a deliberately narrow allowlist, not an environment fault (the CLI authenticated and ran).

| Field | R1 | E2 by hand (baseline) |
|---|---|---|
| Outcome | escalated, no PR | delivered |
| Fix rounds | 0 (stopped before the first gate run) | 1 (spotless format red) |
| Dispatches | 2 (pass list, generator) | n/a |
| Gates rc, tier, ready verdict | none run, none computed | gates rc 0, tier domain, `ready (6 passed)` |
| Wall time, total | 1 min 3 s (journal 00:58:15Z to 00:59:16Z) | about 2 min 40 s of agent time |
| Wall per dispatch | pass list 24.3 s; generator 34.3 s | n/a |
| Tokens | pass list 4 in, 21.8k cache write, 43.8k cache read, 2.2k out; generator 20 in, 29.1k cache write, 354.9k cache read, 3.7k out | about 74k (generator) |
| Cost reported | USD 0.23 (pass list, Opus) + 0.19 (generator, Sonnet) | not recorded |
| pr.md | none (escalated runs write none; `escalation.md` names a `runs/<id>/pr.md` that does not exist) | n/a |

## What happened

1. The reviewer runner wrote a six-item pass list for task 1. Item 5 requires the new test to be red on today's code,
   with the failing run output recorded as evidence.
2. The generator added `should_publishOneOrderCancelled_when_orderIsCancelledTwice` to `OrderOutboxIT` (26 lines,
   test only, as the task says), then tried to run it: `find ... | xargs cat`, `cat $(find ...)`, `sh scripts/mvnw-docker.sh`
   twice, `./mvnw`. All five `Bash` calls were denied (print mode denies, never prompts). It stopped "rather than work
   around the denial", told the human to run the command, and did not write its report file. The orchestrator
   escalated at once. The generator's work stays in the kept task worktree, uncommitted.
3. Whether a `Write` to the report path (outside the agent's cwd) would also have been denied is not known: the
   generator never tried. The next run should show it.

## Tool denials and permission problems

| Agent | Denied | Count |
|---|---|---|
| reviewer (pass list) | none | 0 |
| generator | `Bash`: read-only `find`/`cat`/`sed` (2), `sh scripts/mvnw-docker.sh` (2), `./mvnw` (1) | 5 |

No credential problem after `env_pass: ["USER"]` (see README, headless CLI section). The only stderr line is the
harmless enterprise "claude.ai MCP servers blocked" warning.

## Tokens and CLI facts

`--output-format json` reports tokens and `total_cost_usd` per dispatch, in `<report>.stdout`. The orchestrator does not
sum them into the journal yet.

## What it shows

- The design splits the work: the agent edits files, the orchestrator runs the gates. The pass list does not know that.
  It asked for red evidence that only a command can produce, so the generator, correctly cautious, asked a human.
- A missing report on exit 0 is an escalation with no retry. With the pass list as written, every task that needs a
  red test would end here.
- Cost and time of the two dispatches were small (about 1 min, about USD 0.42); the baseline's cost is in review and
  fix rounds, which this run never reached.

## What to fix next

1. Pass list prompt (`orchestrator/prompts/passlist.md`): items must be checkable from the diff and the orchestrator's
   gates run, never "run X and record the output". The red check belongs to the orchestrator: run the gates on the
   test-only commit and require rc 1 with the named test failing, then continue to the fix task.
2. Generator prompt: say outright that Bash is unavailable and the orchestrator runs every command; a denied command is
   not a reason to skip the report. Write the report first, then stop.
3. Consider a bounded `Bash` allowlist (the gates script only) only if item 1 is not enough; that widens the threat
   model, so it is Nikos's call.
4. Journal: record tokens and cost per dispatch from the runner's JSON, and write `escalation.md`'s gate-output section
   even when no gate ran ("none run").
5. Do not name a `pr.md` path in `escalation.md` when none exists.
6. Re-run R1 on this goal after 1 and 2 (the second R1 run this task needs).
