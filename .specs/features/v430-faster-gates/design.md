# v430 Faster gates — Design

## Guards at once ([REQ-V430-01])

`kit/scripts/guards.py#check` makes every mutation first, in the main thread, so a marker that starts no statement is
still exit 2 before anything runs. A thread pool of `guards.py#jobs` workers (1 unless `GUARDS_JOBS` says more: a project opts in once its guards commands keep their state inside the copy) then takes, in order, one run with nothing
removed per selector and one mutated run per guard. A worker takes a free scratch copy or makes one, so at most `jobs`
copies exist. Because every unmutated run is queued first, a mutated run waits only on a run that has started: no
deadlock at any pool size. A mutated run starts at once, then waits for its selector's unmutated result: red kills its
process group, green sets its limit from its own start (`guards.py#finish`).

## G6 beside its guards ([REQ-V430-02])

The G6 row in `tests/gates.sh` starts `guards.py` in the background with its output in a temp file, runs the selftest,
waits, then prints the guards' lines, so the row's last line stays the guards' count. `GUARDS_JOBS` defaults to the
CPUs `tests/gates.sh` computes (the cgroup quota, else `nproc`).

## Lanes first ([REQ-V430-03])

`kit/scripts/gates.py#gate_table` submits the lanes to its pool before the first other row. On a red row it sets
`CANCEL` and sends TERM to every live row's tree; `gates.py#execute` signals a row that registers after that, as it
does for a stop. Each lane's result carries whether `CANCEL` was set when it ended: a late one is dropped and reads `not run`, an earlier one stays. `guards.py#stop` does the same for the guards: it kills every live run's group, no queued run starts after it, and `check`'s cleanup removes the copies.

| Option | For | Against |
|---|---|---|
| A. Lanes first, a red row stops them (taken) | about 6 s off every head; a red cheap row still ends the run in seconds | a lane starts work that a red row throws away |
| B. Rows first, then lanes (before) | no wasted lane work on a red row | the cheap rows' seconds sit before every run |
