# #135 measurement part: journal-evidence notes

Branch feat/journal-evidence (stacked on feat/escalation-brief), commit f1a9a25 (rebased onto 97905f8; was 61e2ab4). Not pushed. Rebase: 2 conflicts in task.py (read_report, run_task except), both kept with kind=; gates re-run green.
Evidence: https://github.com/natsaros7/specter/tree/evidence/135 (commit 9ffeef6).

## What changed
- `task.py`: `run_setup()` event at the start of `setup()` (before task_start); `read_stdout()` replaces `read_usage()` and
  returns (usage, tools) from json or stream-json stdout; `tools` event per dispatch; `keep()` copies reports/ (prompts,
  stdout, stderr, gate-N.out, preflight.out) and each outbox report to runs/<id>/dispatch/, 2 MB cap, via `_open_regular`
  (O_NOFOLLOW, O_NONBLOCK, regular files only), on green, stop and escalation. `read_report` reuses `_open_regular`.
- `specter_run.py`: config dict carries `path`.
- `board_model.py` / `board_view.py`: per-run `models` from run_setup, config.json fallback.
- Example configs: `--output-format stream-json --verbose`.
- `fakes/stream.sh`, selftest o10, README "What a run records".

## Tool-use source: stream-json
Probed in specter-box:0.1 (claude 2.1.332), no token: `-p --output-format stream-json` exits 1 without `--verbose`; with it,
the init line prints and the last line is the same result object `json` prints (usage, total_cost_usd, permission_denials).
So stdout we already capture holds the tool calls: no extra mount, no box change. The transcript under the box HOME would need
a mount out of the box (or a copy before `--rm`), so it was rejected.
The Bash rc comes from the tool_result text: the CLI binary builds `Exit code ${code}` first on an error (strings in
/usr/local/bin/claude). Not verified on a real authenticated run.

## Gates
`sh tests/gates.sh --docker`: G1 0, G2 0, G3 0, G4 0, G6 0 (overall rc 0). G5 not run (no examples/acme-shop change).
A bare host `sh orchestrator/selftest.sh` hit the 600 s timeout in o5 (host scanners); the docker run is the record.

### Retro notes
- Went well: probing the real CLI in the box without a token settled the format (stream-json needs --verbose; result line identical), before any code.
- Went wrong: ran the host selftest without a Bash timeout and it overran to rc 124 at 600 s; the memory already said gates go in Docker.
- Went wrong: the first o10 draft required a sha for `specter`, which the docker gate (no .git in the copy) cannot give; caught by reading gates.sh before running it.
- Improve: the tool_result shape (is_error + "Exit code N") rests on binary strings, not a real run; R1's first run should confirm one `tools` event against its stdout copy in dispatch/.

## Fix round (Opus review at f1a9a25)
Rebased onto feat/escalation-brief 73fffae (one conflict in board_view.py: kept the live tick and the per-run models):
a5515e3, then f04fea8 fix(orchestrator): review fixes. All 10 items done; o10 extended first and seen red
(the NAME=value secret was in the journal). Gates --docker: G1 0, G2 0, G3 0, G4 0, G6 0. Evidence regenerated at f04fea8 (da473c1).
- Went well: the review's probe made the forgery case a 3-line unit check.
- Went wrong: a scripted replace duplicated the heredoc's closing line in selftest.sh; `sh -n` caught it before a run.
