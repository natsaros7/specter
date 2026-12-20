# V241 Run recipe: build the box image on the run's Docker profile — Requirements

Status: Done 2026-12-14 (ported from a scratch copy of specter per the run recipe's section 5; task PR #640 merged at the bar)

Tracker: specter#583 (retro of the v210 live proof; seen in specter#475, run 1). Branch `story/box-image-step/integration`. Size S.

## Why

Verified on `main` 2026-12-11 (the checkout handed to the spec station; it has no readable git metadata, so no sha):

- Section 1 of `tests/live/factory/README.md` (then titled for building the scratch copy) and its steps 1 to 8 set up the
  specter checkout, the sandbox `<src>`, the scratch copy and the push. No step names the box image: `rg -n "specter-box|docker build|image"
  tests/live/factory/README.md` finds nothing.
- `orchestrator/README.md` (line 190 at `efe72d6`) says "Build the image (once, and after a version bump): `docker build -t specter-box:0.2
  orchestrator/container`". "Once" holds per Docker image store: each Docker profile (a Colima profile, a `DOCKER_CONTEXT`, a
  `DOCKER_HOST`) has its own, so a run on a profile that never built the image finds none.
- `orchestrator/core.py:103` reads `box_image` from the config with the default `specter-box:0.2`, and
  `orchestrator/dispatch.py:130` hands that image to every dispatch, so the tag to build is the config's, not a fixed one.
  `orchestrator/config.container.example.json:4` sets `"box_image": "specter-box:0.2"`.
- `orchestrator/container/Dockerfile` exists: the build context the command above names.
- What went wrong (specter#475, run 1, reported in specter#583): on a profile without the image the first dispatch failed with
  `Unable to find image 'specter-box:0.2' locally`, and the organizer held the picked card (`specter:escalated`). A setup gap became
  a hold only the maintainer may clear (`tests/live/factory/README.md` section 3, Holds).
- Step numbers of section 1 are not cited elsewhere: `rg -n "live/<harness>/README" .specs orchestrator docs kit tests CHANGELOG.md` finds
  `orchestrator/README.md` (line 337 at `efe72d6`) (no step number), v200's requirements ("section 1", no step) and v170's design ("step 3", which is
  section 5's port step). No test reads the recipe: `rg -ln "<section 1 title>" tests orchestrator/tests kit/scripts` finds only the recipe.

## User story

As the maintainer (or the session) setting up an R3 run, I want section 1 of the recipe to make me check and, if needed, build the
box image on the Docker profile the run will use, so that the first dispatch does not fail and leave a hold I must clear.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V241-01] | **Section 1 checks the box image before the run.** Section 1 of `tests/live/factory/README.md` holds one new step that, on the Docker profile the run will use, checks the image with `docker image inspect specter-box:0.2` and, when it is missing, builds it with `docker build -t specter-box:0.2 orchestrator/container` from the specter checkout. | Reading section 1: the step is step 2, right after the checkout step, and holds both commands verbatim and the words "from the specter checkout" (or "from this checkout"). |
| [REQ-V241-02] | **The step says when and which tag.** The step says a new Docker profile needs it once, and that the image tag follows `box_image` in the run's config (default `specter-box:0.2`), to be used in both commands. | The step's text names "once", a new profile, `box_image`, `<run>/config.json` and the default `specter-box:0.2`. |
| [REQ-V241-03] | **The step says what skipping it costs.** The step quotes the failure (`Unable to find image 'specter-box:0.2' locally`) and says the organizer then holds the picked card (`specter:escalated`). | The step's text holds the quoted error and `specter:escalated`. |
| [REQ-V241-04] | **Numbering still reads.** The steps after the new one are renumbered so section 1 reads 1, 2, … 9 with no gap or repeat, and every other line of the recipe is unchanged. | `awk '/^## 1\./,/^## 2\./' tests/live/factory/README.md \| grep -oE '^[0-9]+\.'` prints `1.` to `9.` in order; `diff` of the old and new recipe shows only section 1's new step and the renumbered step lines 2 to 8 → 3 to 9. |
| [REQ-V241-05] | **Nothing else changes.** No code, no other recipe section, no orchestrator README change; the gates pass. | The story diff touches only `tests/live/factory/README.md` (and this feature's `tasks.md` ticks); `sh tests/gates.sh --docker` exits 0. |

## Out of scope

- Code changes: a pre-run image check in `tests/live/factory/line.py` or `orchestrator/` is a separate, guarded change (follow-up).
- Other sections of the recipe, and the orchestrator README (`orchestrator/README.md` (line 190 at `efe72d6`) stays as it is).
- `gate_image`: when a config sets it, the gate container uses it instead of `box_image` (`orchestrator/gaterun.py:63`). Whether the
  recipe should also check that image is a follow-up for the next goal brainstorm, not this card.
- A `CHANGELOG.md` entry: the card asks for none; the recipe is a hand-run doc under `tests/live/`.

## Open decisions

- None. The step's place (step 2) is a two-way wording choice the planner settled in design.md (Decisions, Q1).
