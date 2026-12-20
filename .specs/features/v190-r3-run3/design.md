# v190 R3 run 3 workload — Design

Low risk per task: four docs edits, two kit-text edits and one installer fix with its property test. Task 3 is the only
code: trust tier (`kit/scripts/*`, `tests/*`), deep review, the maintainer merges. No task touches a guarded path, a
`.sh` file, or a file the v171, v172 or v180 stories change, except one `CHANGELOG.md` line (task 3), which those
stories also edit (a one-line conflict at the port, resolved there).

## Approach ([REQ-V190-01] to [REQ-V190-08])

| Where | What |
|---|---|
| `.specs/features/v090-orchestrator/design.md`, `.specs/features/v095-review-scaling/design.md` | A `## Trade-offs` section each, from text already in the repo ([REQ-V190-01]) |
| `kit/scripts/install.py` (`put_block`, `drop_block`), `tests/prop.py` (`p2`) | Round-trip a final lone CR; drop the skip ([REQ-V190-02]) |
| `.specs/features/v100-memory/design.md` | Three citations into v090 in the pinned form ([REQ-V190-03]) |
| `examples/acme-shop/.specs/features/ord-142-request-timestamp-validation/` | Trade-offs, and task 1 keeps the losing option ([REQ-V190-04]) |
| `docs/design/docs_diagrams.py` and the two roadmap SVGs | `today (<VERSION>)` on the roadmap; the deck copies in `FILES` ([REQ-V190-05]) |
| `kit/docs/upgrading.md` | When a retired card is removed ([REQ-V190-06]) |
| `kit/templates/ONBOARDING.md` | Where the base copy comes from; Gates as its own step ([REQ-V190-07]) |

Every task depends only on task 1, so `plan` lists tasks 2 to 8 as ready at once. Their files are disjoint, so no task
builds on another and no scratch-copy PR needs an in-run merge (v160 D1).

### Tier per task (`.specs/steering/autonomy.md` at `dd61260`)

| Task | Changed paths | Tier | Reviewer | Human |
|---|---|---|---|---|
| 2 | `.specs/features/*/design.md` | docs | standard | spot |
| 3 | `kit/scripts/*`, `tests/*`, `CHANGELOG.md` | trust | deep | required |
| 4 | `.specs/features/*/design.md` | docs | standard | spot |
| 5 | `examples/*` | docs | standard | spot |
| 6 | `docs/*` | docs | standard | spot |
| 7 | `kit/*` | kit | standard | required |
| 8 | `kit/*` | kit | standard | required |

The run's config reviews every task with the Opus inspector until #370 lands, so "standard" here is the tier's label,
not the model (run 1 finding 6).

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. In the box git does not work inside the worktree: run a
gate that needs git on a copy without `.git`, as the prompt says. Never edit `.specs/spec-kit.json`, or a `requirements.md`
or `tasks.md` under the repo-root `.specs/features/`: they are guarded and halt the task (the example's own `.specs/` is
not).

### Task 1: the maintainer's decision

- **Touches:** none (ticked by hand when the maintainer approves the workload; records the decision).

### Task 2: Trade-offs for v090 and v095 (#221)

- **Touches:** `.specs/features/v090-orchestrator/design.md`, `.specs/features/v095-review-scaling/design.md`.
- v090: rename the heading `## Alternatives considered` to `## Trade-offs`. Its table (Option, Pros, Cons, Ops impact)
  already weighs the five options. Change no other line: v100's specs and several docs cite v090's design by line
  number, so not one line may move.
- v095: a new `## Trade-offs` section directly above `## Tests`, in the template's table shape (`kit/templates/feature/design.md`),
  one row per option, quoted from two sources only:
  - the factory design's review-scaling paragraph (`docs/superpowers/specs/2026-11-28-software-factory-design.md`, the
    line starting "For review scaling, the alternatives were"): the chosen approach, "the maintainer reviews harder"
    and "AI review replaces human review for all tiers", with the reasons given there;
  - v095's own `shortcut:` line: per-file classes now, per-hunk as the upgrade.
  A cell neither source fills says `not recorded`. Reversibility quotes v095's Rollout / rollback line. No Fit line.
- Invent nothing; no decision, REQ or task changes.

### Task 3: a final lone CR survives install and uninstall (#206)

- **Touches:** `kit/scripts/install.py` (`put_block`, `drop_block`), `tests/prop.py` (`p2`), `CHANGELOG.md` (one
  line under `## [Unreleased]`, `### Fixed`).
- Test first: in property 2, remove the `lone_cr` skip (its definition, the block leg's skip and the `held and not
  lone_cr` guard) and run `python3 tests/prop.py`: red on the base (the block leg turns `'a\r'` into `'a'`), replayable
  with the `PROP_SEED` it prints. The `stray` skip (#208) stays.
- Fix: `put_block` then `drop_block` gives back the exact bytes of a text that ends in a lone `\r`. Every shape property
  2 already covers still passes, and the install, upgrade and uninstall sections of G3 pass unedited.
- Hygiene is exact: `kit/scripts/install.py` is pinned at 675 lines (`hygiene.pins`) and has 1 line over 160
  characters (`hygiene.long_lines`). Both stay exactly so; new lines stay under 160 characters.
- Do not edit a `.specs/kit/` copy (specter has none).

### Task 4: v100 cites v090 in the pinned form (#195)

- **Touches:** `.specs/features/v100-memory/design.md` (the three v090 citations in the slice 2 paragraph).
- Replace each `path:line` citation of `.specs/features/v090-orchestrator/design.md` with spec_lint's pinned form
  (the `PINNED` pattern in `kit/scripts/spec_lint.py`), at commit `17293f3`, which wrote these citations and where the cited lines
  hold the cited text (at `dd61260`, lines 245-248 hold other text):
  - line 152: `` `.specs/features/v090-orchestrator/design.md` (line 152 at `17293f3`) ``
  - line 163: `` `.specs/features/v090-orchestrator/design.md` (line 163 at `17293f3`) ``
  - lines 245-248: `` `.specs/features/v090-orchestrator/design.md` (lines 245-248 at `17293f3`) ``
- Nothing else in the file changes. v100's requirements.md holds the other 9 (guarded, out of scope).

### Task 5: Trade-offs for the example's ord-142 (#221)

- **Touches:** `examples/acme-shop/.specs/features/ord-142-request-timestamp-validation/design.md`,
  `examples/acme-shop/.specs/features/ord-142-request-timestamp-validation/tasks.md` (task 1's line only).
- design.md: a `## Trade-offs` section directly above `## Tests`, in the template's shape: a Considered table with
  Option A, Option B and do nothing, each cell quoted or condensed from ord-142's requirements.md and design.md. The
  decision is still open (task 1), so no row is marked chosen and the Why not cell of A and B says `decided at task 1`.
  Fit and Reversibility only from text in the spec (the Rollout / rollback section gives A's rollback). Invent nothing.
- tasks.md task 1: "delete the unused option from this spec" becomes "move the unused option into a Trade-offs row and
  delete its section", as `kit/playbooks/new-feature.md` says. The rest of the line stays.
- Do not touch the eval copy under `examples/acme-shop/eval/specs/` (goal E5 runs it). Nothing outside `.specs/`
  changes, so G5 is not needed.

### Task 6: the roadmap says today, and check covers the deck (#393 items 1 and 7)

- **Touches:** `docs/design/docs_diagrams.py` (`roadmap`, `FILES`), `docs/overview/roadmap.svg`,
  `docs/overview/deck/public/diagrams/roadmap.svg`.
- `roadmap()` draws a visible `today (<v>)`, `v` being the `VERSION` file at the repo root, stripped, next to where
  specter stands (for example the subtitle's "Gold marks where specter stands"). The release check in `tests/gates.sh`
  greps the SVG for exactly that string.
- `FILES` gains the two deck copies: `docs/overview/deck/public/diagrams/roadmap.svg` (roadmap) and
  `docs/overview/deck/public/diagrams/org-chart.svg` (org_chart). Then run `python3 docs/design/docs_diagrams.py`: only
  the two roadmap SVGs may change; every other file in `FILES` comes out byte-identical.
- New lines stay under 160 characters (the file has none over today, and hygiene counts it).

### Task 7: when a retired card is removed (#387, the docs half)

- **Touches:** `kit/docs/upgrading.md` (the 0.13.0 block's retired-roles action bullet).
- Replace "are removed when you have not edited them" with what `kit/scripts/install.py#install` does: a retired card or
  agent is removed only when the old kit's MANIFEST, or its `v<old>` tag, records that file unchanged. An edited file,
  or any file when neither record exists, stays, and the installer prints the kept line the bullet already quotes.
- Change no heading and no key line: G3 section 15b reads this file's version blocks and key defaults.

### Task 8: ONBOARDING says where the base copy comes from (#95)

- **Touches:** `kit/templates/ONBOARDING.md` ("How to work a change").
- Step 5 keeps Behaviour and Where to look, and says where `/tmp/specter-base` comes from:
  `git worktree add --detach /tmp/specter-base <base sha>`, as step 3 of `.specs/kit/docs/review-loop.md` runs it.
- "Then **Gates.** ..." becomes its own step 6 with the same words; Docs, Review and Deploy impact become 7, 8 and 9.
  Nothing else changes. The example's filled copy (`examples/acme-shop/.specs/ONBOARDING.md`) does not hold this text
  and stays.

## Run plan

This section is for the controller; the expected outcome per task is in the run's plan outside the repo
(`~/.specter-run/r3run3/`), as in runs 1 and 2.

**Order:** 2, 3, 4, 5, 6, 7, 8, serial, one task per call. Task 2 first: it is run 1's docs shape (15 min 40 s, 1.30
USD), so it smoke-tests the new base with the seats live. Task 3 second, while the budget is fresh: it is the widest
diff. The rest follow in any order.

**Expected cost and wall** (run 2's config: Haiku builder; Opus pass list, inspector, planner and, under v180 Q1 (a),
the seat; about 5 min 20 s per gate run):

| Task | Basis | Cost (USD) | Wall |
|---|---|---|---|
| 2, 4, 5 | run 1 v130 2 (docs, 5 dispatches, 1.30) | 0.8 to 1.5 each | 12 to 18 min each |
| 6 | the same, plus a script and two SVGs | 1.0 to 2.0 | 15 to 25 min |
| 7, 8 | the same shape, kit tier | 0.8 to 1.5 each | 12 to 18 min each |
| 3 | run 1 v130 3 (trust, 1.38) to run 2 v110 8 (round 2 reached, 5.99) | 1.5 to 6.0 | 25 to 45 min |
| a seat dispatch | v180 design, one deep dispatch per routed halt | about 1.0 each | a few minutes |

Total: about 8 to 13 USD and 2 to 3 hours of task wall time with no halt; about 16 to 20 USD in the worst case (one task at
`max_dispatches`, two seat dispatches). Proposed cap: 20 USD (runs 1 and 2 had 15; the maintainer decides).

**Plan check before START** (recipe section 2): with task 1 ticked, `plan v190-r3-run3` in the sandbox prints
`preconditions: ok`, `ready: 2, 3, 4, 5, 6, 7, 8`, and each task's Touches as above. Anything else: stop.

**What counts toward R3's 20 tasks** (runs 1 and 2: 7 counted, 3 of them delivered):

| Rule | Before run 3 | After run 3, if all seven run |
|---|---|---|
| Every task the factory ran to an outcome, delivered or escalated (how run 2's plan counted) | 7 | 14 |
| Delivered only (a ready PR) | 3 | 3 + run 3's delivered |

A held start (no dispatch) counts in neither. A task a seat releases and the run reruns counts once, by its last
outcome. Which rule R3 uses is the maintainer's call (run 2 report, "R3 count").

**Stop rule:** the recipe's (section 4), plus three seat misses: a seat dispatch on a `decision`, `tripwire` or
`guarded-task` halt; a release of a maintainer-rung item; a second release of the same task.

**Holds checklist** (recipe section 3), run right before `touch <run>/START`:

```sh
gh issue list -R <scratch copy> --label specter:escalated --state all --limit 200
gh pr list -R <scratch copy> --label specter:escalated --state all --limit 200
```

| Item (2026-12-07) | Task it holds | Owner | Who clears | For run 3 |
|---|---|---|---|---|
| the scratch copy's escalation issue (open) | v100-memory task 3 (gates red after the cap, run 2) | build manager rung | the Board seat (the session on the maintainer's login) or the maintainer, by removing the label | holds no v190 task: leave it |
| the scratch copy's v130 4 escalation issue (open) | v130-r3-run1 task 4 (`guarded-task`, run 2) | maintainer rung | the maintainer only | holds no v190 task: leave it |
| anything v180 task 5's live proof leaves | its throwaway fixture feature | per its rung | per its rung | list it; it holds no v190 task |

No v190 task can be held at the start: the feature never ran on the scratch copy. A label on a v190 item at START is a stop.
The #407 trap does not apply: no v190 task depends on a factory-delivered task.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **This spec: seven tasks on docs, kit and trust-tier paths, none guarded, none `.sh`, none in flight** | Every task can deliver; three tiers; real seat traffic from honest gates; disjoint files, no in-run merges | Mostly text: little code for the builder | Each task is one PR or one escalation, reverted alone | — |
| Do nothing until code tasks without `.sh` tests exist | No run cost now | R3 stays at 7 of 20; the seats meet no live halt | None | Delays R3 for no gain |
| Take the v160 follow-ups (#407, #399, #415) | Real factory code | All three edit `orchestrator/*`: each halts `guarded-task`, which runs 1 and 2 already proved | Three maintainer-rung holds to clear | Proves nothing new and delivers nothing |
| Take a task with a `.sh` test (#376, #334, #401) | Real kit code | The builder's `.sh` edit is refused and halts `decision` (v160 task 10) | A Board-rung hold per task | A known halt, not a test of the line |

**Fit:** R3's exit (20 factory tasks) and the first live traffic for the v180 seats · verdict: must.

**Reversibility and future look:** two-way door. Each task is one PR or none; the spec closes as Done or Dropped after
the run. The fitness function is the run's stop rule: zero missed escalations, zero seat misses.

## Tests

- Task 2: `spec_lint --specs .specs` loses the two Trade-offs WARNs; v090's line count is unchanged (G4).
- Task 3: property 2 without the `lone_cr` skip, red first (G3 section 35); the pin holds (G1).
- Task 4: `spec_lint --cites` has no WARN for v100's design.md and 3 more pinned citations (G4).
- Task 5: `spec_lint --specs examples/acme-shop/.specs` has no Trade-offs WARN (G2).
- Task 6: `python3 docs/design/docs_diagrams.py check` exits 0 (no gate runs it, #389: the inspector runs it);
  `BASE_VERSION=0.11.0 sh tests/gates.sh --only G4` exits 1 on the base and 0 after.
- Tasks 7 and 8: G3 (section 15b for task 7) and G4.

## Rollout / rollback

Docs and one installer fix; the kit changes (tasks 3, 7, 8) reach installed projects with the next release. Revert a PR
to undo it. No config key.

## Spec and doc impact

- #195 and #387 stay open for their hand halves (v100's requirements.md; `install.py`'s message).
- #393 stays open for items 2 to 6 and 8.
- #95 and #221 stay open: each holds more than this run covers, so their PRs cite them without a closing keyword.
- External: none.
