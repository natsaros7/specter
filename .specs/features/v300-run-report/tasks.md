# v300 Run report — Tasks

Deploy impact: kit. Projects get `.specs/kit/scripts/report_table.py` on upgrade (a journal reader; nothing runs it unless
called) and one line in the retro playbook's inputs. Specter's run reports take their numbers from it. No installer
change, no config key, no new gate row; `.specs/spec-kit.json` loses one hygiene key.

## ▶ Resume here (2026-12-20)

- **Goal.** #401 under v1 (#686) item 4: one command prints any factory run's table and totals (dispatches, cost, wall,
  deliveries, escalations, holds, rungs, causes) from its journals; R3 run 2's numbers pinned; report writers type no
  number it does not print.
- **How.** Story branch `story/run-report/integration` from `main` (`a6c1f8c` or later); task branches
  `story/run-report/task-<n>`. Every task touches the trust row (`kit/scripts/*`, `tests/*`): built by hand on deep;
  every task reviewed deep (trust row, autonomy.md Tiers). Serial: 1, 2, 3. After v310 (#727) lands on
  `main`, `story/run-report/integration` merges `main` before task 2 (the renamed `v130-r3-run1`) and task 3 (the recipe
  at `tests/live/factory/README.md`).
- **Decisions.** Q1 to Q6 in design.md, decided 2026-12-20 by the planner on the maintainer's delegation (#686). Q2
  changes #401's acceptance: the journals give 61 min 22 s; the report's 61 min 32 s is the driver's clock.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/run-report/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [ ] 1 **Move the tool into the kit, unchanged.** `git mv` of the script and its fixture; section 31 repointed; acme README; hygiene key — [REQ-V300-01] [REQ-V300-05]
  Goal: `kit/scripts/report_table.py` exists and installs, acme's eval calls it, and section 31 proves it behaves as before
  Read: design.md The move, Numbers from the tool, Q1, Q6; the moved script; `tests/sections/eval.sh` section 31;
  `kit/scripts/hygiene.py#check`; `examples/acme-shop/eval/README.md` step 6
  Do: characterise first: `git mv` both, change only section 31's `RT` and `FX` lines, run G3 section 31 green. Then, in the
  script: wrap the four long lines, the usage line, the `ts`/`num` comment (no `orchestrator/` named); drop the old
  `long_lines` key from `.specs/spec-kit.json` (reserved list: named in the PR for the story PR's merge); acme README step 6:
  the kit path and the two rules; `docs/reference.md`: one line. No behaviour change. Trust layer and acme: built by hand
  on deep; deep review
  Verify: `SELFTEST_ONLY=31 sh tests/selftest.sh` exits 0 (then unset); `sh tests/gates.sh --docker --only G1` exits 0;
  `git grep -n "eval/report_table"` outside dated records prints nothing; `sh tests/acme-build.sh --docker` exits 0 (G5:
  the diff touches `examples/acme-shop/eval/`); then the full gates through `gates.py --head`
- [ ] 2 **Every run a row, whole wall, rungs; R3 pinned.** Held starts, organizer runs, causes, deliveries · after: 1 — [REQ-V300-02] [REQ-V300-03] [REQ-V300-04]
  Goal: run on R3 run 2's four journals the tool prints 13 dispatches, 7.656 USD, 1 of 3 delivered, 2 escalations, 1 hold,
  61 min 22 s, and on any newer run the rung, cause and release of each halt
  Read: design.md Rows and wall, Rung cause deliveries, R3 pin and the fixture, Q2 to Q4; `orchestrator/escalate.py#escalate`;
  `orchestrator/organize.py#hold`; `orchestrator/organize.py#released`; `orchestrator/route.py#release`;
  `orchestrator/resume.py#escalation_row`; the four local journals `~/.specter-run/journal/20261204T125612-22141.jsonl`,
  `T125711-22914`, `T134342-67082`, `T140919-92667`
  Do: red first: trim the four journals into the fixture by design.md's field table (a one-off script, in the PR
  transcript, not committed), add rt-o, rt-i, rt-r (design.md Task 2 Touches) and rt-c's v280 fields, and add section 31's new pins and the privacy grep: they
  fail on task 1's tool. Then `row` (start, end, kind, outcome), the Rung and Cause columns, the totals block, `main` split
  under 80 lines a function; update section 31's existing wall pins to the run-start rule (each change named in the PR).
  In the PR: the untrimmed and trimmed runs of the R3 command side by side (same table but for the run 1 feature's name), and the 10 s explanation for
  #401. Trust layer: built by hand on deep; deep review
  Verify: `SELFTEST_ONLY=31 sh tests/selftest.sh` exits 0; `python3 kit/scripts/report_table.py tests/fixtures/report-table
  20261204T125612-22141 20261204T125711-22914 20261204T134342-67082 20261204T140919-92667` prints the four rows and totals
  of design.md; `sh tests/gates.sh --docker --only G1` exits 0; then the full gates through `gates.py --head`
- [ ] 3 **Numbers only from the tool; story PR.** Recipe §6, retro playbook, CHANGELOG · after: 2 — [REQ-V300-05]
  Goal: the next run report (#542) is seeded from the tool's output, and no writer types a number or a reader claim
  without a source
  Read: design.md Numbers from the tool, Q5; `tests/live/factory/README.md` §6; `kit/playbooks/retro.md` Inputs
  Do: the recipe's cost one-liner becomes the tool's `--since` command and the two rules; the retro playbook's "Run
  journals, read only." gains the command and the two rules, naming no specter-only path; CHANGELOG (the story; the script
  under "Kit, installed on upgrade"). Then open the story PR to `main`, summary first: before → after, the R3 transcript,
  the reserved-list item (the hygiene key), #401's amended acceptance (61 min 22 s). Trust row: built by hand and reviewed deep
  (autonomy.md Tiers). The maintainer merges it
  Verify: `git grep -n "total_cost_usd" tests/live/factory/README.md` prints nothing; `git grep -ln "not measured"
  tests/live/factory/README.md kit/playbooks/retro.md examples/acme-shop/eval/README.md` lists all three;
  `python3 tests/org_check.py --root . --config orchestrator/config.example.json` and `python3 tests/docs_check.py` exit 0;
  `sh tests/gates.sh --docker` exits 0 at the story tip through `gates.py --head`
