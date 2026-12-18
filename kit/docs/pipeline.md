# Pipeline (optional)

The kit's playbooks and roles already cover each stage of a change. This page maps the stages to them, names what each
hands on, and lists the moments a human must step in. Who decides what: [`../roles/README.md`](../roles/README.md). It adds no new tool.

```mermaid
flowchart LR
  T[Triage] -->|approved spec and tasks| I[Implement]
  I -->|frozen patch, Gates block| R[Review]
  R -->|verdict, Review block, Risk tier, Readiness| M[Merge]
  M -->|trailers| E[Evidence]
  E -.->|demote: line| H[Human edits the profile]
  I -- "fix-round cap" --> H2[Build manager]
  R -- "fix-round cap, dispute" --> H2
```

| Stage | Done by | Hands on |
|---|---|---|
| Triage | Planner, [`new-feature.md`](../playbooks/new-feature.md) (a small change skips it) | approved spec and tasks, or "small change" |
| Implement | Builder (light), [`next-task.md`](../playbooks/next-task.md) | the frozen patch and the `### Gates` block (`gates.py`) |
| Review | Inspector at the label's tier, [`review-loop.md`](review-loop.md) | the verdict table and the `### Review` block with `reviewed at: <sha>` and `rounds: <n>`; the `### Risk tier` block (`tiers.py`) and the `### Readiness` block (`ready.py`) |
| Merge | `provenance.py <PR>` first (the head is the reviewed and gated one; merge with `gh pr merge --match-head-commit <the sha it prints>`). A task PR into the story's integration branch merges at the bar, by a script, never an agent. The final story PR into the default branch gets a human approval, or for Human `none` only the approval of a non-required job that runs `ready.py --range <base sha>...<head sha> … --auto-merge` and approves with a non-agent identity; the merge queue re-runs the Gates ([review-loop.md](review-loop.md) step 5) | the merge commit, with `Human-Findings: <n>` when a human checked |
| Evidence (after merge) | `tiers.py --evidence` over the trailers `Human-Findings:` and `Fixes:` ([sync.md](../playbooks/sync.md) § Trailers) | per tier: eligible, hold or breach; on breach, a `demote:` line |

## When the human enters

A human is the Maintainer. The ladder (station, manager, Board, Maintainer) settles the rest ([`../roles/README.md`](../roles/README.md)).
Today, in a platform run in the container runtime, the orchestrator asks the seat of a halt's manager rung for one call (release, Board or Maintainer); elsewhere, or when the seat gives no valid answer, the halt waits at its rung for a person. A factory defect asks no seat: it is filed as its own issue.

- **Spec approval.** Nothing is implemented from a spec the human has not approved.
- **The fix-round cap is reached.** A task gets two fix rounds: the Builder's retry, then the deep round. If round 2
  ends with a red gate or a complete blocker, the task goes to the Build manager with both rounds' outputs and no agent
  retries it until the manager acts. (It is the cap, not a second red gate: the deep round comes first.) One exception
  in specter-run: when the Builder's retry fails exactly as the round before (the same error lines, paths, line numbers
  and timings aside), the task goes to the Build manager without the deep round (`gates-repeat`), because no journaled
  repeat was ever fixed by a later round. A red spec check keeps its deep round, which writes the proposed spec fix.
- **A disputed finding.** It goes to the Inspection manager; if it stays disputed, the Board settles it.
- **The tier's Human value** (`### Risk tier`): `required`, `spot` or `none`, as in [review-loop.md](review-loop.md)
  step 5. `none` means no human before merge.
- **An edit to a guarded path.** A planned one is recorded by the Board and merged at the bar, then named first under the final PR's
  "Where to look"; an unplanned one is a hard stop to the Maintainer. The Maintainer merges the final PR.
- **`Deploy impact` is not `none`.** The people who run CI/CD hear before the merge.
- **A `demote:` line** in the evidence report: the human edits the profile (`tiers.py` never does).

## The PR blocks

A PR description carries these blocks, in this order: `### Behaviour`, `### Where to look`, `### Gates`,
`### Risk tier`, `### Review`, `### Verification` (when there are artifacts), `### Readiness`. The first two are for the
human reader and `ready.py` does not require them yet.

```
### Behaviour
- Implements: REQ-ORD-03, REQ-ORD-04
- Visible change: <what a user or an interfacing system notices, or "nothing visible">
- Proof: <acceptance scenarios or tests by name> (gates: green)
```

`### Where to look` is the output of `sort_diff.py --range <base>...<head>`, run from the trusted base copy
(`python3 /tmp/specter-base/.specs/kit/scripts/sort_diff.py --specs .specs`, like `tiers.py`): the diff sorted into hot
spots (with head-side line ranges), logic and mechanical files, so the human starts where the logic is. "Imports only" covers java, kt, scala, groovy and cs; an import swap that rebinds a
name (`import a.B` to `import evil.B`) still sorts as imports only, so the hot globs are what catch security paths.

## The queue is the host's

Issues, draft PRs, CI and the platform's merge queue hold the work in flight. The kit ships no queue, scheduler or
orchestrator, and nothing in it merges into the default branch: that merge is the platform's, on the Gates as required
checks. One script merges a task PR into a story's integration branch, at the bar: `merge_bar.py` (note 4 of
[`../roles/README.md`](../roles/README.md)).

An orchestrator you build or buy reads the blocks above: `### Gates`, `### Review` (`reviewed at:`, `rounds:`), `### Risk tier` and
`### Readiness`, plus `--evidence` after the merge. A pipeline that works by hand comes before an orchestrator.
On a GitHub Project board, `track.py <issue> <status>` moves the column and the `status:` label together at every
status change, `track.py file --title T --body-file F` files an issue onto the board in one step (no drift), and
`track.py --audit` lists where they disagree.
