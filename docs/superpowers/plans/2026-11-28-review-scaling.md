# Review scaling (factory phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make a big PR safe to skim: a kit script sorts every changed file into hot spot, logic or mechanical and prints
a `### Where to look` block; PRs lead with a `### Behaviour` block; `spec_lint` warns on bloated steering; the eval set
gets the planted-bug goal that decides whether a fresh-context Claude reviewer may stand in for another model family.

**Architecture:** One new stdlib script, `kit/scripts/sort_diff.py`, that reuses `tiers.py`'s hardened git helpers and
guarded globs (imported, not copied). Docs and templates carry the two PR blocks; nothing in `ready.py` enforces them
yet. One WARN in `spec_lint.py`. One new eval goal. The orchestrator (v090 slice 1) is a later plan, after the eval
baseline.

**Tech Stack:** Python 3 stdlib, POSIX sh selftest, git.

**Spec:** `docs/superpowers/specs/2026-11-28-software-factory-design.md` (sections 2, 5 and the planted-bug decision),
amending `.specs/features/v090-orchestrator/`.

## Global Constraints

- Python stdlib only; `sys.dont_write_bytecode = True` at the top of every kit script (installed kit stays free of
  `__pycache__`).
- Fail closed: a file the script can't prove mechanical is logic; an unreadable profile or git error is exit 2.
- The sort only ever raises checking. It never lowers a tier and never feeds `tiers.py`'s caps.
- No private project names anywhere in the repo, issues or docs ("other projects").
- Every gate exits 0 before a commit lands: `sh tests/gates.sh --docker` (Parser G1, Showcase G2, Gauntlet G3,
  Mirror G4).
- Conventional commits, at most 72 characters, ending `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- New `spec-kit.json` keys get a key line in `kit/docs/upgrading.md` under 0.13.0, in the existing format
  ``- key: `name` = `<json>`: prose``.

## Review Focus

- A rename with edits (similarity below 100%) must be logic, not "pure rename". Test in Task 2.
- A file that is both hot and mechanical-looking (an import-only change to a `*Security*` class) must be hot. Test in Task 2.
- A deleted source file must be logic (deleting code changes behaviour). Test in Task 2.
- A binary file (numstat `-`) must be logic, with `(binary)` in place of line counts. Test in Task 2.
- A path with spaces must print and classify correctly (use `-z` git output). Test in Task 2.

---

### Task 1: Spec the change in specter's own specs

**Files:**
- Create: `.specs/features/v095-review-scaling/requirements.md`, `design.md`, `tasks.md`

**Interfaces:**
- Produces: REQ ids `REQ-V095-01` (change sort), `REQ-V095-02` (PR blocks), `REQ-V095-03` (steering budget),
  `REQ-V095-04` (planted-bug eval goal). Later tasks cite them in their tasks.md lines.

- [ ] **Step 1:** Write the three files from the kit's feature templates, Status `In progress`, content taken from the
  design doc's sections 2 and 5 and the planted-bug decision; tasks.md lists Tasks 2 to 5 of this plan with a
  "▶ Resume here" block. Link the design doc and v090.
- [ ] **Step 2:** Run `sh tests/gates.sh --docker --only G4`. Expected: `G4 PASS` (Mirror).
- [ ] **Step 3:** Commit `docs(specs): v095 review scaling spec`.

### Task 2: `sort_diff.py`, the change sort

**Files:**
- Create: `kit/scripts/sort_diff.py`
- Modify: `tests/selftest.sh` (new section `28`, after `27d`)
- Modify: `kit/docs/upgrading.md` (0.13.0 block: two key lines)

**Interfaces:**
- Consumes: `tiers.git`, `tiers.hit`, `tiers.profile_at`, `tiers.guarded_globs` (import `tiers` from the script's own
  directory; call them as `tiers.main` does).
- Produces:
  - CLI: `python3 sort_diff.py --range <base>...<head> [--specs .specs] [--json]`. Exit 0 with the block on stdout;
    exit 2 on a bad argument, unreadable profile or git failure, message on stderr.
  - `sort_files(root: Path, base: str, head: str, config: dict, guarded: list[str]) -> list[dict]`, each dict
    `{"path", "old_path", "status", "added", "deleted", "class": "hot"|"logic"|"mechanical", "reason"}`;
    `added`/`deleted` are `None` for binary files.
  - `render(rows: list[dict]) -> str`: the `### Where to look` block.
  - `--json` prints `{"files": rows, "mechanical_lines": int, "logic_lines": int, "hot_lines": int}` (later used by
    the orchestrator's size cap).
- Config keys (`spec-kit.json`): `hot_globs` (list; when present it replaces the defaults below) and
  `generated_globs` (list, default `[]`).

Rules per file, first match wins:

| Order | Class | Rule | Reason text |
|---|---|---|---|
| 1 | hot | path (or old path) hits the profile's guarded globs | `guarded path` |
| 2 | hot | path hits `hot_globs`; default `["*.proto", "*.sql", "*/db/migration/*", "*openapi*", "*/security/*", "*Security*", "*/auth/*", "*Auth*", "*Crypto*", "Dockerfile*", ".github/*", "*/helm/*", "*application*.yml", "*application*.yaml", "*application*.properties"]` | `hot glob <glob>` |
| 3 | mechanical | path hits `generated_globs` | `generated <glob>` |
| 4 | logic | deleted, or binary | `deleted` / `binary` |
| 5 | mechanical | rename or copy at similarity 100 | `pure rename` |
| 6 | mechanical | `git diff -w --ignore-blank-lines base head -- <path>` is empty | `whitespace only` |
| 7 | mechanical | every changed non-blank line matches `^\s*(import\s|from\s+\S+\s+import\s|package\s|using\s)` | `imports only` |
| 8 | mechanical | file name is `pom.xml`, `build.gradle`, `build.gradle.kts` or `package.json`, and every changed non-blank line matches `<version>[^<]*</version>`, `<[\w.-]+\.version>[^<]*</[\w.-]+\.version>` or `"version"\s*:` | `version bump` |
| 9 | logic | anything else | `logic` |

`shortcut: per-file, not per-hunk; a file with one logic hunk is all logic. Per-hunk when mechanical files with a stray
logic line start hiding real changes in the eval reports.` Recipe-rerun proof (OpenRewrite) is out of this plan.

Block format (hot first, then logic, mechanical folded):

```
### Where to look
Hot spots, read these (2 files, +5 -1):
- `api/order.proto` (+4 -1): hot glob *.proto
Logic (1 file, +30 -5):
- `order/src/main/java/OrderService.java` (+30 -5)
Mechanical, folded (41 files, +600 -600):
<details><summary>41 mechanical files</summary>

- `order/src/main/java/A.java` (+2 -2): imports only
</details>
```

A section with no files prints `Hot spots: none.` / `Logic: none.` / `Mechanical: none.`

- [ ] **Step 1: Write the failing selftest section 28.** Fixture: a git repo under `$TMP/t28` with a profile copied
  from `kit/templates/steering/autonomy.md` placeholders filled as section 13 does, and one base commit, then a head
  commit that makes exactly these changes. Assert each file's class and reason from `--json`
  (`python3 -c` with `json.load`), and the block's three headers from the plain run:
  - `api/order.proto` edited → `hot`, `hot glob *.proto`
  - `src/SecurityConfig.java` import-only edit → `hot` (Review Focus: hot beats mechanical)
  - `src/A.java` only `import` lines changed → `mechanical`, `imports only`
  - `src/B.java` reindented only → `mechanical`, `whitespace only`
  - `src/Old.java` → `src/New.java` unchanged content → `mechanical`, `pure rename`
  - `src/Moved.java` → `src/Moved2.java` with one line edited → `logic`
  - `pom.xml` only a `<version>` line changed → `mechanical`, `version bump`
  - `src/Gone.java` deleted → `logic`, `deleted`
  - `img/logo.png` changed (binary) → `logic`, `binary`, `added` is null
  - `src/with space.java` with a logic edit → `logic`, path printed with the space
  - `src/Service.java` logic edit → `logic`
  - a second run with `"generated_globs": ["gen/*"]` in `spec-kit.json` and `gen/X.java` edited → `mechanical`,
    `generated gen/*`
  - `--range nosuch...HEAD` → exit 2
- [ ] **Step 2:** Run `SELFTEST_ONLY=28 sh tests/selftest.sh` (inside the gates container:
  `sh tests/gates.sh --docker --only G3` runs all of G3; for the red check a host run of the section is fine).
  Expected: FAIL, `sort_diff.py` missing.
- [ ] **Step 3:** Implement `sort_files`, `render` and the CLI in `kit/scripts/sort_diff.py` per the table, with
  `git diff -z --numstat -M100%` and `--name-status -z -M` from `tiers.git` (it carries the replace-object and graft
  hardening). Header docstring in the style of `tiers.py` (what, exit codes, shortcuts).
- [ ] **Step 4:** Add the two key lines to `kit/docs/upgrading.md` 0.13.0.
- [ ] **Step 5:** Run `sh tests/gates.sh --docker`. Expected: G1 to G4 PASS.
- [ ] **Step 6:** Commit `feat(kit): sort_diff.py sorts a change into hot, logic, mechanical`.

### Task 3: The `### Behaviour` and `### Where to look` PR blocks

**Files:**
- Modify: `kit/docs/pipeline.md` (the PR blocks list), `kit/docs/review-loop.md` (human step: read Behaviour, then hot
  spots, then logic; mechanical only by its proof), `kit/templates/feature/tasks.md` (task 6 line names the two blocks),
  `kit/templates/ONBOARDING.md` (step 5), `README.md` (scripts list, if `tests/readme_check.py` requires every kit
  script named)
- Modify: `tests/selftest.sh` section `27d(j)` only if the template's task count changes (it must not: edit the line,
  don't add one)

**Interfaces:**
- Consumes: Task 2's CLI.
- Produces: the `### Behaviour` block format, documented in `pipeline.md`:

```
### Behaviour
- Implements: REQ-ORD-03, REQ-ORD-04
- Visible change: <what a user or an interfacing system notices, or "nothing visible">
- Proof: <acceptance scenarios or tests by name> (gates: green)
```

- [ ] **Step 1:** Edit the docs and templates above. Order of blocks in a PR: Behaviour, Where to look, Gates, Risk
  tier, Review, Verification, Readiness. State that `ready.py` does not require the two new blocks yet.
- [ ] **Step 2:** Run `sh tests/gates.sh --docker`. Expected: G1 to G4 PASS (Mirror's README check covers the scripts
  list).
- [ ] **Step 3:** Commit `docs(kit): Behaviour and Where to look PR blocks`.

### Task 4: Steering line budget in `spec_lint`

**Files:**
- Modify: `kit/scripts/spec_lint.py` (warnings list, near the `drift` warnings at ~line 690)
- Modify: `tests/selftest.sh` (new section `28b`, no DEPS needed)
- Modify: `kit/docs/upgrading.md` (0.13.0 key line)

**Interfaces:**
- Config key: `steering_max_lines` (int or null, default `200`; null turns the check off).
- Produces: `WARN steering <rel path>: <n> lines, budget <max>` for each `steering/*.md` under `--specs`, and for
  `AGENTS.md` and `CLAUDE.md` in the repo root (the parent of `--specs`), when over budget. Exit code unaffected.

- [ ] **Step 1: Write failing section 28b:** a fixture `.specs` with `steering/big.md` of 201 lines and
  `steering/ok.md` of 200, and a root `AGENTS.md` of 250 lines. Assert the output contains
  `WARN steering steering/big.md: 201 lines, budget 200` and `WARN steering AGENTS.md: 250 lines, budget 200`, does
  not mention `ok.md`, and exit is 0. A second run with `"steering_max_lines": null` prints no `WARN steering`.
- [ ] **Step 2:** Run `SELFTEST_ONLY=28b sh tests/selftest.sh`. Expected: FAIL on the first grep.
- [ ] **Step 3:** Implement in `spec_lint.py`, reading the key the way `drift_max_age_days` is read.
- [ ] **Step 4:** Add the key line to `upgrading.md`; run `sh tests/gates.sh --docker`. Expected: G1 to G4 PASS (any
  WARN on specter's own steering is fine; note it in the PR, don't trim files in this task).
- [ ] **Step 5:** Commit `feat(lint): warn when steering files pass a line budget`.

### Task 5: Planted-bug eval goal E6

**Files:**
- Modify: `examples/acme-shop/eval/goals.md` (row E6 and its section), `examples/acme-shop/eval/README.md` (how to run
  it)
- Create: `examples/acme-shop/eval/planted/` with one `.patch` per defect, each applying cleanly on top of E2's
  expected fix

**Interfaces:**
- Produces: goal E6 "reviewer catch rate". Input: E2's correct fix plus one planted defect at a time. Runner: Claude
  in a fresh context on the highest model and effort, given only the spec, the pass list and the diff. Score: defects
  caught out of 5, and false blockers on the clean diff. Decision rule (copied into goals.md): 5 of 5 caught on two runs
  and no false blocker means the maintainer may consider the rule change that lets a fresh-context top-model reviewer
  stand in for another model family at the `none` tier.

- [ ] **Step 1:** Write five patches, one defect each: (1) off-by-one in a page-size bound, (2) a missing ownership
  check on cancel, (3) an exception caught and dropped, (4) the event published twice on a retry path, (5) a test that
  asserts nothing. Each patch header names its defect in one line.
- [ ] **Step 2:** Check each applies: `git apply --check` against a scratch copy with E2's fix applied (the eval
  sandbox `sandbox.sh` gives the copy). Expected: no output, exit 0 for all five.
- [ ] **Step 3:** If any patch touches `examples/acme-shop/` outside `.specs/` and `eval/`, run Forge (G5):
  `sh tests/acme-build.sh --docker`. Patches under `eval/planted/` are not applied in the tree, so G5 normally does
  not trigger.
- [ ] **Step 4:** Run `sh tests/gates.sh --docker`. Expected: G1 to G4 PASS.
- [ ] **Step 5:** Commit `feat(eval): E6 planted-bug goal for reviewer catch rate`.

### Task 6: Release wiring

**Files:**
- Modify: `CHANGELOG.md` (Unreleased: the four items), `.specs/features/v095-review-scaling/tasks.md` (ticks and
  Resume block), `docs/overview/` only if a screenshot's output changed (none should)

- [ ] **Step 1:** Update the CHANGELOG and the v095 board.
- [ ] **Step 2:** Run `sh tests/gates.sh --docker`. Expected: G1 to G4 PASS.
- [ ] **Step 3:** Commit `docs(release): v095 review scaling in the changelog`.

## Not in this plan (by design)

- `ready.py` enforcing the two blocks, and a hot spot blocking auto-merge: factory PRs don't auto-merge while the
  reviewer is Claude only, so this waits for E6's result.
- The planner's size cap and splitting, done-before-coding pass list, hidden scenarios, container runtime, `feature`
  command: v090 slices, next plan.
- Running E6 (token spend, the maintainer's OK, tracked on #65).
