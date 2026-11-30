# Review: feat/escalation-brief (#125, layer 1)

Verdict: FIX (Critical 0, Important 6, Minor 8)

What I checked: the full diff `main...HEAD`, all 55 `Halt(` sites in task.py run through `classify`, o9 run clean and with a
planted unmapped reason, and mutations in scratch copies under `scratchpad/rr125/`. Mutation A disables the evidence block,
and o4 fails as it should. Mutation B makes `todo()` return "", and o8 still passes, so that test proves nothing. I also ran
o4 at head and dumped escalation.md to compare with the published evidence files.

Holds up:
- The fence is safe. Each reason or evidence line goes through `clean`, which strips `\n`. `replace("```", "'''")` leaves no
  run of 3 or more backticks, and tildes cannot close a backtick fence.
- The board escapes reason, category and action with `esc()`.
- No secret reaches the brief. The gates env is PATH/HOME/LANG/TERM plus DOCKER_*, and the box token is passed to the box by name.
- gate-N.out is a Foreman file. It is not mounted into the box, and in container mode it is capped at OUT_MAX by
  RLIMIT_FSIZE.
- `escalated` is written exactly once.
- Old journals without `category` render fine (`last.get`, `r.get`). `unreadable_run` carries the keys.
- task.py grows by about 3 lines net, and the new logic lives in its own module.

## Important

### I1. o8's board assertion passes with the board feature removed
- selftest.sh:827-828: `grep -qF 'gates red after the cap' "$W/board.html"` and the same grep for the action text.
- Failure scenario: `todo()` returns "" (mutation B in rr125/mutB), and o8 still passes. Both strings already sit in
  board.html through the raw journal lines in the run panel. Nothing tests the Waiting-on-you category and action.
- Fix: assert on markup only `todo()` emits, e.g. `grep -qF '<p class="todo"><b>gates red after the cap.</b> Do this: Read'`,
  or extract the `<ul class="escalations">` block first and grep inside it.
- This closes the class only if every board assertion is checked against panel markup rather than the whole page. As
  written, it fixes the instance.

### I2. o9 does not enforce "every Halt reason is mapped": IfExp samples only the body
- selftest.sh:936 `if isinstance(n, ast.IfExp): return sample(n.body)`.
- Failure scenario: task.py:533 is `("not ready: " if rd.returncode == 1 else f"ready.py exited {rd.returncode}: ") + ...`.
  o9 sees only "not ready: X". The real reason `ready.py exited 2: ...` matches no row (`\w+ exited ` fails on the `.`), so it
  falls back to "unexpected state", and o9 stays green. I verified this with `classify("ready.py exited 2: boom")`.
  `sample(Name)` also returns "gates: X" for any bare name (selftest.sh:937), so a future `raise Halt(1, msg)` passes as
  "decision needed".
- Fix (instance): add `ready\.py exited` to the INFRA row at escalation.py:26.
- Fix (class): make `sample` return every variant (both IfExp branches, cross product through BinOp/JoinedStr) and fail on
  a bare-name site other than check_gates'. The stronger fix is in M8.

### I3. Evidence heuristic buries the real failure in Maven output, the kit's main stack
- escalation.py:29 `ERROR_LINE = re.compile(r"error|FAIL|Exception|BUILD FAILURE", re.I)` and :54 `[:15]`.
- Failure scenario: every surefire line `[INFO] Tests run: 3, Failures: 0, Errors: 0, ...` matches, because re.I catches
  "Errors" and "Failures". I fed `evidence()` 20 such lines followed by `[ERROR] OrderServiceTest... expected 1 but was 2`
  and `BUILD FAILURE`. The output was 15 green surefire lines and the GATE FAILED line. The actual error is dropped.
- Fix: match case-sensitive tokens on word boundaries, e.g.
  `r"^\[ERROR\]|\bERROR\b|\bFAILED\b|\bFAIL\b|BUILD FAILURE|Traceback|^E\s|\w+(Error|Exception)\b"`, and drop lines that
  say `Failures: 0, Errors: 0`. Add a Maven-shaped fixture to o4.
- This closes the class only with the fixture, since any heuristic regresses silently without one.

### I4. "Do this" for infra and preflight is wrong in common cases
- escalation.py:10 and :14.
- Failure scenarios:
  - (a) `environment: preflight failed`: the preflight is any configured command (README: e.g. `["docker","info"]`), so
    Docker advice is a guess. Its output, reports/preflight.out, is never quoted: `run.outputs` is empty, so the brief says
    "No gate evidence". R1's lost DOCKER_HOST is exactly this halt.
  - (b) A stale `DOCKER_HOST`, or `DOCKER_CONTEXT` set to a missing context (an ENV_FAULTS pattern), overrides
    `docker context use`. The advice is then a no-op: docker only warns that the env var overrides the context.
  - (c) `colima` is hard-coded, which is wrong on a Docker Desktop host.
  - (d) `gates timed out` and `gate output over N bytes` (escalation.py:15) say "check Docker". Their usual cause is the
    worker's code: a hanging test, or runaway output.
- Fix:
  - Split the row: `environment: preflight` gets "read reports/preflight.out and fix what it reports", and the brief shows
    preflight.out as evidence.
  - The Docker action names the env override: "check `docker context ls`; unset or fix DOCKER_HOST/DOCKER_CONTEXT in the
    shell that runs specter-run".
  - Timeout and output-cap reasons move to GATES or TRIP with "read gate-N.out's tail".
- This fixes the instance. For the class, see M8: deciding the action at the raise site keeps it next to the code that
  knows the cause.

### I5. The GATES and REVIEW actions send the human to "fix the code by hand" without saying where; the TRIP action says "inspect the kept worktree" without the README's safety rule
- escalation.py:8, :9, :17.
- Failure scenario: the README says a kept worktree "may hold files an agent planted ... never [read it] with git, a build or
  an IDE". The brief is the one thing the human reads, and it says "fix the code by hand", with no mention of the sandbox.
  "Inspect the named path in the kept worktree" comes at exactly the moment a tripwire fired. A human who opens the kept
  task worktree in an IDE, or runs `git status` there, executes planted repo config such as core.fsmonitor or hooks. A fix
  made there is also lost, because a rerun starts from the sandbox's base.
- Fix: FIX_RERUN becomes "fix the spec or code in the sandbox (commit it), then rerun". INSPECT and AGAIN add "read the kept
  worktree with plain file tools only, never git, a build or an IDE".
- This closes the class if AGAIN carries the rule, since it is printed on every brief.

### I6. The escalation path now does file I/O and new logic before the journal line, so a failure there loses the escalation
- task.py:668-675: `gate = (... read_text ...)`, then `escalation.brief(...)`, then `journal.write("escalated", ...)`.
- Failure scenario: before this diff the `escalated` line was the first write. Now any exception propagates out of the
  `except` handler as a traceback, with no journal line and no escalation.md, and the board never lists the run under
  Waiting on you. Two sources:
  - an OSError reading gate-N.out (host runtime: gate code runs as the user and can chmod or replace the file; the file is
    also uncapped there);
  - a bug in the new regex and formatting code.
  This breaks the handler's own contract ("escalates with evidence, not a traceback").
- Fix: compute `category, action` from `escalation.classify(h.reason)` and write the journal line first. Then wrap the
  gate read and brief in `try/except Exception`, falling back to a minimal escalation.md (reason and paths).
- This closes the class: nothing after the journal line can lose the record.

## Minor

- M1. task.py:682 `print(f"escalated: {h.reason}...")` prints the raw reason to the terminal. Reasons embed worker-chosen
  names unescaped: nested-repo paths from os.walk (:318), `-z` diff paths in the symlink reason (:367), and review lines
  (:489, :617). A directory named `\x1b]52;c;<b64>\x07/.git` writes the clipboard (OSC 52) on terminals that allow it. The
  problem predates this diff, but it is in the touched block, and o4 claims "no control character reached the terminal".
  Class fix: clean the reason once in `Halt.__init__` (cap kept for the md), so every sink (terminal, journal, board, md)
  gets the same text.
- M2. escalation.py:39 `clean` strips C0 and DEL only. C1 controls (U+0080-U+009F, e.g. CSI U+009B, which some terminals honor
  in UTF-8) and bidi overrides (U+202A-U+202E, U+2066-U+2069; Trojan Source in the layer-2 GitHub comment) pass through. Extend
  the class. kit/scripts/sort_diff.py:169 has a sibling stripper (it also maps lone surrogates); consider one shared helper
  once layer 2 adds a third sink.
- M3. escalation.py:50 uses the first `### Gates`, and :52 the first `GATE FAILED`. task.py:509 deliberately takes the last
  Gates block, because worker output comes first. A worker can print a decoy `GATE FAILED:`/`### Gates` early to truncate
  or forge the evidence. Use the last occurrence of each.
- M4. escalation.py:20-26: the `.*`-prefixed patterns (`.*missing at base`, `.* failed to run`, `git .* failed`, `\w+ exited `)
  effectively search, so `internal error: FileNotFoundError: ... missing at base` classifies as "decision needed" and
  `internal error: OSError: x failed to run` as "infra fault" (both verified). Put an `internal error` row first mapping to
  FALLBACK, and anchor the rest.
- M5. Action text mismatches:
  - `the last gate output has no ### Gates block` (:23) gets the reviewer-report action.
  - `green gate output must end in exactly one Gates block` and `report too large` / `not a regular file` (:19) say
    "inspect the named path in the kept worktree", but those files are in reports/ and outbox/.
  - `incomplete review` says "(it is a fresh review)" while AGAIN says a rerun is a whole new run.
  - `STOP file` (:20) is Halt(3) and never escalates. The entry is dead.
- M6. escalation.py:6: RERUN is cwd-relative (`python3 orchestrator/specter_run.py`), drops `--config` when the run used a
  non-default one, and leaves the sandbox path unquoted (a path with spaces breaks the paste). Use
  `Path(__file__).parent / "specter_run.py"` and `shlex.quote`.
- M7. Evidence file mismatch: `evidence/125/after-infra-fault.md` shows only the `### Gates` summary block, which is
  117dbbd's output. At f5aa335 the same fixture yields `ok` / `Cannot connect to the Docker daemon at unix:///x. Is it up?` /
  `GATE FAILED: 1 check (exit 1)` (dumped from an o4 run at head). Regenerate it. `after-gates-red.md` matches head.
- M8. Design, and the class fix for I2, I4, M4 and M5: the TABLE re-types fragments of 55 message strings as regexes, and o9 is
  a detector over a lossy AST sample. Passing the category at the raise site (`Halt(1, reason, kind=INFRA)` with the action
  keyed by kind, plus a per-site action where the cause is known) makes an unmapped halt structurally impossible. It also
  removes the regex table and the `.*` misclassifications. Worth doing before layer 2 adds more consumers.
- Also untested: no fixture puts a ``` line into gate output, and none checks that escalation.md has exactly the expected
  number of fence lines. The code is right today; add the fixture so it stays right.

Reviewed at: f5aa335

---

# Re-review: 97905f8 (scoped: f5aa335..97905f8)

Verdict: FIX (Critical 0, Important 1, Minor 5)

What I ran, in scratch copies under `scratchpad/rr125/` (the worktree was not touched):
- At head, `ORCH_SELFTEST_ONLY="o4 o8 o9"`: `orchestrator selftest: OK`, rc=0.
- mC, a kind-less `Halt(1, "reviewer edited code")`: o9 fails with `bad: line 485: kind []`, rc=1.
- mD, the old `ERROR_LINE` (`error|FAIL|Exception|BUILD FAILURE`, re.I): o4 fails with `the [ERROR] line must beat the green surefire lines`, rc=1.
- mE, `todo()` returning "": o8 fails with `a real escalation must show under Waiting on you`, rc=1. The old assertion missed this.
- `evidence()` probes: on Maven output it returns the `[ERROR]` line and `BUILD FAILURE`. With a decoy `GATE FAILED`/`### Gates` before the real one, it takes the last of each. `clean` strips U+202E, U+2067 and U+009B.
- The `evidence/125/after-infra-fault.md` file has been regenerated and now quotes the Docker line.

## Status of the earlier findings

| # | Status | Note |
|---|---|---|
| I1 | fixed | o8 asserts the exact `<p class="todo">` markup; mE proves it |
| I2 | fixed, class closed | kind is set at the raise site; o9 checks both IfExp branches; 59 `kind=` sites and no `Halt(1` without one |
| I3 | fixed | case-sensitive tokens plus `(Failures\|Errors): [1-9]`; Maven fixture; mD proves it |
| I4 | fixed | `preflight` kind quotes preflight.out (o4 `PRE-EVIDENCE`); the Docker action names a set DOCKER_HOST/DOCKER_CONTEXT, without the value; no colima; timeout and output cap are `gate-limit` (GATES) |
| I5 | fixed, class closed | AGAIN, on every brief: fix in the sandbox and commit; plain file tools only; o4 asserts it |
| I6 | fixed, class closed | journal line first, from `action(kind)`; `safe_brief` falls back; o9 `Boom` exercises the fallback |
| M1 | fixed, class closed | `Halt.__init__` cleans the reason once, so terminal, journal, board and md all get it |
| M2 | fixed | C1 and bidi stripped (zero-width U+200B/FEFF still pass: harmless locally, see N4) |
| M3 | fixed | last `### Gates`, last `GATE FAILED` |
| M4 | fixed | regex table gone |
| M5 | partly | see R1 and N1 |
| M6 | fixed | absolute `specter_run.py`, `shlex.quote` on the sandbox, `--config` note |
| M7 | fixed | evidence file regenerated |
| M8 | adopted | |

## Important

### R1. Two containment halts moved from tripwire to "unexpected state"
- task.py:399 `green gate output must end in exactly one Gates block`, kind="unexpected" (TRIP at f5aa335).
- task.py:512 `the last gate output has no ### Gates block`, kind="unexpected".
- Failure scenario: the code's own comment (:396) says a green gates.py prints nothing else, so "a second block or text after the
  verdict came from elsewhere". That is worker code writing into the gate stream after or around gates.py, for example a background
  process that outlived its gate and is forging or padding a verdict. :512 fires when gate-N.out lost its Gates block between the
  green check and `pr()`, so the file changed under the Foreman. Both are containment signals.
  - At f5aa335, both now brief as "ask for a diagnosis".
  - AGAIN then offers the rerun command, and nothing says "do not rerun".
  - That is the softer routing the coordinator asked about. The other 57 sites I checked by hand all have plausible kinds: every
    `worker changed/committed`, `nested repository`, `symlink or gitlink`, `trust path`, `reviewer edited code`, outbox and report
    one is `tripwire`.
- Fix: set `kind="tripwire"` on both. To close the class, pin the containment set in o9: a short list of reason prefixes that
  must carry `tripwire` (the old TRIP regex alternation is that list), so a later edit can't soften one silently. The two-line
  edit alone only fixes the instance.

## Minor

- N1. escalation.py `KINDS["tripwire"]` says "look at it in the kept worktree". For `report is not a regular file` and `report too large`
  (task.py:88-94) and the outbox site (:234), the named path is in `outbox/`, not the worktree. Fix: "look at the named path (kept
  worktree or outbox/)".
- N2. task.py:414 `the export grew to N bytes ... removed` escalates as `gate container:` with kind `infra` ("fix the cause named in the
  reason"). A gate filled the disk, which is the worker's code, like the output cap. `gate-limit` fits better. Split the RuntimeError
  from OSError, or tag it.
- N3. escalation.py `safe_brief`: the fallback writes `- reason: {clean(reason, 300)}` outside a fence. No newline can get in, so
  there is no block break-out, but inline Markdown such as links or images would render once layer 2 posts the brief to GitHub. Fence it as brief() does.
- N4. o9 `kinds()`: in an IfExp kind, a non-constant branch (a variable) yields [], while the other branch keeps `kinds(c)` non-empty.
  That branch goes unchecked. Fail when either branch is not a str constant. Zero-width characters (U+200B-U+200D, U+FEFF) are not
  in `UNSAFE`; add them before layer 2.
- N5. selftest o4 `unr`, by reading, not run on old code. Swapping gate-N.out for a directory makes `is_file()` false, so the
  brief's read is never reached, and on f5aa335 this fixture escalates the same way. So it doesn't pin the journal-first order.
  o9's `Boom` does pin `safe_brief`. To pin the order, have a fixture make `brief` raise (for example a FIFO as preflight.out, or
  monkeypatch in o9) and assert the `escalated` line exists.

Reviewed at: 97905f8

---

# Re-review: 5d290db (scoped: 97905f8..5d290db)

Verdict: CLEAN for R1 and N1 to N5. One advisory, N6 below, is a containment site the prefix list misses. It is reachable only in the
host runtime.

Runs, in scratch copies under `scratchpad/rr125/`:
- At head, `ORCH_SELFTEST_ONLY="o4 o8 o9"`: `orchestrator selftest: OK`, rc=0.
- mF, line 399 set back to `kind="unexpected"`: o9 fails with
  `bad: line 399: containment reason 'green gate output must end in exactly one Gates block (' must be a tripwire`, rc=1.
- mG, `safe_brief(` replaced by `brief(`: o4 fails with `a failing brief must not lose the journal line or escalation.md`,
  rc=1. The new `ord` fixture pins the fallback.

| # | Status | Evidence |
|---|---|---|
| R1 | fixed, class closed | :399 and :512 are `tripwire`. o9 `CONTAINMENT` pins 12 prefixes to `kind == ["tripwire"]` (mF proves it) |
| N1 | fixed | tripwire action names the worktree, outbox/ and reports/ |
| N2 | fixed | `gate container:` with "export grew" is `gate-limit` |
| N3 | fixed | fallback reason fenced; o9 asserts "```text\nx" |
| N4 | fixed | IfExp is recursive, and a non-constant branch yields None, which is bad. `UNSAFE` adds U+200B-U+200F, U+2060-U+2064 and U+FEFF; o9 asserts it |
| N5 | fixed | `ord` monkeypatches `escalation.brief` to raise, then asserts the `escalated` line (with category) and "the brief failed (OSError)" (mG proves it) |

Is the prefix list complete against task.py and gatebox.py?
- All 16 `kind="tripwire"` sites match a `CONTAINMENT` prefix:
  - `worker changed something` (5 sites), `worker committed`;
  - `outbox `, `report is not a regular file` (2 sites), `report too large`;
  - `task worktree has an unreadable`, `nested repository planted`, `symlink or gitlink`, `trust path touched`;
  - `reviewer edited code`, `green gate output must end`, `the last gate output has no`.
- gatebox.py raises only `RuntimeError` for export failures, which are infra or gate-limit. `refusal()` is policy (`gates:`,
  decision), not containment. Nothing in gatebox is missing.
- The `docker` kind (env_fault) can be forged by the worker. That is by design and predates this branch: it halts sooner, never softer.

## Advisory

- N6. task.py:74 `cannot read the base worktree: {e}`, kind `infra`. `_manifest(self.base_wt)` runs at setup (:211) and again in every
  `verify()` through `snapshot()` (:162). In `verify()`, an OSError there means the base, the trusted copy, became unreadable after the
  worker or the gates ran. That is the same signal as `task worktree has an unreadable directory`, which is a tripwire.
  - Container runtime: unreachable, because base is mounted read-only into the box and the gate container.
  - Host runtime: gate code runs as the user and can chmod it.
  - Fix: pass the kind in, `infra` at setup and `tripwire` from `verify()`, for example by catching and re-raising in `verify`.
  - Then add `cannot read the base worktree` to `CONTAINMENT` only for the verify path. Otherwise o9 can't tell the two apart, so a
    re-raise with its own prefix such as `base worktree became unreadable` is simplest.
- Not a finding: `lead()` returns "" for an IfExp reason, so a containment reason written as a conditional would escape the pin.
  No such site exists today.

Reviewed at: 5d290db
