# v220 Tracker structure — Design

## Approach ([REQ-V220-01] to [REQ-V220-16])

One shape, one filing path, one check, all in tools the kit already runs. No new CLI script and no new playbook.

| Piece | Where | REQs |
|---|---|---|
| Six issue templates | `kit/templates/issues/{goal,story,task,bug,follow-up,retro}.md` (installed with the kit) | [REQ-V220-01] |
| Parser, kind rule, findings, config defaults, Next up derivation: pure functions, no `gh` | new library `kit/scripts/issue_format.py` | [REQ-V220-02] [REQ-V220-03] [REQ-V220-04] [REQ-V220-05] [REQ-V220-06] [REQ-V220-08] [REQ-V220-13] |
| The check inside `--audit`; `--goal`, `--specs`, `--no-board`, `--next-up`; `file --kind`; `edit`; `order` | `kit/scripts/track.py` | [REQ-V220-07] [REQ-V220-09] [REQ-V220-10] [REQ-V220-11] [REQ-V220-12] [REQ-V220-13] |
| `--skip-track` runs the structure check; `--specs` passed on | `kit/scripts/merge_bar.py` (two lines) | [REQ-V220-09] |
| Cases, with the existing fake `gh` extended | `tests/track_test.py`, `tests/merge_bar_test.py` (Python; no `.sh` edit) | [REQ-V220-16] |
| When to file, check and fix | the existing playbooks and cards, `kit/docs/pipeline.md`, `kit/docs/upgrading.md` | [REQ-V220-14] [REQ-V220-08] |
| The migration of specter's tracker | the controller, through `track.py` | [REQ-V220-15] |

**Why a library and not more `track.py`:** `track.py` is 382 lines against the 500-line budget for `kit/scripts/*.py`
(`.specs/spec-kit.json` `hygiene.budgets`), and the parser and rules are pure: `issue_format.py` is testable without a fake
`gh`, and `track.py` keeps the `gh` calls. It has no CLI of its own; `track.py` is still the one command.

**Trust layer (planned):** `kit/scripts/*` and `tests/*` are the trust tier (`.specs/steering/autonomy.md`). Tasks 1 to 4
are planned trust-layer changes, named here so the Board can record them: built by hand on deep, inspected deep and
adversarially, merged into the story branch at the bar; the maintainer merges the story PR. `issue_format.py` reads only
issue text and config (data, never executed); `track.py` gains writes (body, parent, milestone, labels, order) on issues of
the repo it already writes labels and columns on, with the token it already uses.

## Configuration ([REQ-V220-08])

`.specs/spec-kit.json`, key `tracker`. A missing key takes its default; the structure check runs only when `goal` is set
(or `--goal N` is given), so an upgrade changes nothing until a project opts in.

    "tracker": {
      "goal": null,
      "sub_issues": true,
      "type_labels": {"enhancement": "task", "documentation": "task", "bug": "bug", "follow-up": "follow-up", "retro": "retro"},
      "version_label": "^v[0-9]+$",
      "sections": {}
    }

| Key | Type | Meaning |
|---|---|---|
| `goal` | int or null | the goal issue; null turns the check off |
| `sub_issues` | bool | use GitHub sub-issues; false: the `Parent` section only ([REQ-V220-10]) |
| `type_labels` | object, label to kind | the type labels; the value is the kind a label implies (`task` for any task-kind label) |
| `version_label` | regex string | a label that matches it is a finding |
| `sections` | object, kind to list of names | replaces that kind's whole required list (shared sections included) |

Defaults live in `issue_format.DEFAULTS`, not in `spec_lint.DEFAULTS`, so `kit/docs/upgrading.md` gets an `- action:`
line, not a `- key:` line (G3 section 15b compares `- key:` lines with `spec_lint.DEFAULTS`):

    - action: optional: add `"tracker": {"goal": <the goal issue number>}` to `spec-kit.json` to turn on the issue
      structure check in `track.py --audit` (and so in `merge_bar.py`'s landing audit); the other keys and their
      defaults are in `.specs/kit/scripts/issue_format.py` (`DEFAULTS`). Run `track.py --audit --goal <n>` first: it
      lists what to fix before the check gates your landings.

Validation (exit 2, `track: spec-kit.json: tracker.<key> must be <type>, got <json>`): `goal` a positive int or null;
`sub_issues` a bool; `type_labels` an object of string to one of the six kinds, with at least one `task`; `version_label`
a string that compiles; `sections` an object of kind to a non-empty list of strings; an unknown key is an error.
A `spec-kit.json` that is missing is the defaults; one that does not parse is exit 2.

## The section parser ([REQ-V220-02], [REQ-V220-03])

`issue_format.parse(body) -> (summary_lines, {name: [content lines]})`, in this order:

1. Normalise `\r\n` to `\n`.
2. **Front matter:** when the first line is `---`, drop up to and including the next `---` line.
3. **Comments:** drop every `<!-- ... -->` span, multi-line included (a template's hints are not content).
4. **Walk the lines**, tracking fences: a line starting with ` ``` ` or `~~~` toggles "in a fence". Outside a fence, a line
   matching `^##\s+(.+?)\s*#*\s*$` starts a section; the name is lower-cased, inner whitespace collapsed, a trailing `:`
   dropped. `#` and `###` and deeper are content. A repeated name keeps the first section (shortcut: a duplicate is not
   reported, report it if duplicates show up in the audit).
5. **Summary:** the non-blank lines before the first section.
6. **Empty lines:** a content line is empty when it is blank, a fence line, or a placeholder: after removing every
   innermost `<...>` span, a leading `Key:` label (`^\s*[A-Za-z][\w -]*:`) and leading list (`-`, `*`, `1.`), checkbox
   and `#` marks, no letter or digit is left. So `#<story issue>`, `- [ ] <checkable statement>` and `Goal: <one line>` are empty;
   `List<String> breaks` is not (shortcut: a body line that is only an `<https://...>` autolink reads as empty; write the
   link bare).
7. A section is **present** when it has at least one non-empty line.

Findings from the parse, per kind's required list (`DEFAULTS` or `tracker.sections`):

| Finding text | When |
|---|---|
| `no summary line` | no summary line |
| `summary is N lines, want 1` | more than one |
| `missing section(s): Goal, Pick-up prompt (task)` | each required section not present, in template order, the kind in brackets |
| `pick-up prompt has N lines, want at most 8` | more than 8 non-empty lines in it |
| `pick-up prompt lacks Gate:` (and `Goal:`, `Read:`, `Do:`) | no line starting with that key, after optional spaces |
| `Parent says "<text>", want #N` / `want goal` | a present `Parent` section with no `#N` (the goal: no word `goal`) |

The pick-up prompt counts the raw non-blank lines inside the section, fence lines excluded, placeholders included (an
unfilled prompt is already missing by rule 7).

## The kind rule ([REQ-V220-04])

    kind(issue) = "goal"                          if issue.number == goal
                  type_labels[L]                  if the one type label L maps to bug, follow-up or retro
                  "story"                         if parent(issue) == goal
                  "task"                          otherwise (a task-kind label, or no or several type labels)

With no or several type labels the label finding is reported and the kind falls through to story or task, so sections are
still checked. `parent(issue)` is the native parent when `sub_issues` is on and the issue has one, else the `Parent`
section's first `#N` (another repo's `owner/name#N` is not a parent: the v172 `REF` pattern).

## The structure findings ([REQ-V220-05] to [REQ-V220-07], [REQ-V220-13])

Over open issues, pull requests excluded, each line `#N structure: <text>`; sorted by number, then text; then the summary
`track: N structure finding(s) among M open issues`.

| Text | When |
|---|---|
| `no parent` | not the goal, and neither a native parent nor a `Parent` `#N` |
| `parent #P is not open` | the parent is closed, or not an issue of this repo |
| `parent #P is not a story` | a non-story whose parent's parent is not the goal (a bug, follow-up or retro under the goal included) |
| `parent #A, but the body says #B` | `sub_issues` on, both present and different |
| `no milestone` | no milestone |
| `type labels: none, want one of enhancement, ...` / `type labels: bug, retro, want one` | not exactly one |
| `version label v110` | a label matching `version_label` (one line per label) |
| the parse findings above | per kind |
| `goal #G is not an open issue` | the configured goal is closed or missing (one line, number G) |
| `Next up is stale: want #a, #b, #c` | on the goal: the derived list differs from its `Next up` section's `#N`s, in order |

By the kind rule a story's parent is the goal by definition, so a story has no parent finding of its own.

**Next up** (`issue_format.next_up(tree)`): `tree` is the goal's sub-issues in order, each with its own sub-issues in
order. For each open story, its first open sub-issue, else the story itself. `track.py --next-up` prints
`1. #n title` lines, ready to paste into the goal's `Next up` section through `track.py edit`. Off when `sub_issues` is
false (`track: Next up skipped, sub-issues off`; shortcut: no order without sub-issues, add a body-ordered fallback if a
repo needs it).

## Queries and writes

All `gh api`, as in v172; GraphQL only where REST cannot read or write it.

| Need | Call |
|---|---|
| Issue fields for the check | the existing 100-issue `repository.issues` pages gain `body milestone{title} parent{number state}` (no `parent` when `sub_issues` is false); with `--no-board`, `projectItems` is dropped |
| Goal tree (Next up) | one GraphQL `issue(number:$g){number state subIssues(first:50){nodes{number state title subIssues(first:100){nodes{number state title}}}}}` (shortcut: 50 stories and 100 tasks per story) |
| Milestone title to number | REST `repos/R/milestones?state=open&per_page=100`, once per run |
| Parent's milestone | REST `repos/R/issues/P`, once per distinct parent |
| Create | REST `POST repos/R/issues` with `milestone` (v172's create plus one field) |
| Link under a parent | REST `POST repos/R/issues/P/sub_issues -F sub_issue_id=<REST id>` (`-F replace_parent=true` for `edit`) |
| Order | REST `PATCH repos/R/issues/P/sub_issues/priority -F sub_issue_id=<id> -F after_id=<prev id>`, one per issue after the first |
| Body, milestone | REST `PATCH repos/R/issues/N` |
| Labels | v172's REST POST and DELETE on `issues/N/labels` |

Before any write, `file` and `edit` check that the type label they will set exists (as v172 checks the status labels),
printing the `gh label create` line when it does not.

## CLI

    track.py [BOARD] [--repo R] [--specs DIR] [--goal N] [--no-board] --audit
    track.py [BOARD] [--repo R] [--specs DIR] [--goal N] --next-up
    track.py file [BOARD] [--repo R] [--specs DIR] [--no-board] [--dry-run]
                  (--kind K --title T --body-file F [--milestone M] [--label L ...] | --batch FILE.json) [STATUS]
    track.py edit [--repo R] [--specs DIR] [--dry-run] N --kind K --body-file F [--milestone M] [--label L]
    track.py order [--repo R] [--dry-run] P N1 N2 ...

`file` without `--kind` stays v172's (no body check), so existing callers keep working; the playbooks always pass
`--kind`. `--batch` entries: `{"title", "body", "kind", "labels", "status", "milestone"}`, `kind` and `milestone` optional
as on the CLI. `edit` and `order` never touch the board. `--next-up` and `--audit` are read-only.

## Exit codes

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `track.py --audit` | no board mismatch and no structure finding | any mismatch or finding (lines on stdout) | bad argument, bad config, gh failure, rate limit (stderr) |
| `track.py --next-up` | list printed | none | as above, or `sub_issues` off |
| `track.py file` / `edit` / `order` | written (or printed with `--dry-run`) | none | as above, or a body missing a section of its kind (every one listed, nothing written), a missing label, an unknown milestone |
| `merge_bar.py` | unchanged: after a merge, an audit finding (now including structure) makes exit 3; `--audit` alone exits 1 on a finding | | |

## Templates ([REQ-V220-01])

The exact text of each file. GitHub-compatible front matter (`name`, `about`, `labels`), so a project may copy the folder
to `.github/ISSUE_TEMPLATE/`; `track.py` and the parser drop it. Placeholders are `<...>` and read as empty, so an
unfilled template fails the check everywhere it would be filed. The shared sections come first, in the same order, in every
kind.

`kit/templates/issues/task.md`:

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

`kit/templates/issues/story.md`: front matter `name: Story`, `about: A feature or epic under the goal; holds its tasks`,
`labels: enhancement`, then the task body up to and including `## Spec` with these changes: summary
`<One line: what this story gives its users.>`; Goal `<The end state, as a user of the result sees it.>`;
Parent `#<goal issue number>`; then:

    ## Tasks
    - [ ] #<task issue number> <title> (wave <n>, depends on #<n>)

    ## Pick-up prompt
    ```text
    Goal: <one line>
    Read: <the spec folder, the design's decisions, the open task issues>
    Do: <the next unfinished task, or: write the spec first>
    Gate: <the story's gate command>
    ```

`kit/templates/issues/goal.md`: front matter `name: Goal`, `about: The top of the tree: what the work is for; holds the
stories in order`, `labels: enhancement`; summary `<One line: the end goal.>`; Goal `<The end state the maintainer wants.>`;
Why and Done when as in the task; Parent `goal`; Spec `<the design or roadmap path, or: none yet>`; then:

    ## Next up
    <generated by track.py --next-up; one line per open story, in story order>
    1. #<issue number> <title>

    ## Pick-up prompt
    ```text
    Goal: <one line>
    Read: this issue's Next up, then the first issue listed
    Do: pick up the first Next up issue from its own pick-up prompt
    Gate: track.py --audit exits 0
    ```

`kit/templates/issues/bug.md`: front matter `name: Bug`, `about: Something that does not work as specified`,
`labels: bug`; the task's shared sections (Parent `#<story issue number>`), then:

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

`kit/templates/issues/follow-up.md`: front matter `name: Follow-up`, `about: A non-blocking finding from a review, kept for
later`, `labels: follow-up`; the shared sections (Parent `#<story issue number>`), then:

    ## Source
    <the pull request and review comment or verdict row it came from>

    ## Pick-up prompt
    ```text
    Goal: <one line>
    Read: <the source review and the code it names>
    Do: <the change the finding asks for>
    Gate: <the command that must exit 0>
    ```

`kit/templates/issues/retro.md`: front matter `name: Retro action`, `about: A lesson from a retro that becomes work`,
`labels: retro`; the shared sections (Parent `#<story issue number>`; Done when holds the measure), then:

    ## Root cause
    <why the pain happened, not what happened>

    ## Source
    <the retro entry it came from>

    ## Pick-up prompt
    ```text
    Goal: <one line>
    Read: <the retro entry and the evidence it cites>
    Do: <make the lesson a check or a tool where it can be one>
    Gate: <the command that must exit 0>
    ```

The builder writes the six files from this text; task 1's test compares each file's section list with
`issue_format.DEFAULTS`, so the two cannot drift.

## Trade-offs

**Parent: GitHub sub-issues, a body field, or both**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Both: native sub-issue authoritative, `Parent` section required and cross-checked** | Tree, progress counts and order in GitHub's UI; a plain-text breadcrumb any reader or other tracker sees; a fallback where sub-issues are off | Two places to agree | Disagreement is a finding; `edit` writes both in one call; rollback: drop the cross-check line | — |
| Native sub-issues only | One source | No breadcrumb in the text; nothing on a repo without them ([REQ-V220-10]) | The check reads one field | Fails requirement 7 |
| Body field only | Works everywhere | No tree, no progress, no order in GitHub; ordering Next up needs a second convention | Plain text to grep | Loses the order the Next up list needs |

**Kind: labels or GitHub issue types**

Measured 2026-12-09: `natsaros7/specter` is user-owned (`owner.type: User`); `repository.issueTypes` lists `Task`, `Bug`,
`Feature`, and #343's REST `type` is null. Custom types are an organization feature, so a user repo cannot add goal,
story, follow-up or retro. Whether a type can be set on a user repo was not tried (it writes to an issue).

| Option | Gains | Costs | Ops impact | Why not |
|---|---|---|---|---|
| **Type labels mapped to kinds, story by position** | Works on user and org repos; the labels already exist; one config key | A label can be wrong or missing | The check reports it; `edit` fixes it | — |
| GitHub issue types | Native field, one per issue by construction | Three fixed types on user repos; GraphQL-only writes | Another read path | No goal, story, follow-up or retro |
| A `Kind:` line in the body | Explicit | A fourth field to keep true; duplicates the label | — | Labels already carry it |

**Where the check runs**

| Option | Gains | Costs | Ops impact | Why not |
|---|---|---|---|---|
| **Inside `track.py --audit`, which `merge_bar.py` runs** | Every landing checks it with no new wiring; one config, one fake `gh` | `track.py` grows; the pure part moves to a library for the budget | One more line group in the audit output | — |
| A new `structure.py` | Separate concern | A second script, a second fake, a second merge_bar call | Two audit outputs | The design shows no need for it |
| A gate (G-number) | Blocks pushes | Gates are offline and the check needs the network | — | Requirement 6 |

**The pick-up prompt: free text or keyed lines.** Keyed (`Goal:`, `Read:`, `Do:`, `Gate:`): checkable and the same on
every issue, at the cost of four fixed words; free text cannot be checked beyond length. Keyed.

**Fit:** the maintainer's ask of 2026-12-09 (Why); filed in 0.14.0, where the factory starts filing its own issues
(v200, v210) and needs one shape to file. Verdict: prio, ahead of the next v200 and v210 tasks that file issues.

**Reversibility and future look:** two-way doors. With no `tracker.goal` everything behaves as before, so rollback is one
config line. A Jira adapter later reuses the templates and `issue_format.py`, only the reads change. The v210 organizer can
call `track.py --next-up` instead of ordering by hand.

## Tests

`tests/track_test.py` (G3 section 32 already runs it; no `.sh` edit): its fake `gh` gains `body`, `milestone`, `parent`
on issue nodes, the goal tree query, and the REST paths above. `issue_format` cases import the module directly.
`tests/merge_bar_test.py` for `--skip-track`. Every task: `python3 tests/track_test.py`, then
`sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured).

## Rollout / rollback

Projects get the templates, the library and the commands on the next release; nothing checks their issues until they set
`tracker.goal` (the `upgrading.md` action). On specter, the migration (task 6) sets it last, after the audit is clean, so
landings never exit 3 on the backlog. Rollback: remove the `tracker` key.

## Spec and doc impact

`kit/docs/pipeline.md`, `kit/docs/upgrading.md`, `CHANGELOG.md`, the playbooks and cards in [REQ-V220-14],
`kit/roles/gates-and-tools.md` (the library). `docs/retro/ledger.md` gets a working rule for the #76 checkpoint (task 6).

## Open questions

None for the maintainer. Calls made here (two-way doors): labels over issue types; both parent sources; the check opt-in
by `tracker.goal`; `file` without `--kind` kept for old callers.
