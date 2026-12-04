# Playbook: gate inspection

Owner: Organizer
**When:** periodically, for example every third wave retro, or when a gate's cost crosses its budget.
**Run on:** deep. **Gate:** every gate and rule has a recorded verdict, and the Board has decided.

Gates are paid for on every run. Each one has an error budget: its cost (wall time, false positives, friction) set
against its value (true catches). A startup keeps few, sharp gates. A gate that no longer earns its cost goes.

## Steps

1. **List every gate and working rule** with its record from [`rule-to-gate.md`](rule-to-gate.md): incident, cost, value.
   Where a gate has no record, build it from the run history before judging it.
2. **Give each a verdict** against its budget:

   | Verdict | When |
   |---|---|
   | Keep | It catches real problems at a cost the line can afford |
   | Tighten | It missed something it should have caught |
   | Loosen | Its false positives or wall time cost more than it catches |
   | Merge | Two gates catch the same thing, or one script can do both |
   | Retire | Nothing has caught anything since it was added, or the problem it guarded is gone |

3. **The Board decides.** The Organizer brings the table with its recommendation; the Board returns one call per gate.
   A split Board goes to the maintainer with up to 3 options.
4. **Land the result.**
   - **Tightening** lands as a normal task PR, like any other check.
   - **Loosening, merging away or retiring** a gate lands only in a story PR that the maintainer merges, because changes
     to rules and gates are on the reserved list. Name it under "Where to look" in that PR.
5. **Record it.** The verdict, the numbers it rested on, and the decision go on the ticket and in the ledger.

## Guard

Inspection never skips a gate to save time on a run in progress. A gate that blocks is fixed or loosened through the
steps above, not bypassed.
