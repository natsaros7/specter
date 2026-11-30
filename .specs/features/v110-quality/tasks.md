# v110 Whole-repo quality pass — Tasks

Deploy impact: installed projects see seven behaviour changes on upgrade. Uninstall keeps edited files, records the
hook in MANIFEST and, with no MANIFEST, moves files to `.specter-uninstalled/` instead of deleting them (task 4).
`spec_lint --cites` accepts `path#symbol` and the sha-pinned plain-text form and warns on `path:line` into touched code
or another feature's spec (task 1). File names in `sort_diff`, `tiers` and `ready` output are cleaned by the new
`scan_text.UNSAFE` (task 3). `ready` and the `### Gates` block parsing follow one reader (task 16). The kit's git calls
time out, `spec_sync_check` block mode fails on a broken config and on a bare `--range`, and `track` and `provenance`
call gh through one wrapper (task 20). Five new kit files ship with no behaviour of their own until run or imported:
`hygiene.py` (task 5), `gitrefs.py`, `cites.py`, `members.py` (task 17) and `evidence.py` (task 18). Everything else
is specter's own code and tests.

## ▶ Resume here (2026-11-30)

- **Goal.** Fix the audit's verified bugs, split `task.py`, `specter_run.py`, `spec_lint.py`, `tiers.py` and both
  selftests along real seams with no other behaviour change, and add the checks that stop the growth (#110, #159).
- **Branch.** `spec/v110-quality` (worktree `specter-wt-v110`). Spec only, not pushed. Status `Proposed`.
- **Now.** The maintainer approves the spec and answers O1 (design.md). Then task 1.
- **Merging.** The maintainer merges 9 tasks (1, 2, 3, 4, 5, 10, 15, 16, 20; task 4 is the maintainer's until O1 says
  otherwise); the controller merges the other 12 at D1's bar. design.md, "Kinds of PR", has the table.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured), and G5 when it touches
  `examples/acme-shop/` outside `.specs/`. One section first: `SELFTEST_ONLY=<id> sh tests/selftest.sh`. The
  "proves it" gate below is the one the task's new or characterisation tests run in.

- [ ] 1 Add `path#symbol` citations, accept the sha-pinned plain-text form, and add the WARN on `path:line` into a file
  the feature's design touches or into another feature's spec (#159 items 1 and 2); then convert every `path:line` into
  a file a later task touches. Behaviour (trust), the maintainer merges. Characterise first: a new selftest section
  (symbol found, missing, ambiguous; plain-text form passes unwarned; both WARNs keep rc; no WARN into untouched code),
  red first; the acme `--cites` count unchanged. Proves it: G2, G3, G4 — [REQ-V110-03]
- [ ] 2 Guard `read_stdout` with `num` (moved into `orchestrator/stream.py`), send fix rounds the last gate output only
  (`GATE_OUT_MAX` 64 000 bytes, `errors="replace"`), cut the planner's diff at `DIFF_MAX` 200 000 bytes, slice the
  board to `MAX_RUNS` and render it on step-closing events only. Behaviour (trust), the maintainer merges. Characterise
  first: o10 huge-int cost (red first), o4 big and non-UTF-8 output within the caps, o8 with 60 journals and an exact
  render count. Proves it: G6 — [REQ-V110-01] [REQ-V110-06] [REQ-V110-07]
- [ ] 3 Move the scanner loader into `orchestrator/scan.py` and make the Foreman halt as a decision, with the fixed
  reason, when it cannot load; add `scan_text.UNSAFE` for `sort_diff`, `tiers` and `ready`, with `escalation.clean`'s
  copy pinned equal to it. Behaviour (trust), the maintainer merges. Characterise first: o11 scanner missing gives a
  decision Halt (red first); section 28 bidi and zero-width file names (red first); the board's fail-open case
  unchanged. Proves it: G3, G6 — [REQ-V110-04] [REQ-V110-05]
- [ ] 4 Record the pre-commit hook in `OWNED` and MANIFEST; make uninstall keep files that differ from their MANIFEST
  blob and list them under `Kept (edited)`, and with no MANIFEST move every recognised file to `.specter-uninstalled/`
  instead of deleting it; install's globals into a context object. Behaviour (other): the maintainer merges until O1
  says otherwise. Characterise first: section 6 with MANIFEST (edited agent, skill, hook and `.mdc` survive and are
  listed) and without it (nothing deleted, bytes unchanged under the backup dir), both red first.
  Proves it: G3 · after: 1 — [REQ-V110-02]
- [ ] 5 Add `kit/scripts/hygiene.py` (size ratchet with today's sizes pinned, a function budget of 80 with the named
  exceptions `tiers.evidence` and `lint_all`, each with a `shortcut:` comment naming task 19, and the `VAR=x func`
  lint); make G1 list every shell file with `find`, fail on an empty list and run hygiene; make AGENTS.md's G1 to G4
  and G6 rows `sh tests/gates.sh --only Gn`, keep G5's own command as a stated exception, and add the G4 check.
  Behaviour (trust), the maintainer merges; HUMAN-REQUIRED for AGENTS.md (`/writing-for-agents`). Characterise first:
  a hygiene section (over budget, ratchet shrink and grow, new file, unlisted long function, empty tree, `VAR=x func`
  hit, advisory and miss); planted syntax errors in `kit/hooks/pre-commit` and a fake turn G1 red on the host and in
  Docker; G1 in an empty temp dir exits non-zero. Proves it: G1, G3, G4 — [REQ-V110-13] [REQ-V110-14] [REQ-V110-15]
  [REQ-V110-16]
- [ ] 6 Add `tests/prop.py` and properties 1 to 7 and 9, with no product change: 5 and 6 against today's
  `TaskRun.screened` and `parse_review` in `orchestrator/task.py`, 9 against today's `spec_lint.CITE` and
  `parse_ranges`, so all are green on unmoved code and follow the functions through the moves. Tests, the controller
  merges. Characterise first: the properties themselves, green with a fixed seed and then random seeds; planting the old
  `read_stdout` fails property 1 and prints a replayable seed; a property red on today's code goes to a behaviour task.
  Proves it: G3, G6 — [REQ-V110-17] [REQ-V110-18]
- [ ] 7 Split `tests/selftest.sh` into `tests/lib.sh` and `tests/sections/*.sh`, sections moved verbatim; the runner
  sources the files into one shell as today, so `fail`, `DEPS` and `SELFTEST_ONLY` behave exactly as before. Move
  (tests), the controller merges. Characterise first: the sorted section-id list before and after is identical. Proves
  it: G1, G3 — [REQ-V110-11]
- [ ] 8 Replace the eight PR-text and six profile fixture writers with `pr_text` and `profile` in `tests/lib.sh`, and
  rename the redefined one-letter helpers. Move (tests), the controller merges. Characterise first: task 7 green; the
  diff is fixture code only. Proves it: G3 — [REQ-V110-11]
- [ ] 9 Split `orchestrator/selftest.sh` into `orchestrator/tests/lib.sh` and `o1.sh` to `o11.sh`, sections moved
  verbatim, runner semantics unchanged; one fake gh shared with `tests/lib.sh`, the sections' assertions unchanged.
  Move (tests), the controller merges. Characterise first: the sorted section-id list is identical. Proves it: G1, G3,
  G6 — [REQ-V110-11]
- [ ] 10 Replace both runners with one shared runner: every section in its own subshell, every failure printed, skips
  counted, `N failed of M`, rc 1 on any failure, `SELFTEST_ONLY` and `ORCH_SELFTEST_ONLY` kept with the empty-run
  failure; update `tests/gates.sh`, `.githooks/pre-push` and AGENTS.md's map rows. Behaviour (trust), the maintainer
  merges; HUMAN-REQUIRED for AGENTS.md (`/writing-for-agents`). Characterise first: the meta-check (two failing
  sections in one file plus a failing file print three failures, rc 1; an empty `ORCH_SELFTEST_ONLY` run fails), red
  on the old runner. Proves it: G1, G3, G6 — [REQ-V110-12]
- [ ] 11 Split `specter_run.py` into `procs.py`, `config.py`, `journal.py`, `runner.py`, `specs.py` and a thin CLI,
  with public names and no circular import; code moves verbatim; `board_queue.OWNER` stays a copy under an equality
  check against `track.OWNER`. Move, the controller merges. Characterise first: o1 to o3 and o6 green unchanged; o9's
  static Halt check covers the new files; property 4. Proves it: G6 — [REQ-V110-11] [REQ-V110-18]
- [ ] 12 Move the stdout and report parsers into `orchestrator/stream.py` (`board_model` imports its `USAGE`) and the
  review and PR-text parsing into `orchestrator/review.py`. Move, the controller merges. Characterise first: properties
  1, 5 and 6 green before and after; o10 and o11 unchanged. Proves it: G3, G6 — [REQ-V110-11] [REQ-V110-17]
- [ ] 13 Move gate running (`gates`, `gates_host`, `gate_container`, `env_fault`, `preflight`, `gates_env`,
  `check_gates`) into `orchestrator/gatebox.py`. Move, the controller merges. Characterise first: o4, o6 and o7
  unchanged; property 3. Proves it: G6 — [REQ-V110-11]
- [ ] 14 Move the containment checks verbatim into `orchestrator/verify.py` as functions that take the run (`self.`
  becomes `run.`, nothing else), and the PR text and push into `orchestrator/publish.py`, leaving `task.py` the loop
  (about 300 lines); lower its pin to 400. Move, the controller merges. Characterise first: o4, o5 and o7 tripwire
  cases unchanged. Proves it: G1, G6 — [REQ-V110-11] [REQ-V110-13]
- [ ] 15 Turn `verify.py`'s functions and the run state they read (`sandbox`, `base_wt`, `task_wt`, `adm`, `work`,
  `inv`) into a `Workspace` class. Behaviour (trust): it rewires the containment checks, the maintainer merges.
  Characterise first: o4, o5 and o7 tripwire cases and every o-section that halts on containment unchanged. Proves it:
  G6 — [REQ-V110-11]
- [ ] 16 Replace the `### Gates` block readers with one `gates.parse_block`, `spec_lint`'s table readers and
  `parse_review` with `gates.split_row`, and the capped reads with one helper; share `num` and `ts`, keeping
  `report_table`'s copies under a differential test; add properties 8 and 10. Behaviour (trust), the maintainer merges.
  Characterise first: ready sections 11b to 11e, o8 gate rows, property 1, and the differential properties on the old
  copies, whose disagreements join the known deltas in the PR's list. Proves it: G2, G3, G4, G5, G6 — [REQ-V110-20]
  [REQ-V110-11] [REQ-V110-17] [REQ-V110-18]
- [ ] 17 Split `spec_lint.py` into `gitrefs.py` (hardening env once), `cites.py` and `members.py`, and point `ready`,
  `sort_diff`, `provenance` and `tiers` at `gitrefs`; `provenance` imports `REPO` from `track`; code moves verbatim;
  lower the pin. Move, the controller merges. Characterise first: G2, selftest sections 1 to 13a, 27 and 5; property 9
  green before and after. Proves it: G1, G2, G3, G4 — [REQ-V110-11] [REQ-V110-13] [REQ-V110-17]
- [ ] 18 Move `evidence`, `earned` and `findings` out of `tiers.py` into `kit/scripts/evidence.py`; lower the pin.
  Move, the controller merges. Characterise first: selftest 13c3, 13e and 14 unchanged. Proves it: G1, G3 —
  [REQ-V110-11] [REQ-V110-13]
- [ ] 19 Split `evidence.evidence` and `spec_lint.lint_all` into functions under 80 lines and empty hygiene's function
  exception list. Move (split), the controller merges. Characterise first: selftest 13c3, 13e, 14 and sections 1 to
  13a unchanged; G2. Proves it: G1, G2, G3 — [REQ-V110-11] [REQ-V110-13]
- [ ] 20 Add a timeout and the scrubbed environment to every kit git call through `gitrefs.git`, converge the
  orchestrator's spawns and child envs on `run_group` and `child_env`, merge the gh wrappers and the worktree-add
  copies, delete the dead code, fix `spec_sync_check` block mode and the bare `--range`, and add the Python 3.8
  compile to the Docker G1. Behaviour (trust), the maintainer merges. Deltas beyond REQ-V110-08 to 10: the gh timeout
  and error line become one (60 s in `board_queue.refresh`, 120 s in `track.gh` and `provenance.run` today);
  `task.review` and `_lint` gain `task.setup`'s HEAD check after `worktree add`. Characterise first: `gitrefs.git` with
  `timeout=2` on a `.gitignore` FIFO exits 2 (red first); `preflight` after a clean exit and its rc type (red first);
  the sync-check block-mode and bare `--range` cases (red first); the readme section; an old config with
  `"report": "file"` loads. Proves it: G1, G2, G3, G4, G6 — [REQ-V110-08] [REQ-V110-09] [REQ-V110-10] [REQ-V110-15]
- [ ] 21 Run a fresh whole-repo audit by a reviewer that wrote none of this code, file it in `docs/reviews/`, and lower
  every pinned budget to the new sizes; done when it finds no Must-fix or Should-fix issue. The controller merges;
  the maintainer reads the report. Proves it: G1 to G4 and G6 — [REQ-V110-19] [REQ-V110-13]
