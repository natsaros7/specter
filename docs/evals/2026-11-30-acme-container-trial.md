# Eval 2026-11-30: first container trial run on E2 (#103)

Same goal as [R1 run 1](2026-11-29-acme-orchestrator.md) and [run 2](2026-11-29-acme-orchestrator-run2.md): E2, the ORD-152
spec on a fresh acme-shop sandbox, now with `"runtime": "container"` on specter `main` at c610e2f (PR #123). Image
`specter-box:0.1` rebuilt from main's Dockerfile (Claude Code 2.1.332, git 2.34.1, JDK 21.0.13.1; smoke test with no token).
`specter-box-m2` was empty and was seeded from `specter-acme-m2` (about 195 MiB). Sandbox: `sandbox.sh ~/acme-trial --container`,
then `seed-spec.sh`. Config `~/.specter-run/config.container.json` (planner, generator and reviewer as in the example:
generator and planner with `bypassPermissions` + `Bash`; `container_allowed: "2026-11-29 Nikos (corporate OK)"`;
`preflight: docker info`). `plan` printed `ready: 1`.

Background on the R1 failures: run 1 escalated because the pass list asked for command output, the generator prompt did not
say Bash was unavailable, and the host runner's allowlist denied Bash, so the generator stopped without a report. Run 2's
prompt fixes (#102) removed that, with the same no-shell host runner. Run 2 then failed on the docker context in the gates
environment. The container adds a shell on top; it did not fix run 1. `task ord-152-duplicate-order-cancelled 1` ran once, not retried.

## Result: green, 3 dispatches, 0 fix rounds, `pr.md` written, branch pushed

Branch `orch/ord-152-duplicate-order-cancelled/task-1` at `5d5f60c` on `~/acme-trial.git`. First run of the whole pipeline
past the gates: red/green gates, tier, review, readiness and PR text all ran.

| Field | R1 run 1 | R1 run 2 | Container trial | E2 by hand |
|---|---|---|---|---|
| Outcome | escalated, no PR | escalated, no PR | delivered, `pr.md`, pushed | delivered |
| Dispatches | 2 | 4 | 3 (pass list, generator, review) | n/a |
| Fix rounds | 0 | 2 (environment fault) | 0 | 1 (spotless format red) |
| Gates rc | none run | 1, 1, 1 (docker context) | 0 (one gate run, 37 s; gate container, no network by README design, not recorded in the journal) | 0 |
| Tier | none | none | domain (reviewer standard, human spot), set by `OrderService.java` | domain |
| Ready verdict | none | none | `ready (6 passed)` at `5d5f60c` | `ready (6 passed)` |
| Wall time, total | 1 min 1 s | 2 min 25 s | 3 min 23 s (06:37:41Z to 06:41:04Z) | about 2 min 40 s of agent time |
| Wall per dispatch | 24.3 s, 34.3 s | 32.2, 32.6, 17.2, 47.1 s | pass list 24.6 s; generator 91.0 s; review 37.5 s; gates 37 s | n/a |
| Cost per dispatch (USD) | 0.23 + 0.19 | 0.246 + 0.195 + 0.131 + 0.421 | pass list (Opus) 0.137; generator (Sonnet) 0.156; review (Opus) 0.304; **total 0.60** | not recorded |
| Tokens in / out / cache read / cache write | 20 / 3.7k / 354.9k / 29.1k (generator) | generator-0 18 / 3.9k / 317.5k / 31.1k | pass list 4 / 2.4k / 32.0k / 10.3k; generator 18 / 4.7k / 237.5k / 21.4k; review 14 / 3.7k / 190.2k / 24.0k | about 74k (generator) |
| Tool use in the box | no `Bash`, 5 denials | no `Bash`, 1 denial | not shown, see below | n/a |
| Box refusals | n/a | n/a | none recorded (the journal has no event for one) | n/a |

## Did the Builder use the shell?

Not shown either way. The journal has no tool events (#135), and the per-dispatch `*.stdout` JSON lived in the work dir
`~/.specter-run/work/20261130T063739-90697/`, which the Foreman deleted on the green finish; `runs/<id>/` keeps only
`journal.jsonl`, `pr.md` and `advisories.md`. What is left:

- Non-evidence, listed so nobody reads it as proof: the generator took 91.0 s against 17 to 34 s in R1. The trial generator
  also wrote the production guard (`OrderService.java` +4, 2 files), where R1 wrote the test only (26 lines), so more work
  explains much of the time and the 91 s does not separate shell use from that. Cache-read tokens (237k) are below R1's
  no-shell generators (354.9k and 317.5k), so they say nothing either.
- No statement of "red then green" survives: the generator report is gone. Pass-list item 5 asks only that red-on-base be
  clear from the diff, and the reviewer judged it by reading (advisory 2). No red run by the Builder is visible.
- `specter-box-m2` stayed at about 195 MiB, which says only that no new dependency was downloaded. It does not show the
  cache was used.

Fix #135 so the next run shows tool counts and keeps the `*.stdout` files.

## What happened

1. Preflight `docker info` rc 0. The reviewer runner (Inspector, Opus) wrote the pass list in 24.6 s, 0.137 USD.
2. The Foreman committed round 0 "pass list" (`3d08fe9`). That commit carries the pass list into the task branch as
   `.specs/features/ord-152-duplicate-order-cancelled/done.md` (16 lines, titled "Pass list"). The reviewer flagged it as an
   unlisted artifact (advisory 1).
3. Generator (Sonnet) ran in the box for 91 s, 0.156 USD: added `OrderOutboxIT.should_publishOneOrderCancelled_when_orderIsCancelledTwice`
   (+27) and the already-`CANCELLED` guard in `OrderService.cancel` (+4). Commit `5d5f60c`. Trust check: 2 files, 0 guarded.
4. Gates in the gate container, rc 0 in 37 s, all six rows pass. `tiers.py` gave `domain`.
5. Review (Opus) 37.5 s, 0.304 USD: 0 blockers, 2 advisories (the `done.md` file; the 1 s `during` window could false-green on
   a very slow host). `sort_diff.py` and `ready.py` rc 0, `pr.md` written, branch pushed. 0 fix rounds.
6. Readiness warning in `pr.md`: reviewer `claude-opus-5-5` is in the implementer's family `claude` (family check does not
   tell Sonnet from Opus).

## What it shows

- Shown by the journal: preflight rc 0, three dispatches rc 0, trust check, gate rc 0, tier, review, `pr` and `pushed`. The box
  Maven cache is mounted by design (README), but its use is not shown, and the gate container's no-network setting is README design, not
  recorded for this run (#135). Total 0.60 USD and 3 min 23 s, cheaper than R1 run 2 (0.99 USD).
- R1 run 1's no-shell failure was addressed by #102 (seen in run 2), not by the container. Run 2's docker-context failure
  did not recur: preflight passed and the gate container ran.
- The board shows the finished run (both captures are post-run; the Model field in the panel comes from the current `config.json`, not the journal): https://raw.githubusercontent.com/natsaros7/specter/evidence/trial-103/board-run.png
  and the Build step panel (agent, model, duration, tokens, cost, journal lines):
  https://raw.githubusercontent.com/natsaros7/specter/evidence/trial-103/step-panel.png
  (The first capture is 1500 px wide so the last step, PR, is visible. The board renders dark here; headless Chrome follows the OS scheme. The step panel needed a click, so it was captured from a
  copy of `board.html` with the page's CSP and refresh meta removed and one click injected.)

## What to fix next

1. Record what the box did (#135): tool-use counts per dispatch (parse the stream or `*.stdout`) into the journal, and keep
   `*.stdout` and the generator report in `runs/<id>/` on a green finish. Without it the central trial question
   ("did the Builder run the tests, red then green?") cannot be answered.
2. Keep the pass list out of the task diff, or name and place it deliberately: `done.md` in the feature folder is a stray
   spec-folder artifact that the reviewer had to spend an advisory on, and it reads as the feature's done record.
3. Family check in readiness: separate model tiers (`claude-opus-5-5` vs `claude-sonnet-5-5`) or stop warning on every run.
4. Red evidence: the gates only ran green; the orchestrator never ran the new test against the base, so "fails on base" rests
   on the reviewer's reading. Run the new test on `base` in the gate container and record rc.
5. Board: capture needs a click for the side panel; a `#d-...` hash that opens the panel would make evidence reproducible.

### Retro notes

- Went well: preflight, box dispatches, gate and push all completed first time (rc 0 on `preflight` and `gate`, `pushed` event present); cost 0.60 USD against 0.99 for R1 run 2.
- Went well: the brief's config keys were enough to run without a retry.
- Went wrong: the question the trial exists for, whether the Builder used the shell, is unanswerable (no tool events, work dir deleted on green).
- Went wrong: the brief said to run `plan` from the repo root; it needs the sandbox as cwd (first try: `feature ... not found at HEAD`), and a pre-existing empty `specter-box-m2` was not mentioned.
- Went wrong: the run ended at 06:41:04Z but I waited for a completion notice that never reached me; the controller's nudge came roughly 40 minutes later (about 07:2xZ; not in the journal).
- Went wrong: the first step-panel captures were identical to the plain page: the board's CSP blocks injected scripts and panel state is click-only.
- Improve: put the cwd for `plan` and `task` and the `--user 0` seed fallback in the brief; add a `board` hash that opens a step panel; run long commands in the foreground with a timeout.
