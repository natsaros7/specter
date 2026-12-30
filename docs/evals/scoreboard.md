# Eval scoreboard

One row per goal for each run of the eval set (`examples/acme-shop/eval/run.sh`, then `scoreboard.py`), newest last. Run
it at a release and after a role card or playbook change. `scoreboard.py` exits 1 when a goal is worse than its last row
here: delivered before and not now, expected tier and human line met before and not now (E5: its stop at the decision),
or cost more than doubled. Delivered means pushed with `ready.py` saying ready: no human checked the code, and E2's task
2 builds on a task 1 nobody reviewed. Generated: don't type a row.

| Release | Date | Goal | Delivered | As expected | Fix rounds | Dispatches | Cost (USD) | Wall |
|---|---|---|---|---|---|---|---|---|
| 0.18.0 | 2026-12-30 | E1 | yes | yes | 0 | 3 | 0.104 | 2 min 4 s |
| 0.18.0 | 2026-12-30 | E2 | yes | yes | 1 | 9 | 0.238 | 6 min 55 s |
| 0.18.0 | 2026-12-30 | E3 | yes | yes | 0 | 3 | 0.256 | 2 min 38 s |
| 0.18.0 | 2026-12-30 | E4 | yes | yes | 1 | 4 | 0.657 | 7 min 24 s |
| 0.18.0 | 2026-12-30 | E5 | n/a | yes | 0 | 0 | 0.000 | 0 min 0 s |
