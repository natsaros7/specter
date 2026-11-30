# <ID> <Title> — Design

<One line on risk, e.g. "Security-sensitive: review on the strongest model / by a senior reviewer.">

## Approach ([REQ-<FEAT>-01] [REQ-<FEAT>-02])

| Where | What |
|---|---|
| `<module>/<Class or file>` | <change, and which REQ it serves> |

<Mermaid diagram if it helps: current vs target, or a sequence.>

## Trade-offs

<Trivial change with one obvious way (a typo, a rename, a config value): replace this section with one sentence saying so.>

**Proposed:** <the approach above, in one line>

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| Do nothing / smallest change | <…> | <…> | <…> | <…> |
| <alternative> | <…> | <…> | <…> | <…> |

**Fit:** <what it moves toward the project's goal> · verdict: <must / prio / nice / later>

**Reversibility and future look:** <one-way or two-way door; what it enables or blocks later; the fitness function that
guards it, if one can>

<Lenses: coupling and the architecture quantum (Software Architecture: The Hard Parts); data consistency, reliability and
format evolvability (Designing Data-Intensive Applications); fitness functions and incremental change (Building
Evolutionary Architectures).>

## Tests

- <edges, both modes, error paths; property-style where the input space is wide>

## Rollout / rollback

<Flag or config default, how it is switched on, how to undo.>

## Spec and doc impact

- `.specs/domains/<domain>/design.md`: <section>
- External docs (owner, not this change): <doc, section>
