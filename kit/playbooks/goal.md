# Playbook: goal

Owner: Planner

Turn what the maintainer wants into an approved goal, end state and budget, before any spec is written. **Run on:** a deep model.
The Planner owns the brainstorm and every trade-off in it. Roles and decision rights: [`../roles/README.md`](../roles/README.md).

1. **Work backwards.** Before anything else, draft section 1 of the final PR, "What it does and for whom"
   ([`final-pr.md`](final-pr.md)): its five parts, in plain words a user of the result would read. That draft is the definition
   of done. Open it as the draft story PR and run `python3 .specs/kit/scripts/pr_body.py check --pr <n> --repo <owner/name>`
   on it: only `review:` and `evidence:` findings may remain.
2. **Brainstorm with the maintainer** until four things are clear, and write each down:
   - the **goal**: the change a user will see;
   - the **end state**: what is true when the story is finished, each point checkable;
   - the **non-goals**: what a reader might expect that you will not do;
   - the **budget** (the appetite): how much the maintainer will spend, in time and cost, before the story must stop or be re-cut. Going over it is a Board matter.
3. **Weigh every real choice.** For each, list the approaches (do nothing counts) with pros, cons and ops impact (monitoring,
   debugging, rollback), say whether the door is one-way or two-way, and give a recommendation. Use the `architecture-deciding`
   skill where it applies. Do not leave a choice to the builder.
4. **Write the design** (`design.md` of the story's feature, under `.specs/features/`): the decisions with their trade-offs, which
   trust-layer changes are planned (name them, so the Board can record them), and the budget.
5. **The maintainer approves** the goal, the end state, the non-goals, the budget and the design. Until then, write no tasks.
   An approval changes only through the maintainer; a change to the goal or end state afterwards goes to the maintainer again.
6. **Open the epic.** Follow [`new-feature.md`](new-feature.md) 4b: the story issue under the goal issue, then one well-defined
   task issue per `tasks.md` line (Touches, Done when, a pick-up prompt with its gate command), each filed with `python3
   .specs/kit/scripts/track.py file --kind story` or `--kind task`, which checks the body, labels, milestones and links it under
   its `Parent`. The goal issue itself comes from `templates/issues/goal.md` (`file --kind goal --milestone M`: a goal has no
   parent to take a milestone from, and each story and task filed under it takes its parent's); its number in `spec-kit.json`
   (`"tracker": {"goal": N}`) turns on the structure check in `track.py --audit`. Then the [Organizer](organize.md) orders the
   stories and the waves.
7. **Follow-ups that appear later.**
   - Inside the story's scope: a later wave, scheduled by the Organizer.
   - Outside it: add it to the candidate list you bring to the next goal brainstorm.
   - A new story never starts without the maintainer.

## Until the code lands

The Planner seat is filled by hand: a deep session acting as the Planner follows this playbook. The next story, "the organizer in
code", makes the epic's waves table and the follow-up list tracker-driven; until then you keep both current yourself.
