# #135: journal run setup, tool use, kept dispatch files

One fake green run (host mode) through `specter_run.py task`, same fakes both times (`orchestrator/fakes/stream.sh`
as the Builder: it runs `scripts/check.sh` red, writes the file, runs it green, is denied WebFetch).

- `before-green.txt`: 73fffae (feat/escalation-brief head, the parent). No `run_setup` or `tools` event, no `runs/<id>/dispatch/`, work dir gone.
- `after-green.txt`: f04fea8 (feat/journal-evidence head, after the review fixes; made at that commit, see `specter` in run_setup). `run_setup` first, one `tools` event per dispatch (the Builder's
  Bash calls `ok: false, rc: 1`, then `ok: true`), and `dispatch/` with each prompt, stdout, stderr, report and `gate-0.out`.
- `ev135.sh <orchestrator dir> <fakes dir>`: the script that made both (python one-liners, no jq).
