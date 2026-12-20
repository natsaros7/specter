# V241 Run recipe: build the box image on the run's Docker profile — Design

Low risk: one hand-run doc, no code, no trust-layer file. Inspection on the standard tier is enough.

## Approach ([REQ-V241-01] [REQ-V241-02] [REQ-V241-03] [REQ-V241-04] [REQ-V241-05])

| Where | What |
|---|---|
| `tests/live/factory/README.md`, section 1 | Insert the new step 2 below, right after step 1 (the checkout on `main`); renumber today's steps 2 to 8 to 3 to 9. Nothing else in the file changes. ([REQ-V241-01] to [REQ-V241-04]) |

The new step, verbatim (indent continuation lines by three spaces, as the other steps do; every line under 160 characters):

```markdown
2. Check the box image on the Docker profile the run will use (the Colima profile, `DOCKER_CONTEXT` or `DOCKER_HOST` of the shell that
   starts the driver): `docker image inspect specter-box:0.2 >/dev/null`. When it is missing, build it from this checkout:
   `docker build -t specter-box:0.2 orchestrator/container`. A new profile needs this once: each profile has its own images. The tag
   follows `box_image` in `<run>/config.json` (default `specter-box:0.2`); use that tag in both commands. Skipped, the first dispatch
   fails (`Unable to find image 'specter-box:0.2' locally`) and the organizer holds the picked card (`specter:escalated`).
```

Why step 2: step 1 puts the checkout on `main`, so the image is built from `main`'s `orchestrator/container/Dockerfile`, the one the
driver runs; and it comes before the sandbox, the scratch copy and the push, so a missing image stops nothing that is half done. No other
file cites section 1's step numbers (requirements.md, Why), so the renumbering breaks no reference. v170's "step 3" is section 5's.

```mermaid
flowchart LR
  s1["1 checkout on main"] --> s2["2 box image: inspect, build if missing (new)"] --> s3["3 sandbox.sh (was 2)"] --> s9["… 9 keep last tree (was 8)"]
```

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **New step 2, after the checkout (chosen)** | Built from the `main` the driver runs; fails before any write to the scratch copy; reads in setup order | Renumbers 7 step lines | None at run time; rollback is a revert of one doc commit | — |
| Do nothing | No diff | The next run on a new profile repeats specter#475: a failed first dispatch and a maintainer-cleared hold | A hold the maintainer must find and clear by hand | The card's defect stays |
| New step 9, at the end of section 1 | No renumbering | Comes after the push and the "do not delete" note (step 8), which reads as the section's close; the image check is not about the scratch copy | Same as chosen | Weaker reading order for no real gain: nothing cites the numbers |
| A note in section 4 ("Run a task") | Next to the dispatch that fails | Too late: section 2's plan checks and section 3's holds run first, and the card asks for section 1 | Same | Out of the card's scope (other sections) |
| A pre-run check in `line.py` | Cannot be forgotten | Code in the driver; a guarded change | A new exit path to test | Out of scope by the card; a follow-up |

**Fit:** removes a setup gap that turned into a maintainer hold in the last live proof · verdict: prio

**Reversibility and future look:** two-way door: a doc edit, reverted in one commit. A later code check (`line.py`) can replace or back
the step; this step does not block it.

## Decisions

### Q1 Where in the recipe does the image step go?
The card asks for section 1, before the run starts, with the later numbering still reading right. A two-way wording choice inside the
card; settled by the planner, so the builder does not choose.
- a: section 1, new step 2 after the checkout — built from main's Dockerfile, before any write to the scratch copy; renumbers steps 2-8
- b: section 1, new step 9 at the end — no renumbering; reads after the section's close and away from the checkout it builds from
- recommended: a
- decided: a 2026-12-11 planner (spec station; two-way door inside the card)

## Tests

- The step's text: `grep -n "docker image inspect specter-box:0.2" tests/live/factory/README.md` and `grep -n "docker build -t
  specter-box:0.2 orchestrator/container"` each print one line inside section 1; `box_image`, `once`, `specter:escalated` and
  `Unable to find image` appear in the same step.
- Numbering: `awk '/^## 1\./,/^## 2\./' tests/live/factory/README.md | grep -oE '^[0-9]+\.' | tr '\n' ' '` prints
  `1. 2. 3. 4. 5. 6. 7. 8. 9. `.
- Only section 1 changes: `diff` of the base and new recipe shows the inserted step and the seven renumbered lines (`2.`→`3.` … `8.`→`9.`)
  and nothing outside lines 7 to 21 of the base file.
- Line length: `awk 'length>160' tests/live/factory/README.md | wc -l` prints the same count as before (0 today).
- The gates: `sh tests/gates.sh --docker` exits 0 (G1 to G4 and G6). G5 does not apply: nothing under `examples/acme-shop/`.

## Rollout / rollback

No flag: the recipe is read by hand at the next R3 run. Rollback: revert the one doc commit.

## Spec and doc impact

- `.specs/`: none beyond this feature (specter has no `domains/` files; nothing in the Drift Register is touched).
- Docs: `tests/live/factory/README.md` section 1 only. `orchestrator/README.md` (line 190 at `efe72d6`) already says to build the image and stays.
- Deploy impact: none.
