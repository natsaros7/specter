---
name: Goal
about: "The top of the tree: what the work is for; holds the stories in order"
labels: enhancement
---
<One line: the end goal.>

## Goal
<The end state the maintainer wants.>

## Why
<The problem, with evidence: a command and its output, an issue, or a file:line.>

## Done when
- [ ] <a checkable statement>

## Parent
goal

## Spec
<the design or roadmap path, or: none yet>

## Pick-up prompt
```text
Goal: <one line>
Read: the output of track.py --next-up, then the first issue it lists
Do: pick up that issue from its own pick-up prompt
Gate: track.py --audit exits 0
```
