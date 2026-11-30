# Review: f1a9a25 feat(orchestrator): journal run setup, tool use, kept dispatch files (#135)

Scope: `git show f1a9a25` only (parent 97905f8 / #125 reviewed separately). Load assumed: one operator, one task run at a time,
max_dispatches 7 by default, runner stdout and outbox contents worker-controlled.

What this change does: every run now writes a `run_setup` event first (runtime, per-role model, cmd, env names, images, config
path, specter sha). After each dispatch a `tools` event is parsed from the runner's stdout (stream-json: per-tool counts, Bash
commands with ok/rc, denials). The prompts, stdout, stderr, reports and gate outputs are copied into `runs/<id>/dispatch/` on
every outcome, and the example configs switch to `--output-format stream-json --verbose`.

Verdict: fix 1 and 2 first (both small). The rest can be follow-ups.

## Important

### 1. On escalation, the copy into dispatch/ runs before the escalation record (`orchestrator/task.py:765`)
- Problem: `run.keep()` is the first thing in the `except` branch, so it runs before `journal.write("escalated")` and the
  `escalation.md` write. The comment two lines up names the case: "a full disk escalates with evidence". `keep()` can copy
  about 5 MB per dispatch plus 2 MB per gate output (up to ~50 MB at 7 dispatches) into `~/.specter-run/runs/`.
- Failure scenario: 20 MB free, the run escalates on a full disk or a big gate output. `keep()` writes partial copies until it
  hits ENOSPC. It swallows the OSError, then `journal.write("escalated")` or `escalation.md.write_text` raises. Result: a
  traceback, no `escalated` event, no brief. Before this commit the brief would have fitted. The escalation path also keeps
  the work dir, so this copy duplicates evidence that is already there.
- Fix: in the escalation branch, call `run.keep()` after `(run.work / "escalation.md").write_text(text)`. On the stop path and
  the success path keep it where it is. Wrap the call as `try: run.keep() except Exception: pass`, because the globs at
  `task.py:370-371` are outside its own try.
- Closes: the class for this function. The evidence copy can then never come before or mask the outcome record.

### 2. A process in the box can forge the usage line and the tools record (`orchestrator/task.py:138-140`, `152-175`)
- Problem: `read_stdout` takes the last line that parses as `type: result` anywhere in the file. The file is the CLI's stdout,
  and a Bash process inside the box can write to it through `/proc/<claude pid>/fd/1`: same uid, and `--cap-drop ALL` does not
  stop opening a same-uid fd. I did not verify this inside specter-box. A forged line *before* the real result loses, which
  is correct (probe 2). But a forged result line followed by a dangling partial line, with no newline, gets glued onto the
  front of the CLI's real result line, and the forgery wins.
- Repro (scratch copy of f1a9a25, `scratchpad/probe/p.py`): stdout `init\n{forged result, cost 0}\nx{real result, cost 3}\n`
  makes `read_stdout()[0]` return `{'output_tokens': 1, 'total_cost_usd': 0.0}`. The same works for fake
  `tool_use`/`tool_result` pairs: "Bash `sh scripts/check.sh` ok:false rc:1, then ok:true", which is exactly the red-then-green
  fact #135 wants a reader to trust.
- Impact today: measurement only. No gate, budget or verdict reads cost or `tools`. But #135 calls these "executed facts", and
  its item 3 (and the comment's fix 3) will be built next to them.
- Fix: (a) usage comes only from the last non-empty line of the file. If that line is not a result object, `usage = {}` and
  the tools event gets `"stream_ok": false`. (b) In the README "What a run records" section, say that `tools` is reported by
  the box: evidence for a reader, never an input to a verdict. The trusted red-then-green signal is the Foreman re-running the
  test on base in the gate container (#135 comment, fix 3).
- Closes: (a) closes the usage forgery class, because the CLI's result is always the final line. The tools forgery cannot be
  closed from inside the box, so (b) only labels it. Only the Foreman-side rc closes it.

## Minor

### 3. A stream over 32 MB loses the cost without saying so (`orchestrator/task.py:112-113`)
- `_lines` returns `[]` when the file is over STREAM_MAX, so the run gets no usage and no tools at all (probe 3: a 33 MB
  stream with a valid result last gives `({}, {'source': 'none', ...})`). `--verbose` stream-json holds every tool result. A
  long planner session with many 30 KB Bash outputs and Read results can get near that size, while `json` output never did.
- Fix: when the file is oversized, skip the tool parsing but still `seek(size - LINE_MAX)` and parse the last line for usage
  and denials. Add `"truncated": true`. Closes the class, because usage then always comes from the tail. Together with fix
  2(a) it is one small function.

### 4. `counts` has no cap on the number of tool names (`orchestrator/task.py:145-147`)
- `bash` and `denials` are capped at 200, `counts` is not. Probe 4: 50,000 distinct forged names make one 3.2 MB journal line.
  A 32 MB forged stream makes a line of about 20 MB, which every `Journal.write` then makes `board.write` re-read for each
  event of the run.
- Fix: stop adding new keys after 64 and count the rest under `"other"`. Closes the class.

### 5. The kept `.stdout` keeps the head and drops the tail (`orchestrator/task.py:375-378`)
- With stream-json, the interesting part is the end: the last Bash calls and the result line. A Builder session over 2 MB
  keeps the init line and early reads, and loses the result. The `tools` event still has the facts, but the kept file can no
  longer be used to check it.
- Fix: for `*.stdout`, keep the last KEEP_MAX bytes (seek from the end) and put the cut marker first. Fixes this instance.

### 6. `run_setup` copies each runner's argv as is; only the box token's value is redacted (`orchestrator/task.py:191-200`)
- Before this commit no journal event held `cmd`. A config like `["env", "ANTHROPIC_API_KEY=sk-ant-...", "claude", ...]`, or a
  `--settings` JSON with a helper secret, now lands in the journal, in `runs/<id>/journal.jsonl`, and in evidence scripts that
  print `run_setup` verbatim (evidence/135 `ev135.sh` does this). The default configs hold no secret: the token goes by name
  through `-e`, and I checked that no env value is journaled.
- Fix (this instance): mask the value of any `NAME=value` argument and any argument longer than 32 characters with no `/`.
  Fix (class): journal `cmd[0]`, the flags, and a sha256 of the config file instead of the argv values.

### 7. The Bash ok/rc parsing is a guess, tested only against a fake that encodes the same guess (`orchestrator/task.py:158-166`, `fakes/stream.sh`)
- `stream.sh` writes `Exit code N` with `is_error:true` because that is what the parser expects. The evidence is host mode with
  fakes only. Partly verified: in ~11k tool results across 40 local Claude Code 2.1.332 transcripts (interactive, same Bash
  tool), a failed Bash call does carry `is_error:true` and content starting with `Exit code N\n`, and each assistant line holds
  one `tool_use` with no repeated ids. Not verified: the print-mode stream-json output from specter-box, and whether a
  denied call's result text matches.
- Smaller point: a call cut off by a timeout gets no `tool_result`, so its entry has no `ok` key. The README says each command
  has `ok`.
- Fix: put one real `claude -p --output-format stream-json --verbose` transcript from the box, with one failing Bash call, on
  the evidence branch. In the README, say that `ok` is missing when no result came back.

### 8. Disk: dispatch/ is never pruned, and on escalation it copies the kept work dir (`orchestrator/task.py:366-380`)
- Worst case per run: 7 × (prompt + 2 MB stdout + 2 MB stderr + 1 MB report) + 2 MB per gate output, about 50 MB. `runs/`
  has no pruning. On escalation the same files also stay in `work/<id>/`.
- Fix: add a `shortcut:` comment (no pruning; upgrade trigger: `runs/` over N GB, or the first unattended batch). With fix 1,
  it may be simpler to skip the copy on escalation, because the work dir is kept there anyway.

### 9. Tests miss the "every outcome" claim and the keep() safety checks (`orchestrator/selftest.sh` o10)
- o10 covers only a green run. No test checks that an escalated or stopped run has `runs/<id>/dispatch/`, or that `keep()`
  skips a symlinked or FIFO `outbox/<d>/report.md`. A later refactor that drops `O_NOFOLLOW` from `keep()` would pass G6.
- Fix: one escalated fixture (e.g. reviewer `rv.sh` with a blocker until the rounds run out) that asserts `dispatch/` exists,
  and one unit check of `keep()` with `report.md -> /etc/hosts` asserting the file is not copied.

### 10. The evidence was made at the pre-rebase sha (evidence/135 README)
- `after-green.txt` is from 61e2ab4, not f1a9a25. `git range-diff 61e2ab4^! f1a9a25^!` shows only the `kind=` rebase changes
  from #125, so the output still matches the code. The README should name f1a9a25, or state that it is equivalent.

## Checked and fine
- Last result wins over a forged earlier one (probe 2). JSON bomb: `RecursionError` is caught. A huge int raises `ValueError`
  on Python 3.13 and is caught. Each line is capped at 1 MB and the file at 32 MB. A non-dict line is skipped. Ids are
  checked as strings before being used as keys.
- Bash text: whitespace collapsed, C0/C1 and bidi overrides stripped through `escalation.clean`, 200 characters. The journal is
  `json.dumps` with ensure_ascii, and the board uses `esc()` plus the `RAW_LINE` cap. `tools` attaches to the dispatch step,
  and `run_setup` attaches to no step.
- keep(): `O_NOFOLLOW|O_NONBLOCK`, `S_ISREG` on the fd, reads at most `KEEP_MAX+1` bytes, file names chosen by the Foreman, an
  outbox dir that is a symlink is skipped, `dest` sits in Foreman state. Hardlinks are out of reach: a host runner has no
  Bash (BOX_ONLY), and in the box a link across bind mounts fails with EXDEV.
- `run_setup`: written once (one journal per task, `setup()` called once), before `task_start`. Holds env names only, and the
  token value is redacted.
- Board: falls back to config.json when `models` is `{}` (old journals, unreadable stub).
- No behaviour change: `prompts/` untouched. `read_report` keeps the same messages and kinds. Older `json` configs still give
  usage (source `json`). The runner's stdout was never read as a single JSON anywhere else (`report` is always `file`), so the
  stream-json switch is safe for both the report and the usage flow.
- Tests fail on the parent: scratch copy of 97905f8 plus f1a9a25's selftest.sh and fakes/stream.sh,
  `ORCH_SELFTEST_ONLY=o10` gives rc=1 at the `run_setup` assertion ("FAIL: o10: run_setup, tools or the kept dispatch
  files"). The head copy passes o4 and o10 (rc=0).

Lean: no lean findings. The diff is tight. `_open_regular` replaces duplicated open logic in `read_report`.

Not checked: whether a process in specter-box can open `/proc/<pid>/fd/1` of the CLI (finding 2), and real print-mode
stream-json from the box (finding 7). Both need a live container run.

Reviewed at: f1a9a25

---

# Re-review: f04fea8 (fixes on a5515e3, which is f1a9a25 rebased onto 73fffae)

Scope: `git diff a5515e3..f04fea8`. `git range-diff f1a9a25^! a5515e3^!` shows only rebase context. Verdict: CLEAN. Two
non-blocking notes are under "Residual".

Runs:
- Probe `scratchpad/probe/p.py` against a git-archive copy of f04fea8:
  1. Partial-line forge: before `{'output_tokens': 1, 'total_cost_usd': 0.0}`, now `{}`.
  2. Forged line before the real result: the real one still wins (999 / 3.0).
  3. A 33 MB stream: before `({}, none)`, now usage `{999, 3.0}`, `truncated: true`, `counts: null`.
  4. 50k distinct tool names: before 50000 keys and 3.2 MB, now 65 keys and 4.2 KB.
- `ORCH_SELFTEST_ONLY="o4 o10" sh orchestrator/selftest.sh` on that copy: rc=0 ("orchestrator selftest: OK").

| # | Item | Status | How |
|---|---|---|---|
| 1 | keep() before the escalation record | Fixed, class | `_keep(run)` runs after `escalation.md` is written and swallows any Exception. On a stop it runs after the `stopped` event. o10 has a test where keep() raises ENOSPC and checks rc 1, the brief, the `escalated` event and no traceback. |
| 2 | Forged result line | Fixed for usage. tools is labelled | `_stream` parses only the final non-empty line, with a tail read of at most LINE_MAX+2 bytes. A final line over LINE_MAX gives None. `stream_ok` is journaled. The README says `tools` comes from the box and never feeds a verdict. The o10 unit test covers both the glued and the earlier forgery. |
| 3 | Stream over 32 MB loses usage | Fixed, class | Over STREAM_MAX, tool parsing is skipped and usage still comes from the last line, with `truncated` set. Unit test covers it. |
| 4 | `counts` not capped | Fixed, class | NAMES_MAX is 64; the rest go under `other`. `bash_dropped` now uses `nbash`, so it stays right when Bash is folded into `other`. Unit test covers it. |
| 5 | Kept `.stdout` keeps the head | Fixed | A `.stdout` over KEEP_MAX keeps its tail, with the marker first. The `big` fake now writes 2.5 MB to stdout, and o10 checks the marker and that the last line is the result. |
| 6 | argv secrets in `run_setup` | Fixed for this instance, plus a hash | Any `NAME=value` argument is masked. `config_sha256` comes from the exact bytes `load_config` parsed. o10 checks that `API_KEY=sekrit` does not appear. |
| 7 | ok/rc format not verified | Deferred under a shortcut | `ok` starts as None (no result came back). The shortcut comment names R1 as the real-box check. README updated. Acceptable for a measurement-only change. |
| 8 | Disk | Shortcut added | `shortcut:` comment in the keep() docstring with an upgrade trigger. README: "Nothing prunes runs/". |
| 9 | Tests for every outcome and keep() safety | Fixed | o10 adds: an escalated run that keeps `dispatch/`, a unit test where keep() skips a symlinked and a FIFO report and keeps the stdout tail, and the keep()-raises test. |
| 10 | Evidence sha | Fixed | evidence/135 da473c1 is regenerated at f04fea8. Its `run_setup.specter` is `f04fea8dd77…`, and it shows `stream_ok` and `config_sha256`. |

Nothing new broke:
- `load_config` now reads bytes. `json.loads(bytes)` on bad UTF-8 raises UnicodeDecodeError, a ValueError, which goes to the
  same `die("file"...)` branch as before.
- In `_stream`, a one-line file with no newline and size ≤ LINE_MAX+2 is still parsed. A read that starts mid-file and holds no
  newline gives None. Trailing blank lines are stripped first.
- json-mode configs still give usage, now from the final line, which is the only line the CLI prints.
- The NAME=value regex needs the argument to start with an identifier directly followed by `=`. Flags (`-x=`) and prose
  (`Do X=Y`) are left alone, which matches the test's `masked` helper.

Residual, not blocking:
- R1. The README says usage comes "only from the final non-empty line (the CLI writes its result there last)". A box process
  writing in a tight loop can still put a line *after* the real result in the short gap between the CLI's write and tini
  tearing the namespace down. This is a narrow race, and usage feeds no decision. Suggested README addition: "usage, like
  tools, is reported by the box". Docs only.
- R2. Redaction covers only `NAME=value`, so `--api-key=…`, `--flag secret` or a `--settings` JSON with a secret is still
  journaled. `config_sha256` now lets a reader identify the config without needing those values. Fine with the default
  configs; dropping argv values entirely would close the class.

Reviewed at: f04fea8
