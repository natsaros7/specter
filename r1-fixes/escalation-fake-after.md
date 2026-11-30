# Escalation: f task 1

## What happened

- category: gates red after the cap
- round: 2
- dispatches: 4
- cost so far: unknown
- reason:

```text
gates still red after 2 fix rounds
```

## Do this

Edit the spec, not the code: the last red gate (G5 Citations) is a spec check, and the agents cannot edit the spec (guarded). Fix this line, then commit it in the sandbox: FAIL cite features/f/requirements.md: `src/Gone.java:1-2` no such file.

A rerun (`python3 ~/Developer/projects/specter/orchestrator/specter_run.py task f 1 --sandbox <tmp>/cite`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, a build or an IDE: an agent may have planted repo config in it.

## Evidence

Output: gate-2.out

```text
FAIL cite features/f/requirements.md: `src/Gone.java:1-2` no such file
spec-lint --cites: 1 FAIL of 1 citation(s)
GATE FAILED: G5 Citations (exit 1)
```

## Proposed fix (the agents' proposal, unverified)

From the last generator or planner report (outbox/ in the work dir); the agents wrote it, check it before you act on it.

```text
Point the cite at `src/Kept.java:1-2`.

'''
fenced line
'''
```

## Paths

- run: 20261130T093629-71551
worktree: <tmp>/home/.specter-run/work/20261130T093629-71551/task
base worktree: <tmp>/home/.specter-run/work/20261130T093629-71551/base
reports: <tmp>/home/.specter-run/work/20261130T093629-71551/reports

## Gate outputs

- <tmp>/home/.specter-run/work/20261130T093629-71551/reports/gate-0.out
- <tmp>/home/.specter-run/work/20261130T093629-71551/reports/gate-1.out
- <tmp>/home/.specter-run/work/20261130T093629-71551/reports/gate-2.out
