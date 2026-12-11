# Playbook: new feature spec

Write the spec **before** code, for any change over the threshold in `.specs/steering/spec-rules.md` §1.
Owner: Planner

The step before this one is [`goal.md`](goal.md).
**Run on:** the strongest model (planning). **Gate:** `spec_lint.py <feature>` exits 0, **and** the user approves.

## 1. Name and frame

- Folder: `.specs/features/<id>-<kebab-summary>/`. Use the tracker key as the prefix when one exists
  (for example `ord-142-request-timestamp-validation`).
- Pick a short, unique `<FEAT>` code for requirement IDs (for example `TSV`, giving `[REQ-TSV-01]`).
- Read the router, the affected `domains/<domain>/design.md`, the Drift Register, and the decision authority
  (spec-rules §4). Pull or fetch first, so you ground against the current main branch.

## 2. requirements.md: WHAT and WHY

Copy the template. Keep the sections in this order:

1. **Why.** Verified evidence: commit sha, date, `path:line`, and what the code does today. Write down what you
   checked and how (`rg isMandatory` finds only tests). This is what makes the spec trustworthy.
   Cite a function, class or shell function by name (`` `order/rest/CurrencyPolicy.java#CurrencyPolicy` ``): it
   survives edits above it, and the citation gate fails when the name goes or is defined twice.
   For code this feature moves or deletes, write the evidence as plain text pinned to the base commit
   (`` `order/rest/CurrencyPolicy` (lines 9-19 at `<sha>`, moved by this feature) ``): a live `path:line` to it stops
   resolving once the work lands, or lands on other code, and `--cites` WARNs on one into a file the design's
   `- **Touches:**` lines name or into another feature's spec.
2. **User story.** One or two lines.
3. **Decisions that block implementation.** An options table (option, meaning, code effect). If one exists,
   the first task in `tasks.md` is the gate that records the decision. Once decided, carry its options into the
   design's **Trade-offs** table, then delete the section.
4. **Requirements.** A table of `[REQ-<FEAT>-NN]`, requirement and acceptance. The acceptance must be testable:
   name the test or the observable behaviour. EARS phrasing ("When …, the system shall …") helps; see `.specs/kit/docs/spec-driven.md`.
   On a platform root a bracketed id here still defines it: cite a member repo's id without brackets (`REQ-ORD-01`); design and tasks bracket it as usual.
5. **Behaviour deltas** (refactors): every observable change, with who signed it off and when.
6. **Out of scope**, then **Open decisions**.

## 3. design.md: HOW

- Trace **every** REQ to concrete components, files and interfaces. Tables beat prose.
- One section per option when a decision is still open. After the decision, the losing option becomes a row in **Trade-offs**.
- Fill **Trade-offs** (the chosen option first, do-nothing among the others; fit; reversibility); the lint WARNs when it is missing.
- Use **Mermaid** for current-vs-target or sequence diagrams where they help.
- Include **Tests** (edges, both modes, property-style where the input space is wide), **Rollout / rollback**
  (feature flag or config default, how to undo) and **Spec and doc impact** (which `domains/` files change, and which
  external documents need the owner's attention).
- It must not contradict the architecture authority. If it needs a new decision, say "ADR required" and stop for the user.

## 4. tasks.md: atomic and traceable

- `- [ ] N <imperative task> — [REQ-…]`. Every task links at least one REQ. One task is roughly one reviewable diff.
- On a platform root (`"layer": "platform"`) each task is `- [ ] N <repo>: <what> → <repo>/.specs/features/<f>/ · after: N — [REQ-…]`:
  one registry repo or `platform:` per task, a child feature or PR link, `after:` to existing tasks; cite member ids
  without brackets in `requirements.md`. The lint checks all of it.
- The first task is the decision gate (if there is one). Near the end come the gate run, the spec sync
  (`domains/` update) and the PR.
- For refactors, the **safety net comes first**: characterisation tests (golden responses, query counts, auth matrix)
  on the *unchanged* code, in their own commit or PR. The refactor must pass them unchanged.
- For long work, keep a `## ▶ Resume here` block at the top: goal, where the code is (branch, PR), what's done,
  open decisions, and the exact gate commands.

## 4b. Epic (or feature) issue, task issues, integration branch

After the spec is approved:

- File the epic (or feature) issue as a story: copy `.specs/kit/templates/issues/story.md`, fill every `<...>` (Goal,
  the end state; Spec, the feature folder; Parent, the goal issue) and write `none filed yet` as the `Tasks` line (the
  task issues do not exist yet; the third step fills it), then
  `python3 .specs/kit/scripts/track.py file --kind story --title T --body-file F`.
- File one task issue per `tasks.md` line the same way, from `task.md`, with `Parent` the story: `track.py file --kind
  task ...`, or all at once with `--batch FILE.json` (each entry `{"title", "body", "kind"}`, and optionally `"labels"`,
  `"status"`, `"milestone"`). `file --kind` refuses a body that fails its kind's check (a missing section, the summary
  line, the pick-up prompt, a `Parent` with no `#N`) and files nothing; otherwise it sets the kind's type label, the
  milestone (`--milestone M`, else the parent's), the sub-issue link under the `Parent` issue and the board column
  (`--no-board` without a board).
- Then fill the story's `Tasks` section, one line per task issue with its wave and dependencies, and rewrite the story
  with `track.py edit <story> --kind story --body-file F`.
- Create the story's integration branch `<prefix>/<story>/integration`. Each task is a PR from `<prefix>/<story>/task-<n>`
  into it (a sibling of the task branches: git refuses a branch that is also a directory prefix).
  The Maintainer reviews one final story PR, see [`final-pr.md`](final-pr.md).

## 5. Optional: AGENT_PROMPT.md

When an autonomous agent (or a colleague) will implement the feature, also write `AGENT_PROMPT.md` from the template:
context, requirements, steps, constraints, verification, deliverables, and the points where it must **stop and ask**
(marked `DECISION`). It must stand on its own: someone with no access to this conversation can execute it.

## 6. Gate

```bash
python3 .specs/kit/scripts/spec_lint.py <feature-folder>
```

Then show the user the requirements table and the open decisions, and wait for approval before any code.
