# v220 Tracker structure: one issue format, a parent for every issue, a check that keeps it — Requirements

Status: Proposed 2026-12-09 (spec only; no code yet)
Tracker: #492 (story), part of #343 (goal); tasks #493 to #498. Branch `spec/v220-tracker-structure`. Size M: one new
library, six templates, `track.py` and its test, one small `merge_bar.py` change, playbooks and cards, then a migration.
Revised 2026-12-09 after the spec review of `1606cd5` (two blockers, the lead's cuts).

## Why

The maintainer, 2026-12-09, verbatim: "all our issues should have a uniform fomrtat and style so can easily track them and
pick them up and do them. even a small prompt to get you going as to what the gola is what needs be done i think would
speed up the developemtn and help. ... if you can group them toghter in biggerr features/stories then please do ... better
organization is needed to move forward.both in specrter and all other repos as well" and "organize correctly the whole
workload so we know what to tackle next and everyhting is well documented and tracked. make sure it does not drift again".

Measured on `natsaros7/specter`, 2026-12-09 (`main` at `4876a19`):

- 123 open issues (`gh issue list --state open --limit 300`): 72 `enhancement`, 25 `retro`, 17 `bug`, 7 `documentation`;
  goal #343 has 13 sub-issues (`sub_issues_summary.total`), 12 of them stories.
- Task issues were not linked to their stories until the controller linked 25 by hand today; about 79 open issues belong
  to no story. Version labels `v061`, `v070`, `v090`, `v110`, `v150` still exist in the repo.
- Bodies run from one line to long specs; none has a pick-up prompt, so every pick-up starts by re-reading history.
- `kit/scripts/track.py` sets status labels and board columns, files issues onto the board (`file`), and audits the two
  (`--audit`); `kit/scripts/merge_bar.py` runs that audit after every merge. Neither knows about parents, milestones,
  type labels or body sections, and `track.py` refuses to run without a board (`target()`).
- `kit/playbooks/new-feature.md` 4b and `kit/playbooks/goal.md` step 6 already ask for an epic, task issues as
  sub-issues and a `Part of #N` text link, by hand; nothing checks that it happened.

## User story

As a maintainer (or an agent picking up work), I want every issue in one shape, with a parent, a milestone, one type
label and a pick-up prompt, filed that way by one command and checked after every landing, so that I can see what to
tackle next, start any issue from its prompt, and the tracker never drifts again, on specter and on any repo with the kit.

## Requirements

Terms: **kind** is one of goal, story, task, bug, follow-up, retro. **The check** is the structure part of
`track.py --audit`. **Findings** are its output lines that fail it. **A bot issue** is one whose body holds a marker line
matching `^<!-- specter:\w+ obj=` (the pattern `orchestrator/platform_gh.py` `_find` matches; `create_issue` writes
`<!-- specter:bot obj=... -->` on escalations and review follow-ups). Section names are matched case-insensitively.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V220-01] | The kit SHALL ship six issue templates, `kit/templates/issues/<kind>.md`, installed with the kit. Each SHALL hold, in order, a one-line summary and the shared sections `Goal`, `Why`, `Done when`, `Parent`, `Spec`, `Pick-up prompt`, plus its kind's own (design.md "Templates"): story `Tasks`; task `Spec task`, `Touches`; bug `Repro`, `Expected`; follow-up `Source`; retro `Root cause`, `Source`. Each SHALL open with GitHub issue-template front matter holding `name`, `about` and `labels`, and name no project, issue number or person. | `tests/track_test.py`: each template's front matter has the three keys and its `labels` is the kind's default type label; each template parses with every section of its kind; the unfilled template yields a missing-section finding for every section; a filled fixture per kind yields none; no template contains `specter` or a `#` followed by a digit. |
| [REQ-V220-02] | A section parser in `kit/scripts/issue_format.py` (stdlib, no `gh`) SHALL read a body as design.md "The section parser" says: front matter and HTML comments dropped; `## ` headings outside fences start sections; the summary is the text before the first heading; a line that is only a `<placeholder>` (after an optional `Key:` label and list or `#` marks) is empty; a section with no other line is missing. | test: headings inside a fence, a comment-only section, a placeholder-only section, front matter, a duplicated heading (the first counts) and a two-line summary each give the result design.md lists. |
| [REQ-V220-03] | The `Pick-up prompt` section SHALL have at most 8 non-blank lines (fence lines not counted) and lines starting `Goal:`, `Read:`, `Do:` and `Gate:`; otherwise the check SHALL report which rule failed. | test: 9 lines, a missing `Gate:` line, and a 4-line prompt (clean) each. |
| [REQ-V220-04] | The check SHALL decide an open issue's kind deterministically: the configured goal number is the goal; else a `bug`, `follow-up` or `retro` type label gives that kind; else (a task-kind label) the issue is a story when its parent is the goal and a task otherwise. | test: one issue per branch of that rule. |
| [REQ-V220-05] | For every open issue but the goal, the check SHALL report: no parent; a parent that is not open; a parent in another repository (the native parent is read with its `repository{nameWithOwner}`); a parent that is not a story (every non-story's parent must be a story, a story's must be the goal); a native parent that differs from the `Parent` section. The parent is the native sub-issue parent, else the `Parent` section's `#N`. The goal's `Parent` section SHALL say `goal`. | test: one fixture issue per finding, including a native parent in another repo whose number equals a local open story; a conforming tree yields none; an issue with only a body `Parent` passes. |
| [REQ-V220-06] | For every open issue the check SHALL report: no milestone; no type label or more than one (type labels are the keys of `tracker.type_labels`); any label matching `tracker.version_label`; each required section of its kind that is missing; a missing or multi-line summary. | test: one fixture issue per finding; `trust-layer` and `status: *` labels are not type labels. |
| [REQ-V220-07] | A bot issue SHALL be exempt from every structure finding (bot-filed items keep the orchestrator's shape), and `track.py edit` on a bot issue SHALL exit 2 before any write, so its marker is never replaced. | test: a fixture escalation issue (label `specter:escalated`, no parent, milestone, type label or sections, body ending in its marker line) yields no finding; `edit` on it exits 2 and the fake `gh` logs no write. |
| [REQ-V220-08] | An open issue whose author is not a collaborator (`authorAssociation` not `OWNER`, `MEMBER` or `COLLABORATOR`) and that has no milestone SHALL be reported as one `#N untriaged: opened by <authorAssociation>, no milestone` line instead of its structure findings, and SHALL NOT make the check fail. No finding SHALL quote an issue's own text (title, body or Parent line): the findings reach the controller's context. | test: such an issue alone prints its untriaged line and exits 0, with a label too; the same issue with a milestone, or opened by a collaborator, gets its normal findings; a hostile title and Parent line appear in no output line. |
| [REQ-V220-09] | `track.py --audit` SHALL run the check when `tracker.goal` is set in `spec-kit.json` or `--goal N` is given, after the board comparison, over open issues only (pull requests excluded), printing `#N structure: <finding>` and `#N untriaged:` lines sorted by issue number then text, and `track: N structure finding(s), U untriaged among M open issues`. It SHALL add no GraphQL call to v172's audit: the fields join the existing 100-issue pages. Exit 1 on any board mismatch or structure finding, 0 when clean (untriaged lines included), 2 when it cannot run. | test: a 250-issue audit makes v172's GraphQL count; two runs over the same state print byte-identical output; a structure finding alone exits 1. |
| [REQ-V220-10] | The configuration SHALL be the `tracker` key of `.specs/spec-kit.json` (found with `--specs DIR`, default `.specs` under the working directory's repo root), with the keys `goal`, `type_labels` and `version_label`, defaults in `issue_format.DEFAULTS` (design.md "Configuration"). A malformed value or an unknown key SHALL exit 2 naming the key. With no `tracker.goal` and no `--goal`, `--audit` SHALL behave as before this story. `kit/docs/upgrading.md` SHALL get an `- action:` line for it (the defaults are not in `spec_lint.DEFAULTS`). | test: a wrong type per key, and an unknown key, exit 2 naming it; no `tracker` key gives v172's output byte for byte; G3 section 15b stays green. |
| [REQ-V220-11] | `--no-board` SHALL let `--audit`, `file` and `edit` run without a board: no board config read (`target()` skipped), no project read or write, the board comparison and columns skipped. With `--no-board` and no tracker config, `--audit` SHALL print `track: no board and no tracker config, nothing to audit` and exit 0 before any `gh` call, the `rate_limit` read included. `merge_bar.py --skip-track` SHALL run `track.py --audit --no-board` instead of skipping it, and `merge_bar.py` SHALL pass `--specs` to track.py in both the merge and the `--audit` mode. | test: `--no-board` makes no `projectV2` call and needs no board config; with no tracker config the fake `gh` logs no call; `tests/merge_bar_test.py`: `--skip-track` runs the structure check, a finding still gives exit 3 after a merge, and `--specs` reaches track.py in both modes. |
| [REQ-V220-12] | `track.py` SHALL import `issue_format` the house way, `sys.dont_write_bytecode = True` and then `sys.path.insert(0, <its own directory>)`, as `merge_bar.py` and `provenance.py` do, because `merge_bar.py` runs it as `python3 -I`. | `tests/merge_bar_test.py`: after an audit that runs the structure check through `merge_bar.py`, the import worked (a finding is reported, not "could not run") and no `__pycache__` exists under the kit's `scripts` folder. |
| [REQ-V220-13] | `track.py file --kind K --body-file F --title T [--milestone M] [--label L ...] [STATUS]` SHALL check the body against kind K before any write (exit 2 listing every missing section, nothing created), then in one run create the issue with its type label (L when L is a type label, else K's default from `type_labels`), its status label and its milestone (M, else the parent's), link it under the `Parent` section's issue, and board it with its column. `--batch` entries SHALL take the same `kind` and `milestone` keys. The v172 failure rule (name every filed issue) SHALL hold for the new steps. | test: a body missing `Touches` creates nothing and exits 2; a good task body logs one create with milestone and labels, one `sub_issues` POST on the parent, and the board calls; a batch of 20 stays under 20 GraphQL calls. |
| [REQ-V220-14] | `track.py edit N --kind K --body-file F [--milestone M] [--label L]` SHALL check the body as `file` does, then replace the body, link N under its `Parent` (moving it from another parent), set the milestone (M, else the parent's when N has none), and leave exactly one type label (L or K's default), removing every other type label and every version label. `track.py order P N1 N2 ...` SHALL make N1..Nk the first sub-issues of P in that order (N1 moved before the current first child, each next one after the previous), the other sub-issues after them in their old order. Both SHALL honour `--dry-run`. | test: an edit logs the PATCH, the sub-issue POST with `replace_parent`, the label adds and removes; `order` on a fake with sub-issues A B C D and `order P C A` leaves C A B D (the resulting order, read back from the fake); `--dry-run` writes nothing. |
| [REQ-V220-15] | `track.py --next-up` SHALL print, read-only, for each open story in the goal's sub-issue order, its first open sub-issue in order, else the story itself, one `N. #n title` line each. Nothing stores the list, so nothing can go stale. | test: a tree of three stories gives the expected list; reordering a story's tasks changes the output. |
| [REQ-V220-16] | The kit's existing playbooks and cards SHALL say when to file, check and fix, with no new playbook. | G4 green; `new-feature.md` 4b and `goal.md` step 6 contain `track.py file --kind`; `next-task.md`, `retro.md` and `operations-manager.md` contain `track.py --audit`; `organize.md` contains `track.py order` and `track.py --next-up`; `kit/docs/pipeline.md` contains all four. |
| [REQ-V220-17] | The migration (the last task, run by the controller) SHALL make specter's tracker pass the check: every non-conforming issue but bot issues rewritten through `track.py edit` (GitHub keeps each body's edit history), the orphans grouped under new or existing stories (at least the v110 quality pass and the retro follow-ups), stories ordered with `track.py order`, #343 rewritten to the goal template with its prompt reading `track.py --next-up`, then `"tracker": {"goal": 343}` committed to `.specs/spec-kit.json`, and the audit step added to the #76 checkpoint and the #488 weekly loop. | `python3 kit/scripts/track.py --audit --repo natsaros7/specter` exits 0, its output linked on the story issue; `merge_bar.py --audit` exits 0 after the config lands. |
| [REQ-V220-18] | Everything else SHALL stay as it is: a status move's CLI, output and calls; the board lines of `--audit`; `merge_bar.py` exit codes; the gates are offline, so the check is not a gate. Every gate SHALL be green. | v172's cases in `tests/track_test.py` pass unchanged; `tests/merge_bar_test.py` passes; `sh tests/gates.sh --docker` exits 0. |

## Out of scope

- **A gate.** The gates run offline; the check needs the tracker. It runs at landings, checkpoints and retros instead.
- **Bot issues.** Escalations and review follow-ups filed by specter-run keep the orchestrator's shape and marker; the
  check skips them and `edit` refuses them.
- **A stored Next up list.** It would go stale on every closed task; `track.py --next-up` computes it on demand.
- **A host without sub-issues** (`shortcut:` in the code: the issue query asks for `parent`, so it fails there with exit 2;
  add a body-only read when a GHES install needs it). github.com has sub-issues on every repo.
- **Per-project section lists** (`tracker.sections`): the six templates are the format.
- **GitHub issue types** as the kind: on this user-owned repo the API lists only `Task`, `Bug` and `Feature`, a fixed set
  that has no goal, story, follow-up or retro (design.md "Trade-offs").
- **Copying the templates to `.github/ISSUE_TEMPLATE/`** on specter: the front matter makes them valid there, but agents
  file through `track.py` and the copy is a second place to drift; a project may `cp` them.
- **Checking that a task issue exists for every `tasks.md` line**, or that a `Spec` path exists: the spec may live on an
  unmerged branch. The playbook files one issue per line instead.
- **Trackers other than GitHub** (Jira and others): the templates are tracker-neutral; the check is GitHub-only.
- **Closed issues**: they are history and are not rewritten.
