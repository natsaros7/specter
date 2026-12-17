# v262 Factory speed: the gate round and the builder stop doing work nobody reads — Requirements

Status: Done 2026-12-18 (one PR to main from perf/factory-speed; the maintainer, 2026-12-17: "act on the findings before
any hardware decision; fix the process ASAP so all stories benefit")
Tracker: #656 (factory performance: measured baseline and levers), #657, #658, #659, #660 (builder self-gating); milestone 0.15.0.
Branch `perf/factory-speed`, one PR into `main` (spec and four fixes as separate commits, gated and reviewed at its head;
the maintainer merges). Size S. Independent of v260 (#648) and v265 (#653): it keeps `gatebox.export` and
`gatebox.argv` callable as v260's tip gate calls them, and v265 builds on the reordered `gates.py#gate_table`.

## Why

Measured on #656 from the journals and a live run, 2026-12-17:

- **The builder runs the whole gate suite itself.** Since e373584 (12-14) every specter-self builder dispatch takes
  830 to 1494 s of wall against 25 to 41 s of model time (runs 9, 10 and 11): it runs `tests/gates.sh` row by row on a
  tar copy, and once (run 10) a backgrounded G6 kept `claude -p` alive for 22 min after the turn ended. The
  orchestrator's gate round then runs the same rows again, and only that round decides.
- **The gate box runs every guard.** The export (`orchestrator/gatebox.py#export`) is a depth-1 fetch with no
  `origin/main`, so `tests/gates.sh` falls back to `guards.py --all`: about 95 mutated runs and 24 baselines, one at a
  time, about 8.6 of run 11's 13.3 min gate round, on a docs-only task. The session's `gates.py --head` selects only
  the guards on changed lines.
- **The gate box reads its tree across the VM boundary.** Rows run on the Mac bind mount; the same four G6 sections
  took 101 s there and 72 s on a copy in the container's `/tmp` (copy: 0 to 1 s).
- **G6 runs unsharded in the gate box.** Only `tests/gates.sh --docker` sets `GATES_PAR=1`; the gate box passes no such
  variable, so the selftest's 31 sections run one after another. Rounds took 800 s at `box_cpus: 2` and 799 s at 6.
- **A cheap red row waits for the slow lane.** `kit/scripts/gates.py#gate_table` starts a `gates_parallel` lane at its
  first member's place, so specter's G4 (seconds) runs after the G3+G6 lane (minutes). Run 9's three rounds were red
  on G4 alone and each paid the full lane first.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V262-01] | **The builder runs its task's checks, not the Gates.** In a container runtime, the builder's run rules (`SHELL_BOX` in `orchestrator/dispatch.py`) SHALL tell the agent to run the tests and checks its task names, not the project's Gates table, `gates.py` or the scripts its rows call, because the orchestrator runs them from a trusted copy after it exits and returns a red run's output; and SHALL tell it never to put a command in the background. The host runtime's rules are unchanged. | G6 section o6: the container prompt carries the new rule and the background rule; the host prompt carries neither. |
| [REQ-V262-02] | **The export knows the task base.** `gatebox.export` SHALL take an optional base: given one, the export SHALL hold the head's commits since the base, plus the base (a local fetch) and `refs/remotes/origin/main` SHALL name the base, so `git merge-base HEAD origin/main` in the export answers the base. Without a base the export SHALL be today's depth-1 export. The task's gate round (`orchestrator/gaterun.py#gate_container`) SHALL pass the task base. | G6 section o7: with a base, the export's tracked files are the head's alone and its merge base with `origin/main` is the base; without one, `origin/main` does not exist. |
| [REQ-V262-03] | **Gate rows run on an in-container copy.** The gate container SHALL copy the export into its own home before `gates.py` runs, inside PREP's lifted file-size window, and run `gates.py` with `--specs .specs` from that copy; the export SHALL be mounted read-only. | G6 section o6: the gate container argv names the export `:ro` and `--specs .specs`; PREP still survives a >10 MB cache under the fake docker and the run reads the copy. |
| [REQ-V262-04] | **G6 uses the box's cores.** Specter's `tests/gates.sh`, run with `GATES_PAR` unset inside a container (`/.dockerenv` present) with at least 4 CPUs, SHALL run as if `GATES_PAR=1` and export it to its rows; a set `GATES_PAR` SHALL win, and a run outside a container SHALL be unchanged. | Evidence in the PR: a gate-box round on run 9's export prints `G6 shard 1/4` to `4/4`; G3 section 34e unchanged and green. |
| [REQ-V262-05] | **Cheap rows run first, and each row says how long it took.** `gates.py#gate_table` SHALL run the rows outside `gates_parallel` first in table order, then the lane; a red row SHALL stop what has not started (the remaining rows, and the lane when the red row is outside it); the block SHALL keep table order and today's wording. Each row SHALL print `<< <label>: exit <rc> in <n>s` to stderr when it ends. | G3 section 34f: a red row after the lane in table order leaves the lane `not run`; a red lane row leaves the rows outside the lane `pass`; the block keeps table order; stderr carries one `<<` line per row run. |
