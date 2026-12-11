# Playbook: organize

Owner: Organizer

Keep the line fed and moving toward the approved goal, so the maintainer gets finished stories, not status questions.
**Run on:** a deep model. The Organizer never edits code and never changes the goal. Roles: [`../roles/README.md`](../roles/README.md).

1. **Order the stories.** Take the approved epics and put them in the order that delivers the most for the budget. A new story
   starts only when the maintainer says so ([`goal.md`](goal.md)). On the tracker the goal's sub-issue order is that order:
   `python3 .specs/kit/scripts/track.py order <goal> <story> ...`, and `track.py order <story> <task> ...` within a story.
   `track.py --next-up` prints, for each open story in that order, its first open sub-issue, else the story itself: the next
   pick-ups. It is computed each time, never stored.
2. **Plan the waves.** Within a story, group tasks into waves by their `depends on` links. Put two tasks in one wave only when their
   `Touches` are disjoint files. Record the waves in the story issue's `Tasks` section.
3. **Respect the current limits** of the orchestrator (slice 3):
   - per feature, tasks run as one batch at a time;
   - one batch per repo;
   - one ready bot PR per repo.
   Treat these as limits of today's code, not of the design: when they lift, widen the waves, and say so on the epic.
4. **Keep the line fed.** The next ready task is always waiting for a free Builder. When a task blocks, the station stops its own item
   ([`escalate.md`](escalate.md)); you reorder so the rest of the line keeps running.
5. **Schedule follow-ups.** One that fits the story's scope goes into a later wave. One outside it goes on the candidate list the
   Planner brings to the next goal brainstorm.
6. **Run the retros and the inspection on schedule.** After each wave, a wave retro ([`retro.md`](retro.md)). After the story, the
   story retro. Periodically, the gate inspection ([`gate-inspection.md`](gate-inspection.md)). Each action becomes an issue with one owner.
7. **Update the scoreboard** from the tracker after every story:

   | Measure | Where it comes from |
   |---|---|
   | Lead time, goal approval to final PR | the epic's approval comment and the final PR's open time |
   | Maintainer touches per story | the maintainer's comments, approvals and merges on the epic and its PRs |
   | Escalations per rung | the decision records ([`escalate.md`](escalate.md)), counted by the rung that decided |
   | Rework rounds | fix rounds per task PR |
   | Cost per story | the cost lines of the task runs, summed |
   | Gate cost | the time and cost of a gate run, from the gate inspection |

8. **Write the final PR** when the last wave merges: [`final-pr.md`](final-pr.md).

## Until the code lands

The Organizer seat is empty: the session acting in it follows this playbook and logs every step-in on the epic. The next story,
"the organizer in code", moves the ordering, the waves table and the scoreboard into the orchestrator.
