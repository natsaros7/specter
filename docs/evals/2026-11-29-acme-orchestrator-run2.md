# Eval 2026-11-29: second orchestrator shadow run (R1 run 2) on E2

Same goal and setup as [run 1](2026-11-29-acme-orchestrator.md), now on specter `main` at 6c23a03 (PR #102 merged: prompt
fixes, URL-rewrite halt, gates kill guard). Fresh acme-shop sandbox from `sandbox.sh`, the same ORD-152 spec (copied from
run 1's kept base worktree: `In progress`, tasks unticked, committed as `b68bd4e` "approved input"), gates in the JDK
container with `ACME_NETWORK=none`, config `~/.specter-run/config.json` unchanged (reviewer and planner claude-opus-5-5,
generator claude-sonnet-5-5, file tools only). `plan`: `preconditions: ok`, `ready: 1`. Run: `task
ord-152-duplicate-order-cancelled 1`, once, not retried.

## Result: escalated, in round 2, after 4 dispatches

Reason: `gates still red after 2 fix rounds`. The cause is not the agents' work: G1 failed three times in 1 to 2 s with
`unable to resolve docker endpoint: context "colima-ms": context not found`, before Maven started. The orchestrator
runs the gates with an allowlisted environment (`ENV_ALLOW = PATH HOME LANG TERM`, `orchestrator/specter_run.py:115`)
that drops `DOCKER_HOST`. The operator's shell reaches Colima through `DOCKER_HOST`, so the gates child fell back to
`currentContext` in `~/.docker/config.json`, a context (`colima-ms`) whose metadata no longer exists. `docker info` in the
operator's shell passed, so the brief's one-time check did not catch it.

| Field | R1 run 1 | R1 run 2 | E2 by hand |
|---|---|---|---|
| Outcome | escalated, no PR | escalated, no PR | delivered |
| Fix rounds | 0 | 2 (both on an environment fault) | 1 (spotless format red) |
| Dispatches | 2 (pass list, generator) | 4 (pass list, generator, generator, planner) | n/a |
| Gates rc, tier, ready verdict | none run | rc 1, 1, 1 (G1 docker context, G2 to G5 not run); no tier, no verdict | rc 0, tier domain, `ready (6 passed)` |
| Wall time, total | 1 min 3 s | 2 min 26 s (journal 18:27:02Z to 18:29:27Z) | about 2 min 40 s of agent time |
| Wall per dispatch | 24.3 s, 34.3 s | pass list 32.2 s; generator 32.6 s, 17.2 s; planner 47.1 s | n/a |
| Tokens (in / cache write / cache read / out) | pass list 4 / 21.8k / 43.8k / 2.2k; generator 20 / 29.1k / 354.9k / 3.7k | pass list 4 / 22.4k / 43.8k / 2.9k; generator-0 18 / 31.1k / 317.5k / 3.9k; generator-1 8 / 25.2k / 120.7k / 1.8k; planner 12 / 35.3k / 221.0k / 4.7k | about 74k (generator) |
| Cost reported (USD) | 0.23 + 0.19 = 0.42 | 0.246 (pass list, Opus) + 0.195 (generator-0) + 0.131 (generator-1) + 0.421 (planner, Opus) = 0.99 | not recorded |
| Tool denials | reviewer 0; generator 5 (`Bash`) | pass list 0; generator-0 1 (`Bash mkdir -p .../reports`); generator-1 0; planner 0 | n/a |
| Report write outside cwd | not known | worked, all four reports written under `reports/` | n/a |
| pr.md | none | none | n/a |

## What happened

1. The reviewer runner wrote a nine-item pass list (`~/.specter-run/work/20261129T182701-69697/reports/passlist.md`),
   each item decidable from the diff, red evidence left to the orchestrator. Run 1's fix 1 worked. No denials.
2. Generator round 0 added `should_publishOneOrderCancelled_when_orderIsCancelledTwice` to `OrderOutboxIT` (26 lines, test
   only) and wrote `reports/generator-0.md`, saying it had no shell and the red result was unconfirmed. Run 1's fix 2
   worked: it did not stop on the missing shell. One `Bash` call (`mkdir -p` of the reports dir) was denied, harmless.
3. Gate 0 (commit `6620b6a`): rc 1, G1 only, docker context error (`reports/gate-0.out`). Journal:
   `~/.specter-run/journal/20261129T182701-69697.jsonl`.
4. Generator round 1 made no edit, read the gate output, correctly named it a Docker problem and told the orchestrator to
   fix the context (`reports/generator-1.md`). The commit step still ran, as an empty round.
5. Gate 1: same error (`reports/gate-1.out`). The orchestrator spent round 2 on the planner (Opus, 0.42 USD, the most
   expensive dispatch), which found the same root cause, changed no code and listed host fixes
   (`reports/planner-fix-2.md`).
6. Gate 2: same error (`reports/gate-2.out`). Escalated: `escalation.md` in the work dir. Evidence kept at
   `~/.specter-run/work/20261129T182701-69697`.

## What it shows

- Run 1's two prompt fixes held: the pass list asks for nothing a command must produce, and the generator wrote its report
  despite having no shell.
- The report write outside the agent's cwd works, for the generator and the planner.
- The real code path (red test, tier, review, readiness, PR text) was still not reached. Both R1 runs ended before the
  first real gate result.
- Both agent diagnoses of the failure were right, and both were paid for. The orchestrator burned a Sonnet round and an
  Opus round (about 0.55 USD) on a fault no agent can fix.

## What to fix next

1. Gates environment: pass `DOCKER_HOST`, `DOCKER_CONTEXT` and `DOCKER_CONFIG` through to the gates child (or a
   `gates.env_pass` list in config), or the Colima socket will never be found when the operator relies on `DOCKER_HOST`.
   `ENV_ALLOW` is shared by gates, `ready` and tier children (`orchestrator/task.py:203,224,256`); decide per child.
2. Preflight before the first dispatch: run `docker info` with the exact gates environment and escalate at once on failure
   ("environment: container runtime unreachable"), with no dispatch spent. More generally, a gate whose output matches a
   known infrastructure failure (docker endpoint, cannot connect) must escalate as an environment fault and not consume
   fix rounds or a planner dispatch.
3. Skip the generator dispatch when the previous round's gate output contains no code failure, and do not commit an empty
   round (round 1 was a no-op generator and an empty commit).
4. Journal: record tokens and `total_cost_usd` per dispatch from `<report>.stdout`; `escalation.md` lists gate outputs but
   not tokens or cost. Cost today is only visible by opening four JSON files.
5. Operator host: the stale `currentContext` `colima-ms` in `~/.docker/config.json` is a local fault to clean up
   (`docker context use colima`); not done here, as the brief fixed the setup.
6. Third R1 run once 1 and 2 land, expecting the first real gate result (red test commit, rc 1 with the named test failing,
   per run 1's fix 1) and a full pass through to `pr.md`.
