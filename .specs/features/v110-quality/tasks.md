# v110 Whole-repo quality pass — Tasks

Deploy impact: installed projects see four changes on upgrade: uninstall keeps edited files (task 4), `spec_lint
--cites` accepts `path#symbol` and warns on `path:line` into code (task 1), the kit's git calls time out and
`spec_sync_check` block mode fails on a broken config (task 17). Everything else is specter's own code and tests.

## ▶ Resume here (2026-11-30)

- **Goal.** Fix the audit's verified bugs, split `task.py`, `specter_run.py`, `spec_lint.py`, `tiers.py` and both
  selftests along real seams with no other behaviour change, and add the checks that stop the growth (#110, #159).
- **Branch.** `spec/v110-quality` (worktree `specter-wt-v110`). Spec only, not pushed. Status `Proposed`.
- **Now.** The maintainer approves the spec and answers O1 (design.md). Then task 1.
- **Merging.** Behaviour (trust) tasks go to the maintainer; Move and Tests tasks are merged by the controller at D1's
  bar. design.md, "Kinds of PR", has the table.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured), and G5 when it touches
  `examples/acme-shop/` outside `.specs/`. One section first: `SELFTEST_ONLY=<id> sh tests/selftest.sh`. The
  "proves it" gate below is the one the task's new or characterisation tests run in.

- [ ] 1 Add `path#symbol` citations and the `path:line`-into-code WARN to `spec_lint --cites` (#159 items 1 and 2), then
  convert every `path:line` into a file a later task touches. Behaviour (trust), the maintainer merges. Characterise
  first: a new selftest section (symbol found, missing, ambiguous; WARN keeps rc), red first; the acme `--cites` count
  unchanged. Proves it: G2, G3, G4 — [REQ-V110-03]
- [ ] 2 Guard `read_stdout` with `num` (moved into `orchestrator/stream.py`), send fix rounds the last gate output only
  (capped, `errors="replace"`) and cap the planner's diff, slice and throttle the board. Behaviour (trust), the
  maintainer merges. Characterise first: o10 huge-int cost (red first), o4 big and non-UTF-8 output bound, o8 render
  count with 60 journals. Proves it: G6 — [REQ-V110-01] [REQ-V110-06] [REQ-V110-07]
- [ ] 3 Move the scanner loader into `orchestrator/scan.py` and make the Foreman halt as a decision when it cannot
  load; one unsafe-character class in `scan_text.py` for `sort_diff`, `tiers`, `ready` and `escalation`. Behaviour
  (trust), the maintainer merges. Characterise first: o11 scanner missing gives a decision Halt (red first); section
  28 bidi and zero-width file names (red first); the board's fail-open case unchanged. Proves it: G3, G6 —
  [REQ-V110-04] [REQ-V110-05]
- [ ] 4 Make uninstall keep files that differ from their MANIFEST blob and list them under `Kept (edited)`; install's
  globals into a context object. Behaviour (other), merged per O1. Characterise first: section 6 edited agent, skill,
  hook and `.mdc` survive and are listed (red first). Proves it: G3 · after: 1 — [REQ-V110-02]
- [ ] 5 Add `kit/scripts/hygiene.py` (size ratchet with today's sizes pinned, `VAR=x func` lint), make G1 cover every
  tracked shell file and run hygiene, and make AGENTS.md's Gates rows `sh tests/gates.sh --only Gn` with a G4 check.
  Behaviour (trust), the maintainer merges; HUMAN-REQUIRED for AGENTS.md (`/writing-for-agents`). Characterise first:
  a hygiene section (over budget, ratchet shrink and grow, new file, `VAR=x func` hit, advisory and miss); planted
  syntax errors in `kit/hooks/pre-commit` and a fake turn G1 red. Proves it: G1, G3, G4 — [REQ-V110-13]
  [REQ-V110-14] [REQ-V110-15] [REQ-V110-16]
- [ ] 6 Add `tests/prop.py` and properties 1 to 4 and 7, with no product change. Tests, the controller merges.
  Characterise first: the properties themselves, green with a fixed seed and then random seeds; planting the old
  `read_stdout` fails property 1 and prints a replayable seed. Proves it: G3, G6 — [REQ-V110-17] [REQ-V110-18]
- [ ] 7 Split `tests/selftest.sh` into `tests/lib.sh`, `tests/sections/*.sh` and a runner that reports every failure,
  counts skips and prints `N failed of M`; sections move verbatim. Move (tests), the controller merges. Characterise
  first: the echoed section-id list before and after is identical; the runner meta-check over two planted failing
  files prints both and exits 1. Proves it: G1, G3 — [REQ-V110-11] [REQ-V110-12]
- [ ] 8 Replace the eight PR-text and six profile fixture writers with `pr_text` and `profile` in `tests/lib.sh`, and
  rename the redefined one-letter helpers. Move (tests), the controller merges. Characterise first: task 7 green;
  the diff is fixture code only. Proves it: G3 — [REQ-V110-11]
- [ ] 9 Split `orchestrator/selftest.sh` into `orchestrator/tests/lib.sh`, `o1.sh` to `o11.sh` and the same runner;
  one fake gh shared with `tests/lib.sh`. Move (tests), the controller merges. Characterise first: identical section
  ids; the planted double failure. Proves it: G1, G3, G6 — [REQ-V110-11] [REQ-V110-12]
- [ ] 10 Split `specter_run.py` into `procs.py`, `config.py`, `journal.py`, `runner.py`, `specs.py` and a thin CLI,
  with public names and no circular import; code moves verbatim. Move, the controller merges. Characterise first:
  o1 to o3 and o6 green unchanged; o9's static Halt check covers the new files; property 4. Proves it: G6 —
  [REQ-V110-11]
- [ ] 11 Move the stdout and report parsers into `orchestrator/stream.py` and the review and PR-text parsing into
  `orchestrator/review.py`; add properties 5 and 6. Move, the controller merges. Characterise first: properties 1, 5
  and 6 green on the unmoved code; o10 and o11 unchanged. Proves it: G3, G6 — [REQ-V110-11] [REQ-V110-17]
  [REQ-V110-18]
- [ ] 12 Move gate running (`gates`, `gates_host`, `gate_container`, `env_fault`, `preflight`, `gates_env`,
  `check_gates`) into `orchestrator/gatebox.py`. Move, the controller merges. Characterise first: o4, o6 and o7
  unchanged; property 3. Proves it: G6 — [REQ-V110-11]
- [ ] 13 Move the containment checks into a `Workspace` in `orchestrator/verify.py` and the PR text and push into
  `orchestrator/publish.py`, leaving `task.py` the loop (about 300 lines); lower its pin to 400. Move, the controller
  merges. Characterise first: o4, o5 and o7 tripwire cases unchanged. Proves it: G1, G6 — [REQ-V110-11] [REQ-V110-13]
- [ ] 14 Replace the `### Gates` block readers with one `gates.parse_block`, `spec_lint`'s table readers with
  `gates.split_row`, and the capped reads with one helper; share `num` and `ts`, keeping `report_table`'s copy under a
  differential test; add properties 8 and 10. Behaviour (trust): the copies differ today, the maintainer merges.
  Characterise first: ready sections 11b to 11e, o8 gate rows, property 1, and the differential properties on the old
  copies, whose disagreements become the PR's listed deltas. Proves it: G2, G3, G4, G6 — [REQ-V110-11]
  [REQ-V110-17] [REQ-V110-18]
- [ ] 15 Split `spec_lint.py` into `gitrefs.py` (hardening env once), `cites.py` and `platform.py`, and point `ready`,
  `sort_diff`, `provenance` and `tiers` at `gitrefs`; code moves verbatim; add property 9; lower the pin. Move, the
  controller merges. Characterise first: G2, selftest sections 1 to 13a, 27 and 5; property 9 green on the unmoved
  code. Proves it: G1, G2, G3, G4 — [REQ-V110-11] [REQ-V110-13] [REQ-V110-17]
- [ ] 16 Move `evidence`, `earned` and `findings` out of `tiers.py` into `kit/scripts/evidence.py`; lower the pin.
  Move, the controller merges. Characterise first: selftest 13c3, 13e and 14 unchanged. Proves it: G1, G3 —
  [REQ-V110-11] [REQ-V110-13]
- [ ] 17 Add a timeout and the scrubbed environment to every kit git call through `gitrefs.git`, converge the
  orchestrator's spawns and child envs on `run_group` and `child_env`, delete the dead code, fix `spec_sync_check`
  block mode and the bare `--range`, and add the Python 3.8 compile to the Docker G1. Behaviour (trust), the
  maintainer merges. Characterise first: a planted `.gitignore` FIFO exits 2 (red first); `preflight` after a clean
  exit and its rc type (red first); the sync-check block-mode and bare `--range` cases (red first); the readme
  section; an old config with `"report": "file"` loads. Proves it: G1, G2, G3, G4, G6 — [REQ-V110-08] [REQ-V110-09]
  [REQ-V110-10] [REQ-V110-15]
- [ ] 18 Run a fresh whole-repo audit by a reviewer that wrote none of this code, file it in `docs/reviews/`, and lower
  every pinned budget to the new sizes; done when it finds no Must-fix or Should-fix issue. The controller merges;
  the maintainer reads the report. Proves it: G1 to G4 and G6 — [REQ-V110-19] [REQ-V110-13]
