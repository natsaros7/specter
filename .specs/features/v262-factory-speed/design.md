# v262 Factory speed — Design

## Approach ([REQ-V262-01] to [REQ-V262-05])

- **Builder rules** ([REQ-V262-01]): `SHELL_BOX` drops the "run a git gate on a copy without `.git`" advice and says:
  run your task's tests and checks; don't run the Gates (the table, `gates.py`, the scripts its rows call); the
  orchestrator runs them from a trusted copy and a red run comes back; never background a command, give it a timeout.
- **Export with a base** ([REQ-V262-02]): `export(sandbox, head, dest, base=None)`. With a base: count `base..head` in
  the sandbox and fetch head and base at that depth plus one (a local fetch, under a second for specter), then
  `update-ref refs/remotes/origin/main <base>`. v260's tip gate calls `export(owned, tip, dest)` and keeps today's
  export, so the story tip still proves every guard (`gates.sh` falls back to `--all` there).
- **Copy in** ([REQ-V262-03]): PREP copies `.` (the export, the container's workdir) to `$HOME/gates-tree` while the file
  size limit is lifted, `cd`s there and runs `gates.py --specs .specs`. The export mount becomes `:ro`; what a row
  writes goes with the container (the gate output stays the record, as today).
- **Sharding** ([REQ-V262-04]): `tests/gates.sh` sets `GATES_PAR=1` when it is unset, `/.dockerenv` exists and `nproc`
  is 4 or more, and exports it. The session's `--docker` path already passes it.
- **Order and seconds** ([REQ-V262-05]): `gate_table` runs plain rows first (stop at the first red), then the lane
  (all of it, as today), then prints the block in table order. `execute` prints `<< label: exit N in Ns` to stderr.

## Decisions

- No-progress stop (#133): out of this story. o4's red fixtures repeat the same output, so it reshapes the red-path
  tests, and after these fixes a doomed round costs minutes, not 14.
- `gate_env` config key for the shard variable: not now. `tests/gates.sh` decides from inside the container, so the live
  config needs no edit; a key comes when another repo's gates need one.

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Builder leaves the Gates to the round | 13 to 25 min per builder dispatch | more red handovers; cheap with the new order |
| Task-base `origin/main` in the export | guards and the release check see the task's own change | a guard whose marker is unchanged but whose test weakened is proved at the story tip only, as in the session today |
| Copy in, `:ro` export | about 1.4x on the selftest; the export cannot be written | a red row's files are gone with the container |
| Plain rows first | a red cheap row costs seconds | a plain row may not read a lane row's output (lanes already may not share writable paths) |

## Tests

o6 (container prompt, gate argv, PREP under the fake docker), o7 (export with and without a base), 34f (order, stop,
`<<` lines). Evidence in the PR: one gate-box round on run 9's export with the new argv, timed.

## Rollout / rollback

Kit: `gates.py` on upgrade. Orchestrator: next run. Specter's `tests/gates.sh`: next gate run of a tree that has it.
Rollback: revert the commit; no state, no config.

## Tasks

### Task 1
- **Touches:** `orchestrator/dispatch.py`, `orchestrator/tests/sections/container.sh`

### Task 2
- **Touches:** `orchestrator/gatebox.py`, `orchestrator/gaterun.py`, `orchestrator/tests/sections/container.sh`, `orchestrator/tests/sections/gates.sh`, `orchestrator/README.md`

### Task 3
- **Touches:** `tests/gates.sh`

### Task 4
- **Touches:** `kit/scripts/gates.py`, `tests/sections/quality.sh`
