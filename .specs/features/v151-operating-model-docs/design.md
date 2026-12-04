# v151 Operating-model docs and pictures — Design

The look is `docs/design/style.md` with `tokens.json` and the helpers in `specter_style.py`; `docs_diagrams.py` already
draws `factory-line.svg` with them, and the new pictures follow it. The roster, ladder and decision rights come from
`kit/roles/README.md`; the learning loop from `kit/playbooks/retro.md`, `rule-to-gate.md` and `gate-inspection.md`.

## Approach ([REQ-V151-01] [REQ-V151-02] [REQ-V151-03] [REQ-V151-04] [REQ-V151-05] [REQ-V151-06])

| Where | What |
|---|---|
| `docs/design/docs_diagrams.py`, `docs/img/` | Three generated pictures, each a function next to `factory_line()` ([REQ-V151-01]) |
| `kit/docs/org-chart.html` | The installed org chart in the look, self-contained ([REQ-V151-02]) |
| `README.md`, `PHILOSOPHY.md`, `docs/how-it-works.md`, `CHANGELOG.md` | The company told in prose, with the pictures ([REQ-V151-03]) |
| `docs/overview/`, `docs/design/factory-operating-model.html` | The explainer, the cast, the flow, the roadmap, the deck ([REQ-V151-04]) |
| every user-facing doc | A read-only stale-statement audit first; its rows go to tasks 3 and 4 or to task 6 ([REQ-V151-06]) |

Every task is a PR from `story/docs-operating-model/task-<n>` into the story branch, merged at the bar. Tasks 1 and 2
run in parallel on disjoint files; tasks 3 and 4 follow task 1, since they embed its pictures. Docs-only changes get a
standard review.

## Trade-offs

| Option | Why it lost |
|---|---|
| Do nothing | The README and the overview would keep teaching the pre-v150 model; new readers learn the wrong company. |
| Hand-drawn SVGs | They drift: `factory-cast.svg` and `factory-flow.svg` are already stale exports. Generated pictures regenerate with no diff, so a check can hold them. |
| One big picture | Above nine nodes it stops reading; the org chart, the ladder and the loop answer three different questions. |

Two-way door: pictures and prose can be redrawn at any time.

## Tests

- `python3 docs/design/docs_diagrams.py` and `git diff --exit-code docs/img/`.
- XML parse of each changed SVG; `org_check.py` with both configs; G1 to G4 and G6 at each head.
- The deck: `npm ci && npm run export` in a `node` container (Colima), exit 0.

## Rollout / rollback

Docs only: revert the story merge to roll back.

## Spec and doc impact

This spec is the doc impact. The v150 spec is unchanged.
