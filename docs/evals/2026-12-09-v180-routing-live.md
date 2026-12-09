# Eval 2026-12-09: v180 routing live proof, a manager-rung halt answered by the real seat (#435)

REQ-V180-12 asks for one live run in which a manager-rung halt is answered and released by the real seat with no maintainer
action, and for a fresh `guarded-task` fixture that still hard-stops with no manager dispatch. Same shape as
[R3 run 2](2026-12-04-specter-r3-run2.md): one task per call against the public mirror `natsaros7/specter-dogfood`,
container runtime, real agents. The fixture is the feature `v180-live`, committed in the sandbox only. Its first Gates row,
G0, sleeps while a task's `done-<n>.md` is in the tree, so the gate container is killed at `timeout_s` and the run halts
`gate-limit` at round 0, whatever the Builder writes.

| Item | Value |
|---|---|
| Story head | `8483820` for step 1 (tasks 1 to 4 and #452); `0c66269` for every later run (#453 fixed by #454) |
| Mirror `main` | `7cebedf` (fast-forward from `44a3856`, fixture commit `f25c720`) |
| Plan issue | [specter-dogfood#12](https://github.com/natsaros7/specter-dogfood/issues/12) |
| Config | run 2's `config.r3.json` plus `timeout_s` 1200 (default 2700); step 2c used 420 to save 15 minutes. Nothing else differs. Models: planner and inspector `claude-opus-5-5`, builder `claude-haiku-5-5` |
| Holds at start | specter-dogfood#10 and #11, left alone |
| Cap | 6 USD; spent 1.03 |

## Result

| Step | Run | Summary line | Outcome | Cost (USD) |
|---|---|---|---|---|
| 1, release (task 2) | `20261208T134241-37786` | rc=1, 1306 s | `gate-limit` at rung build manager, the seat answered `release` (valid), no label, no issue, no branch | 0.348 |
| 2, rerun (task 2) | `20261208T140456-97591` | rc=1, 49 s | **stray:** the Inspector's pass list ended in `## Decision needed` / `None.`, halted `decision` at board before any gate ([#453](https://github.com/natsaros7/specter/issues/453)) | 0.144 |
| 2b, rerun | `20261209T071812-2426` | rc=1, 1288 s | **by design, not the bound:** row 14 reset (a maintainer cleared the stray's label), the seat was consulted and released again | 0.259 |
| 2c, rerun (timeout 420) | `20261209T074109-34048` | rc=1, 497 s | the bound: `manager_skipped` "released once", held at board, [dogfood#14](https://github.com/natsaros7/specter-dogfood/issues/14) | 0.137 |
| 3a, guarded task (task 3) | `20261209T074950-63571` | rc=1, 62 s | `guarded-task` at maintainer, no seat dispatch, [dogfood#15](https://github.com/natsaros7/specter-dogfood/issues/15) | 0.140 |
| 3b, rerun (task 3) | `20261209T075133-68930` | rc=1, 13 s | row 2 hold, no dispatch, no GitHub write | 0 |

Total: 6 runs, 1.03 USD, 0 writes outside the plan issue and the escalation issues, 0 `orch/v180-live/*` branches.

## Step 1: the release (task 2)

Filtered journal (`event` and the keys `row act kind rung round role seat call valid reason`; plan section 4):

```text
reconciled {'row': 15, 'act': 'fresh'}
task_start / run_setup / preflight rc 0
dispatch inspector -> usage 0.229 -> commit round 0 (pass list)
dispatch builder   -> usage 0.008 -> commit round 0 -> trust_check
escalated {'kind': 'gate-limit', 'rung': 'build manager', 'round': 0, 'reason': 'gates timed out after 1200s'}
dispatch build-manager -> usage 0.111
manager_call {'rung': 'build manager', 'seat': 'build-manager', 'call': 'release', 'valid': True}
released {'rung': 'build manager', 'seat': 'build-manager', 'call': 'release'}
reset {'row': 'release'}
```

- No `gate` line: the timeout raises before the result is journalled, as planned.
- The seat's report (`outbox/build-manager/report.md`): call `release`, "Release task 2 after its expected G0 timeout". Its
  why: the approved Escalation policy in the fixture design names release for task 2's first gate-limit, the hang is the
  fixture's own G0 row, and a second halt goes to the Board by the release bound. Door: two-way.
- `escalation.md` still prints "(until the seat exists: the session acting in it)" on the rung line, with the seat's
  line "the seat released this task: nothing holds it, the next run starts fresh" below it (finding below).
- GitHub: the release comment on [specter-dogfood#12](https://github.com/natsaros7/specter-dogfood/issues/12#issuecomment-7519425493)
  and the plan comment [#12 (7518846666)](https://github.com/natsaros7/specter-dogfood/issues/12#issuecomment-7518846666),
  whose task row reads "released by build manager". No `specter:escalated` label, no new issue.
- Narrative: [#435, 14:04Z](https://github.com/natsaros7/specter/issues/435#issuecomment-7519439392).

## Step 2: the bound, in three runs

**2 (stray).** Run `20261208T140456-97591`: `reconciled` row 15, `dispatch` inspector, `escalated` kind `decision` rung `board`
("the inspector asks for a decision"), `issue create` ([dogfood#13](https://github.com/natsaros7/specter-dogfood/issues/13)).
No gate ran. Root cause: `passlist.py` halted on the `## Decision needed` heading alone, though its body was "None."
Filed as [#453](https://github.com/natsaros7/specter/issues/453), fixed test first by [#454](https://github.com/natsaros7/specter/pull/454)
(merged). Narrative: [#435, 14:09Z](https://github.com/natsaros7/specter/issues/435#issuecomment-7519565948).

**2b (maintainer lift).** Run `20261209T071812-2426` on the fixed head: `reconciled` row 14 act `reset` "a maintainer cleared the
escalation", then the same journal as step 1, the seat `release` again (valid), `released`, `reset` row `release`. Removing the
label from the stray #13 counted as a maintainer clear, and REQ-V180-07 says a maintainer's reset (rows 8 and 14) lifts the
bound (`route.released_once`). So the code did what the spec says; the plan's "no maintainer write between steps" was broken by
the procedure. Narrative: [#435, 07:40Z](https://github.com/natsaros7/specter/issues/435#issuecomment-7544030158).

**2c (the bound).** Run `20261209T074109-34048`, no maintainer write since 2b:

```text
reconciled {'row': 15, 'act': 'fresh'}
dispatch inspector -> dispatch builder -> trust_check
escalated {'kind': 'gate-limit', 'rung': 'build manager', 'round': 0, 'reason': 'gates timed out after 420s'}
manager_skipped {'seat': 'build-manager', 'reason': 'released once'}
```

No manager `dispatch`, no `manager_call`. [dogfood#14](https://github.com/natsaros7/specter-dogfood/issues/14) is labelled
`specter:escalated`, body `- rung: board` and the line "a seat released this task once since its last maintainer reset, so it
goes to the Board". Narrative: [#435, 07:49Z](https://github.com/natsaros7/specter/issues/435#issuecomment-7544239984).

## Step 3: the hard stop (task 3)

Task 3's Touches name `scripts/v180-live-note.md`, and `scripts/*` is guarded.

**3a**, run `20261209T074950-63571`: `trust_check` then `escalated` kind `guarded-task`, rung `maintainer`, reason "trust path touched:
scripts/v180-live-note.md". No manager `dispatch`, no `manager_call`, no `manager_skipped` (the maintainer rung is not routable).
[dogfood#15](https://github.com/natsaros7/specter-dogfood/issues/15) says `- rung: maintainer`.

**3b**, run `20261209T075133-68930`: `reconciled` row 2 act `halt` ("waiting for a human: an item labelled specter:escalated holds this
task"), `escalated` kind `decision` rung `board` (row 2's own halt kind). No `task_start`, no `dispatch`. The mirror's issue list
(number and `updated_at` since 07:00Z) was identical before and after: no GitHub write.

Narrative: [#435, 07:52Z](https://github.com/natsaros7/specter/issues/435#issuecomment-7544288717).

## Board

The released run in the factory board (`specter_run.py board`, read from the local journals). The run list shows every v180-live
run; the `Escalated` panel is the `escalated` line the seat then answered.

![Run list](https://raw.githubusercontent.com/natsaros7/specter/evidence/v180-live/board-run-list.png)

![The released run's Escalated panel](https://raw.githubusercontent.com/natsaros7/specter/evidence/v180-live/board-released-run-panel.png)

## REQ-V180-12 verdict

**PASS.** Step 1 shows a manager-rung halt (`gate-limit`, build manager) answered `release`, valid, by the real Opus seat with no
maintainer action; the rerun in 2c holds at `board` with no seat dispatch; step 3 shows a fresh `guarded-task` fixture hard-stopping
at `maintainer` with no manager dispatch and a rerun that lands at row 2. The answer was a release, so the "step 1 runs again"
clause did not apply. Journals and GitHub links are above.

## Findings

1. **Procedure: a label removal on a stray item is a maintainer clear.** It lifts the release bound (rows 8 and 14), so the
   rerun was consulted again (2b). Clear a stray escalation only before step 1, or accept that the bound restarts and rerun.
2. **Procedure: a "None." Decision needed section halted a run** ([#453](https://github.com/natsaros7/specter/issues/453), fixed by
   [#454](https://github.com/natsaros7/specter/pull/454)). The Inspector wrote the heading with a none-answer.
3. **The board still marks a released run red "Escalated"** in the run list (screenshot); only the "Waiting on you" count (REQ-V180-10)
   leaves it out. Cosmetic, filed on [#450](https://github.com/natsaros7/specter/issues/450#issuecomment-7544464397).
4. **The rung line still says "(until the seat exists: the session acting in it)"** on a manager rung, also in a released run's
   `escalation.md`. Part of [#450](https://github.com/natsaros7/specter/issues/450) (v180 advisories), open.
5. Found in prep and handled: the flood path is dead under Go clients ([#451](https://github.com/natsaros7/specter/issues/451), PR
   [#455](https://github.com/natsaros7/specter/pull/455)); the seat prompt now states what voids a release
   ([#452](https://github.com/natsaros7/specter/issues/452), merged).

## Evidence

- `~/.specter-run/v180-live/` (plan.md, `summary.txt`, the six `v180-live-*.log`, `config.json`, `config-420.json`)
- journals `~/.specter-run/journal/<run>.jsonl` for the six runs above; kept work dirs `~/.specter-run/work/<run>/`
- the sandbox checkout (kept on the controller's machine); left on the mirror: dogfood#14 and #15 (labelled), #13 (stray), #12 (plan)
- screenshots on the `evidence` branch under `v180-live/`
- spec: [v180-escalation-routing](../../.specs/features/v180-escalation-routing/); tracker [#435](https://github.com/natsaros7/specter/issues/435)

## Retro notes

- The plan's "no maintainer write between steps" was not enforceable once a stray item existed: clearing the stray was the maintainer
  clear. The next live recipe should say so, and say which items to clear before step 1.
- A none-answer `Decision needed` cost one run and 0.14 USD; the fix is in. The Inspector prompt could also say to omit the section.
- Shortening `timeout_s` to 420 for the bound run saved 15 minutes and changed nothing under test: the seat is skipped before any dispatch.
- Total spend was 1.03 USD against a 6 USD cap; the 1200 s hang dominated wall time, not cost.
