# url-shortener's gates green in the factory (v320 task 3, #728), 2026-12-22

**Result: REQ-V320-07 holds.** Three factory task runs on `natsaros7/url-shortener` (card #45, feature
`value-object-property-tests`, tasks 1 to 3) ran every row of the repository's first Gate/Command table green in the gate
container, on the first round, with the JDK from its `.sdkmanrc`. The runs used the container runtime and platform mode on
`factory`, with `gate_image: specter-gate:0.2` and `gate_docker: true`. No container or volume of these runs remained
afterwards. One network did, from a fourth run that was killed (below).

The runs started from `main` after v320 merged (#749), not from `feat/v320-gate-runtime` as task 3 first planned, so v320's
PR to `main` is #749 and this report is the evidence that closes the task.

## Journal lines

| Run | `toolchain` | `gate` (round, rc) | Gate time | Run wall time | End |
|---|---|---|---|---|---|
| 20261222T125251-41666 (task 1) | `25.0.4-tem` | 0, 0 | 98 s | 277 s | `pushed`, `pr_opened` |
| 20261222T131319-17504 (task 2) | `25.0.4-tem` | 0, 0 | 88 s | 249 s | `pushed`, `pr_opened` |
| 20261222T131808-21014 (task 3) | `25.0.4-tem` | 0, 0 | 81 s | 183 s | `pushed`, `pr_opened` |

Gate time runs from the `trust_check` line to the `gate` line: all three rows, S1, G1 and G3, in one gate container.

## The green round's Gates block (task 1; tasks 2 and 3 have the same rows)

```text
### Gates
- S1 Spec lint: pass (spec-lint --cites: 0 FAIL of 327 citation(s), 4 pinned to a commit (not resolved))
- G1 Build + unit + IT + ArchUnit + coverage: pass ([INFO] Finished at: 2026-12-22T12:54:50Z)
- G3 Stack smoke: pass (Network url-shortener_default Removed)
- scope: every row (unclaimed path .specs/features/value-object-property-tests/done-1.md)
- started at: 62b1e40
- commit: 62b1e40
- verdict: ready (3 passed)
```

It has one `pass` line per row of url-shortener's first Gate/Command table (S1, G1, G3). G4, the observability stack, sits
below that table until #735.

## Labelled lists after the runs (12-23, on `factory`)

- Containers named `specter-<run>-` for these three runs: none.
- Volumes: none.
- Networks: one, `specter-20261222T125809-48001-net`, with no container in it. It belonged to a fourth run, killed at
  round 0 at 12:58, not to any of the three above. That run's code predates the row 12a auto-reset (#785), so the next run
  stopped on resume row 12, which told the maintainer to delete the dead run's journal. Story-end cleanup finds a run's
  leftovers through its journal, so it never saw this one. The network was removed by hand on 12-23; #820 tracks the fix.

## Times against the spike (2026-12-20)

| | Spike | These runs |
|---|---|---|
| G1 | 40 s cold, 21 s with a seeded cache | S1, G1 and G3 together: 81 to 98 s |
| G3 | 485, 493 and 1601 s (the image's `go-offline` layer) | (in the line above) |

The spike measured G3 with an empty build cache in a fresh sidecar, where url-shortener's Dockerfile resolves 1538
artifacts one at a time. These runs did not pay that cost. The journals do not say whether a seeded cache or a changed
Dockerfile removed it.
