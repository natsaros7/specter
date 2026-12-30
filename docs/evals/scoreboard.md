# Eval scoreboard

One row per goal for each run of the eval set (`examples/acme-shop/eval/run.sh`, then `scoreboard.py`), newest last. Run
it at a release and after a role card or playbook change. `scoreboard.py` exits 1 when a goal is worse than in the
release above it: delivered before and not now, expected tier and human line met before and not now, or cost more than
doubled. Generated: don't type a row.

| Release | Date | Goal | Delivered | As expected | Fix rounds | Dispatches | Cost (USD) | Wall |
|---|---|---|---|---|---|---|---|---|
