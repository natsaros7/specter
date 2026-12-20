# v171 Merge bar hardening — Requirements

Status: In progress 2026-12-07
Tracker: #424 (ready.visible hides text GitHub renders), #436 items 1, 2 and 4 (merge_bar.py advisories from v170's final
review). Story branch `story/bar-hardening/integration`, from `main` at `dd61260` (v170 merged). Size S: trust layer,
built on deep, a deep adversarial review. It lands before R3 run 3 uses the kit's merge bar on a scratch copy of specter.

## Why

Verified on `main` 2026-12-07 (`dd61260`):

- **`ready.visible` hides rendered text (#424).** It strips HTML comments before it reads fences, across blank lines, and
  splits with `splitlines()`. A `<!--` inside a fence or a code span, an empty `<!-->`, a mid-line `<!--` followed by a
  blank line, or a U+2028 fake fence line hide every line after it. `provenance.py#check` reads the body through it, so
  on 2026-12-07 #425's body, which quoted a bare opener in a code span, had its `### Gates` block hidden ("found 0") and
  provenance refused. `pr_body.py#lines` already walks a body in document order; `ready.py` kept its own copy (v170 froze `ready.py`).
- **The bar trusts GitHub's list filters (#436 item 1).** `merge_bar.py#cleanup` retargets every PR the `base=` list
  returns and counts every PR the `head=` list returns. A filter GitHub ignored would retarget every open PR.
- **A push after the merge loses the branch (#436 item 2).** The DELETE runs whatever the branch holds by then.
- **An unexpected exception after the merge exits 1 (#436 item 4)**, which the docs read as "refused, nothing merged".
- **The profile's Branching row** still says task PRs merge "via the merge-at-bar script", the retired out-of-repo one.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V171-01] | `ready.visible` SHALL read a body by the same walk as `pr_body.lines` (one function), and SHALL never count a block GitHub may hide: lines split on `\n` only (CR LF and CR read as `\n`); fence state first, and nothing inside a fence is a comment; outside one, a `<!--` at 0 to 3 spaces that does not close on its line hides up to the first line holding `-->`, and a comment closed on its line (`<!-->` and `<!--->` included) is cut out. GitHub's HTML blocks are not emulated: any other `<!--`, a `<?`, `<!X` or `<![CDATA[` (outside a code span; a line that starts with `<!--` reads no code span, and on a line that starts with another tag, or follows one before a blank line, pairs that differ with and without code spans are ambiguous too), or a fence opened in a run of lines that started with a tag, is ambiguous: `visible` drops everything from there, so provenance finds no Gates block after it and refuses, and `pr_body.check` reports it as its one finding. Any other line break `str.splitlines` knows (U+2028 among them) reads as a space, so no later split makes a line GitHub does not. What `ready.py` checks is unchanged. | G3 33b: a Gates block after #424's inputs (an opener in a fence, an opener in a code span, `<!-->`, a U+2028 fake fence) is visible; a real comment and a real fence still hide theirs; a `### Gates` after a U+2028 is no heading; a bar run whose body quotes a bare opener in a code span above its Gates block merges (red at `dd61260`). A Gates block after a mid-line unclosed opener, `<div><!--`, `<details><summary>x</summary><!--`, `<div>` + a fence line + `<!--`, `<pre>` + a mid-line `<!--`, `<!-- a --> <!--`, `<?x`, `<span><!--`, `> <!--`, `- <!--`, `> <div><!--` and `<source><!--` is not counted, and the bar refuses the last four and a `<div>` comment holding Gates and Review; a comment closed on its line inside a `<div>` hides only itself; `pr_body.check` gives one finding for `<search><!--`, a lone `<span>` then `foo <!--`, `<? x >` and a tag line whose code span quotes `<!--`, each hiding a BLOCKER item; a clean template body still passes and merges (red at `7132b10` and `05aeac4`). |
| [REQ-V171-02] | Before it counts a PR from the `head=` list as a user of the branch, the bar SHALL check that the PR's head is that branch in the repo; before it retargets one from the `base=` list, that its base is that branch. A PR that fails the check is skipped, with a line printed. | G3 33b: a `head=` reply whose PR has another head is skipped (the branch is deleted); a `base=` reply whose PR has another base gets no PATCH. Red at `dd61260`. |
| [REQ-V171-03] | The bar SHALL keep the head branch, remote and local, when the protected read's `commit.sha` is not the merged head (a push after the merge), with no retarget and the reason printed; the landing exits 0 and the audit has no finding for it. A protected read with no branch sha is a cleanup failure (exit 3). | G3 33b: a branch read at another sha keeps the branch with no PATCH or DELETE, prints why, exits 0. Red at `dd61260`. |
| [REQ-V171-04] | An exception the bar does not expect, or Ctrl-C, raised at or after the merge call (the call, the re-read, the cleanup, the audit after a merge), SHALL exit 3 with a line saying the PR may be merged and is never to be retried. Exit codes before the merge call do not change. | G3 33b: an exception in the cleanup and one in the audit after a merge each exit 3 with no traceback exit 1 (red at `dd61260`); a SIGINT during the cleanup exits 3, not 130 (red at `7132b10`). |
| [REQ-V171-05] | The docs SHALL claim only what the code does: the profile's Branching row names `kit/scripts/merge_bar.py`; `merge_bar.py`'s docstring and `kit/playbooks/parallel.md` Landing step 5 state the new keep rule and the exit 3; `CHANGELOG.md` records the story. | G4 green; `git grep -i merge-at-bar .specs/steering` finds nothing. |
| [REQ-V171-06] | Nothing else changes: `provenance.py`, `gates.py`, `track.py` and the orchestrator keep their code, `pr_body.py`'s rules are unchanged, no dependency or workflow is added, no hygiene pin grows. | G1 to G4 and G6 green; the story's diff touches none of those files' code. |

## Out of scope

- #436 items 3, 5, 6 and 7 stay in #436 (design.md, "Known gaps").

## Decisions

None is the maintainer's by rule: no release, tag, setting, `AGENTS.md` row or gate changes.
