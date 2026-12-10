---
name: Bug
about: Something that does not work as specified
labels: bug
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

## Repro
<the command and its output, verbatim>

## Expected
<what should happen, with the spec or REQ that says so>

## Pick-up prompt
```text
Goal: <one line>
Read: <the failing code and its test>
Do: write the failing test from Repro, then the smallest fix
Gate: <the command that must exit 0>
```
