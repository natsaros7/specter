---
name: Follow-up
about: A non-blocking finding from a review, kept for later
labels: follow-up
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

## Source
<the pull request and review comment or verdict row it came from>

## Pick-up prompt
```text
Goal: <one line>
Read: <the source review and the code it names>
Do: <the change the finding asks for>
Gate: <the command that must exit 0>
```
