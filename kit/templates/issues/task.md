---
name: Task
about: One task of a story's spec; one pull request
labels: enhancement
---
<One line: what this task delivers, and for whom.>

## Goal
<What is true when this task is done, as a user or the next task sees it.>

## Why
<The problem, with evidence: a command and its output, an issue, or a file:line.>

## Done when
- [ ] <a checkable statement>

## Parent
#<story issue number>

## Spec
<the feature folder under .specs/features/, or: none yet>

## Spec task
<the task's line in tasks.md, copied verbatim>

## Touches
<the files or globs this task may change>

## Pick-up prompt
```text
Goal: <one line>
Read: <the spec files, code and issues to read first>
Do: <the steps, smallest complete change, test first>
Gate: <the command that must exit 0>
```
