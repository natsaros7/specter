---
name: Story
about: A feature or epic under the goal; holds its tasks
labels: enhancement
---
<One line: what this story gives its users.>

## Goal
<The end state, as a user of the result sees it.>

## Why
<The problem, with evidence: a command and its output, an issue, or a file:line.>

## Done when
- [ ] <a checkable statement>

## Parent
#<goal issue number>

## Spec
<the feature folder under .specs/features/, or: none yet>

## Tasks
- [ ] #<task issue number> <title> (wave <n>, depends on #<n>)

## Pick-up prompt
```text
Goal: <one line>
Read: <the spec folder, the design's decisions, the open task issues>
Do: <the next unfinished task, or: write the spec first>
Gate: <the story's gate command>
```
