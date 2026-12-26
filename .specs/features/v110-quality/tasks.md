# v110 Whole-repo quality pass — Tasks

Deploy impact: installed projects see three behaviour changes on upgrade in this pass (tasks 1 to 14); the rest are deferred (D3). Uninstall keeps edited files, records the
hook in MANIFEST and, with no MANIFEST, moves files to `.specter-uninstalled/` instead of deleting them (task 4).
`spec_lint --cites` accepts `path#symbol` and the sha-pinned plain-text form and warns on `path:line` into touched code
or another feature's spec (task 1). File names in `sort_diff`, `tiers` and `ready` output are cleaned by the new
`scan_text.UNSAFE` (task 3). `ready` and the `### Gates` block parsing follow one reader (task 16, deferred, D3). The kit's git calls
time out and `spec_sync_check` block mode fails on a broken config and on a bare `--range` (task 20, deferred, D3), and `track` and
`provenance` call gh through one wrapper (task 22, deferred, D3). One new kit file ships in this pass (`hygiene.py`, task 5); `gitrefs.py`, `cites.py`, `members.py` and `evidence.py` are deferred (D3).
Everything else is specter's own code and tests.

## ▶ Resume here (2026-11-30)

- **Goal.** Fix the audit's verified bugs, split `task.py`, `specter_run.py`, `spec_lint.py`, `tiers.py` and both
  selftests along real seams with no other behaviour change, and add the checks that stop the growth (#110, #159).
- **Branch.** Spec merged from `spec/v110-quality` (#169). Status `In progress`, approved 2026-11-30.
- **Now.** Tasks 1, 3 and 4 merged; 2, 5 and 6 in review. #76 is the live resume point.
- **Scope (D3).** This pass ends at task 14. Tasks 15 to 23 are deferred to the backlog; their issues stay open.
- **Merging.** D1's split, widened by D4: the controller merges every task at D1's bar. The per-task "the maintainer
  merges" text below is superseded by D4. For tasks 5 and 10 the maintainer runs `/writing-for-agents` for the
  AGENTS.md rows, and the controller merges after that. Releases and settings stay the maintainer's.
- **specter-run.** Do not point it at this feature past task 14: the deferral is plain text the orchestrator does not
  read, so it would pick up task 15.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured), and G5 when it touches
  `examples/acme-shop/` outside `.specs/`. One section first: `SELFTEST_ONLY=<id> sh tests/selftest.sh`. The
  "proves it" gate below is the one the task's new or characterisation tests run in.

- [x] 1 Add `path#symbol` citations, accept the sha-pinned plain-text form, and add the WARN on `path:line` into a file
  the feature's design touches or into another feature's spec (#159 items 1 and 2); then convert every `path:line` into
  a file a later task touches. Behaviour (trust), the maintainer merges. Characterise first: a new selftest section
  (symbol found, missing, ambiguous; plain-text form passes unwarned; both WARNs keep rc; no WARN into untouched code),
  red first; the acme `--cites` count unchanged. Proves it: G2, G3, G4 — [REQ-V110-03]
- [x] 2 Guard `read_stdout` with `num` (moved into `orchestrator/stream.py`), send fix rounds the last gate output only
  (its last `GATE_OUT_MAX` 64 000 bytes, `errors="replace"`), cut the planner's diff at `DIFF_MAX` 200 000 bytes with a
  cut marker, slice the board to `MAX_RUNS` and render it only on events that start a run or an agent step or close a
  step. Behaviour (trust), the maintainer merges. Characterise first: o10 huge-int cost (red first), o4c big and
  non-UTF-8 output within the caps with the `GATE FAILED` line and the `### Gates` block still in the prompt, and the
  diff's cut marker, o8 with 60 journals and an exact render count, o4d's gc case for the orchestrator's git maintenance.
  Proves it: G6 — [REQ-V110-01] [REQ-V110-06] [REQ-V110-07]
- [x] 3 Move the scanner loader into `orchestrator/scan.py` and make the orchestrator halt as a decision, with the fixed
  reason, when it cannot load; add `scan_text.UNSAFE` for `sort_diff`, `tiers` and `ready`, with `escalation.clean`'s
  copy pinned equal to it. Behaviour (trust), the maintainer merges. Characterise first: o11 scanner missing gives a
  decision Halt (red first); section 28 bidi and zero-width file names (red first); the board's fail-open case
  unchanged. Proves it: G3, G6 · after: 1 — [REQ-V110-04] [REQ-V110-05]
- [x] 4 Record the pre-commit hook in `OWNED` and MANIFEST; make uninstall keep files that differ from their MANIFEST
  blob and list them under `Kept (edited)`, and with no MANIFEST move every recognised file to `.specter-uninstalled/`
  instead of deleting it, the hook to the flat `.specter-uninstalled/git-hooks/pre-commit`; a hook with no MANIFEST row
  is removed only when it equals the installed kit's copy; install's globals into a context object. Behaviour (other): the maintainer merges (D2). Characterise first: section 6 with MANIFEST (edited agent, skill, hook
  and `.mdc` survive and are listed), without it (nothing deleted, bytes unchanged under the backup dir, and no `.git`
  entry under it), and with a MANIFEST that has no hook row (an edited hook is kept), all red first.
  Proves it: G3 · after: 1 — [REQ-V110-02]
- [x] 5 Add `kit/scripts/hygiene.py` (size ratchet with today's sizes pinned, a function budget of 80 with the named
  exceptions `tiers.evidence` and `lint_all` (task 19, #191, deferred) and three more for #203, each with a
  `shortcut:` comment, and the `VAR=x func`
  lint); make G1 check every shell file through `find … -exec`, fail on an empty list and run hygiene; make AGENTS.md's G1 to G4
  and G6 rows `sh tests/gates.sh --only Gn`, keep G5's own command as a stated exception, and add the G4 check.
  Behaviour (trust), the maintainer merges; HUMAN-REQUIRED for AGENTS.md (`/writing-for-agents`). Characterise first:
  a hygiene section (over budget, ratchet shrink and grow, new file, unlisted long function, empty tree, `VAR=x func`
  hit, advisory and miss); planted syntax errors in `kit/hooks/pre-commit` and a fake turn G1 red on the host and on a
  copy of the tree without `.git` (the Docker shape); a shell file whose name has a space is checked; G1 in an empty
  temp dir exits non-zero. Proves it: G1, G3, G4 — [REQ-V110-13] [REQ-V110-14] [REQ-V110-15]
  [REQ-V110-16]
- [x] 6 Add `tests/prop.py` and properties 1 to 7 and 9, with no product change: 5 and 6 against today's
  `TaskRun.screened` and `parse_review` in `orchestrator/task.py`, 9 against today's `spec_lint.CITE` and
  `parse_ranges`, so all are green on unmoved code and follow the functions through the moves. Tests, the controller
  merges. Characterise first: the properties themselves, green with a fixed seed and then random seeds; planting the old
  `read_stdout` fails property 1 and prints a replayable seed; a property red on today's code goes to a behaviour task.
  Proves it: G3, G6 — [REQ-V110-17] [REQ-V110-18]
- [x] 7 Split `tests/selftest.sh` into `tests/lib.sh` and `tests/sections/*.sh`, sections moved verbatim; the runner
  sources the files into one shell as today, so `fail`, `DEPS` and `SELFTEST_ONLY` behave exactly as before. Move
  (tests), the controller merges. Characterise first: the section-id list in run order (unsorted, as the runner
  executes them: 11e must still run before any section that leaves a `__pycache__`) and its sorted form are both
  identical before and after, pinned in `tests/sections.order` and checked by the runner. Touches `tests/lib.sh`,
  `tests/sections/*.sh`, `tests/sections.order`, `tests/selftest.sh` and `.specs/spec-kit.json` (hygiene pins). Proves
  it: G1, G3 — [REQ-V110-11]
- [ ] 8 Replace the eight PR-text and six profile fixture writers with `pr_text` and `profile` in `tests/lib.sh`, and
  rename the redefined one-letter helpers. Move (tests), the controller merges. Characterise first: task 7 green; the
  diff is fixture code only. Proves it: G3 — [REQ-V110-11]
- [ ] 9 Split `orchestrator/selftest.sh` into `orchestrator/tests/lib.sh` and `orchestrator/tests/sections/*.sh` named
  for the stations (#259), sections moved verbatim, runner semantics unchanged, with `sections.order` and task 7's order
  check. Move (tests), the controller merges. Characterise first: the section ids in order are identical. Proves it: G1,
  G3, G6 — [REQ-V110-11]
- [ ] 10 Replace both runners with one shared runner: every section in its own subshell, every failure printed, skips
  counted, `N failed of M`, rc 1 on any failure, `SELFTEST_ONLY` and `ORCH_SELFTEST_ONLY` kept with the empty-run
  failure; `DEPS` stays in the runner, which runs a needed section inside the needer's subshell, so no section body
  changes; update `tests/gates.sh`, `.githooks/pre-push` and AGENTS.md's map rows. Behaviour (trust), the maintainer
  merges; HUMAN-REQUIRED for AGENTS.md (`/writing-for-agents`). Characterise first: the meta-check (two failing
  sections in one file plus a failing file print three failures, rc 1; an empty `ORCH_SELFTEST_ONLY` run fails; on a
  full run, a needed section that fails on its own leftovers passes both alone and again inside its needer in another
  file, because each subshell gets a fresh `TMP`), red on the old runner. Proves it: G1, G3, G6 — [REQ-V110-12]
- [ ] 11 Split `specter_run.py` into `procs.py`, `config.py`, `journal.py`, `runner.py`, `specs.py` and a thin CLI,
  with public names and no circular import; code moves verbatim; `board_queue.OWNER` stays a copy under an equality
  check against `track.OWNER`. Move, the controller merges. Characterise first: o1 to o3 and o6 green unchanged; o9's
  static Halt check covers the new files; property 4. Proves it: G6 — [REQ-V110-11] [REQ-V110-18]
- [x] 12 Move `task.py`'s shared code into `halt.py`, `stream.py`, `workspace.py`, `record.py` and `dispatch.py`
  (#259 step 1, one PR with 13 and 14); `board_model`'s `USAGE` copy → `stream.USAGE`: follow-up (#264). Move, the controller
  merges. Characterise first: properties 1, 5 and 6 green before and after, property 5 patching `review._git` where
  `screened` now reads it. Proves it: G3, G6 — [REQ-V110-11] [REQ-V110-17]
- [x] 13 Move each station's methods byte for byte into its mixin module: `prepare.py`, `passlist.py`, `build.py`,
  `gaterun.py`, `review.py`, `assemble.py`, `publish.py`, `escalate.py`, and reconcile into `resume.py`. Move, the
  controller merges. Characterise first: o4 to o7 and the tripwire cases unchanged; o9 scans every module. Proves it:
  G6, `guards.py` on the moved markers — [REQ-V110-11]
- [x] 14 Leave `task.py` the line: `TaskRun` as the carrier, `to_green` the fix-round loop calling build, gates and
  review, `run_task` calling precheck and escalate; drop its pin. Move, the controller merges. Characterise first:
  a move check (every moved unit text-identical; the stripped-line diff only imports, class headers and the extracted
  entries' headers and calls). Proves it: G1, G6 — [REQ-V110-11] [REQ-V110-13]
- [ ] 15 (deferred, D3) Turn `workspace.py`'s mixin and the run state it reads (`sandbox`, `base_wt`, `task_wt`, `adm`, `work`,
  `inv`) into a `Workspace` object, and give each station a typed handoff (#259 step 2). Behaviour (trust): it rewires the containment checks, the maintainer merges.
  Characterise first: o4, o5 and o7 tripwire cases and every o-section that halts on containment unchanged. Proves it:
  G6 — [REQ-V110-11]
- [ ] 16 (deferred, D3) Replace the `### Gates` block readers with one `gates.parse_block`, `spec_lint`'s table readers and
  `parse_review` with `gates.split_row`, and the capped reads with one helper; share `num` and `ts`, keeping
  `report_table`'s copies under a differential test; add properties 8 and 10. Behaviour (trust), the maintainer merges.
  Characterise first: ready sections 11b to 11e, o8 gate rows, property 1, and the differential properties on the old
  copies, whose disagreements join the known deltas in the PR's list. Proves it: G2, G3, G4, G5, G6 — [REQ-V110-20]
  [REQ-V110-11] [REQ-V110-17] [REQ-V110-18]
- [ ] 17 (deferred, D3) Split `spec_lint.py` into `gitrefs.py` (hardening env once), `cites.py` and `members.py`, and point `ready`,
  `sort_diff`, `provenance` and `tiers` at `gitrefs`; `provenance` imports `REPO` from `track`; code moves verbatim;
  lower the pin. Move, the controller merges. Characterise first: G2, selftest sections 1 to 13a, 27 and 5; property 9
  green before and after. Proves it: G1, G2, G3, G4 — [REQ-V110-11] [REQ-V110-13] [REQ-V110-17]
- [ ] 18 (deferred, D3) Move `evidence`, `earned` and `findings` out of `tiers.py` into `kit/scripts/evidence.py`; lower the pin.
  Move, the controller merges. Characterise first: selftest 13c3, 13e and 14 unchanged. Proves it: G1, G3 —
  [REQ-V110-11] [REQ-V110-13]
- [ ] 19 (deferred, D3) Split `evidence.evidence` and `spec_lint.lint_all` into functions under 80 lines and empty hygiene's function
  exception list. Move (split), the controller merges: both are decision-script code, so the move rests on a seeded
  differential test that loads the old function from the base commit (`git show <base>:<path>`) and compares it with the
  new one on generated fixtures. Characterise first: the differential test, green on an unchanged copy; selftest 13c3,
  13e, 14 and sections 1 to 13a unchanged; G2. Proves it: G1, G2, G3 — [REQ-V110-11] [REQ-V110-13]
- [ ] 20 (deferred, D3) Kit hardening: add a timeout and the scrubbed environment to every kit git call through `gitrefs.git`, fix
  `spec_sync_check` block mode and the bare `--range`, add the Python 3.8 compile to the Docker G1, and delete the kit's
  dead code (the tiers git env block, `drift_rows`' `max_age`, `readme_check`'s stale branches). `provenance` and
  `spec_report` git calls included (`spec_report` keeps its 30 s). Behaviour (trust), the
  maintainer merges. Characterise first: `gitrefs.git` with `timeout=2` on a `.gitignore` FIFO exits 2 (red first);
  the sync-check block-mode and bare `--range` cases (red first); a 3.9-only construct turns the Docker G1 red; the
  readme section. Proves it: G1, G2, G3, G4 — [REQ-V110-08] [REQ-V110-09] [REQ-V110-10] [REQ-V110-15]
- [ ] 21 (deferred, D3) Orchestrator processes: converge the spawns and child envs on `procs.run_group` and `procs.child_env` (with
  `preflight` and `_lint`), merge the three worktree-add copies into one helper with `task.setup`'s checks, drop
  `run_task`'s unused `repo`, and accept and ignore a `runners.*.report` key. Behaviour (trust), the maintainer merges.
  Deltas beyond REQ-V110-08 and 10: `task.review` and `_lint` gain `task.setup`'s HEAD check after `worktree add`.
  Characterise first: `preflight` after a clean exit and its rc type (red first); an old config with `"report":
  "file"` loads; o4, o6 and o7 unchanged. Proves it: G6 — [REQ-V110-08] [REQ-V110-10]
- [ ] 22 (deferred, D3) Make `track.gh` (with a `timeout` argument) the one gh wrapper: `provenance.run` calls it, and `board_queue`
  loads `track.py` fail-soft, as `scanner` loads the scanner; `track.gh` turns a `RecursionError` from `json.loads` into
  `Fail`, so a deeply nested reply still fails soft. Behaviour (trust), the maintainer merges. Deltas:
  timeouts stay per caller (60 s board, 120 s kit); the error line becomes `track.gh`'s for all three; the PR lists
  the before and after. Characterise first: a deeply nested gh reply fails soft in `refresh` and raises `Fail` in
  `track.gh` (red first for `track.gh`); sections 32 and 33 and the board's refresh case unchanged except for the
  listed deltas. Proves it: G3, G6 — [REQ-V110-08]
- [ ] 23 (deferred, D3) Run a fresh whole-repo audit by a reviewer that wrote none of this code, file it in `docs/reviews/`, and lower
  every pinned budget to the new sizes; done when it finds no Must-fix or Should-fix issue. The controller merges;
  the maintainer reads the report. Proves it: G1 to G4 and G6 — [REQ-V110-19] [REQ-V110-13]
