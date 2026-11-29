# orchestrator

`specter_run.py` runs a spec's tasks through planner, generator and reviewer agents (Claude only, reviewer on a
different model than the generator). It is not installed: `install.sh` copies nothing from this directory.

Config is JSON at `~/.specter-run/config.json` (or `--config`), journal in `~/.specter-run/journal/`, and a file
`~/.specter-run/STOP` halts the run before the next dispatch. `max_dispatches` (default 7, range 1 to 7) caps agent runs per
task: the pass list, three generator or planner rounds and three reviews. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped.
`plan` works. `task <feature> <n> --sandbox <dir>` (code in `task.py`) runs the pass list, generator rounds and gates in
worktrees under `~/.specter-run/work/<run-id>/`, then the tier label, a review by the reviewer runner in a separate
detached worktree of the head, readiness (`ready.py`) and the PR text. Gate failures and review blockers spend the same
fix-round counter (generator, generator, planner); gates run again before every re-review. When `ready.py` says ready,
the branch `orch/<feature>/task-<n>` is pushed to `<sandbox>.git` (a local bare remote, created if absent) and nothing
else is: exit 0, `pr.md`, `advisories.md` and the journal stay in `~/.specter-run/runs/<run-id>/`, the worktrees and work
dir go. On escalation (exit 1) everything is kept and `escalation.md` is written in the work dir. Every kit script
(tiers, sort_diff, ready) runs from the base worktree as an isolated child.

Fake runners in `fakes/` are POSIX sh: they read the prompt on stdin and take the report path from its
`REPORT: <path>` line. Runner stdout/stderr land beside the report as `<report>.stdout` and `<report>.stderr`.

Runners are killed by process group (also when the orchestrator is interrupted); a descendant that calls `setsid`
escapes, which needs the container runtime of a later slice. `env_pass` lists the variable names a runner may inherit.

Selftest (gate G6): `sh orchestrator/selftest.sh`; `ORCH_SELFTEST_ONLY=o1` runs one section.

## Threat model (host runtime)

Containment on the host detects a buggy or over-eager agent. It is not a guarantee against a deliberate adversary
running as the same user. After every dispatch and gate run, and before every commit and trust check, `task` compares
the shared repository's config, hooks and `info/`, every ref, the sandbox tree, a sha256 manifest of the whole trusted
base worktree, both worktrees' HEAD and the task worktree's `.git` file with what it recorded at setup. Its own git
calls ignore hooks, fsmonitor, global and system git config, and use an explicit git dir per worktree. Any difference
escalates.

Knowingly deferred to the container runtime of a later slice: a descendant that calls `setsid`, network access and
`git push` with keychain credentials, writes anywhere outside the sandbox and the run dir, tampering with the journal and
reports, object-store tampering, interference with other same-user processes. The gate run has a timeout (`timeout_s`);
the gates child honours the user's global and system git config, so a gate is worker-influenced code that `verify` only
checks afterwards.
