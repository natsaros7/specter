# Playbook: final PR

Owner: Organizer

Open the one PR that brings a finished story from its integration branch into the default branch. It is written for the customer
first. **Run on:** a deep model. Only the maintainer merges it, with a **merge commit, not a squash**, so the task history survives.
Roles: [`../roles/README.md`](../roles/README.md).

1. **Check the story is done.** Every task PR is merged into the integration branch, the epic's end state is met, and the gates pass
   at the integration branch's head.
2. **Start from the draft** of section 1 that [`goal.md`](goal.md) wrote first, and update it to what was built.
3. **Fill the template below.** Every claim links to its evidence: a task PR, a decision record, a gate output.
4. **Put the trust layer first.** Any planned trust-layer change goes first under "Where to look", with why it matters. No trust-layer
   change reaches the default branch without the maintainer's merge.
5. **Run the final review** and paste its result, with the gates, at the head ([`review-loop.md`](../docs/review-loop.md)). When the
   story holds a planned trust-layer change, the final review is deep and adversarial.
6. **Open the PR**, then stop. The maintainer reads it, may ask for changes, and merges it. Never merge it yourself.
7. **After the merge,** close the epic and hold the story retro ([`retro.md`](retro.md)).

## Template

```
## 1. What it does and for whom
<two or three plain sentences: the change a user will see>

## 2. Goal and end state
- <end-state point>: <evidence: a link, a command and its output>

## 3. What changed, wave by wave
- Wave 1: <task title> (#<PR>), <task title> (#<PR>)
- Wave 2: ...

## 4. Decisions taken along the way
- <decision>: <link to its record>

## 5. Where to look
1. <place, planned trust-layer changes always first>: <why it deserves your attention>
2. <place>: <why>
3. <place>: <why>

## 6. Risks and known limits
- shortcut: <the limit>, <the trigger to upgrade>

## 7. Gates and review
### Gates
<each gate command with its exit code, at the head>
### Review
- reviewed at: <full sha>
- <the verdict of the fresh-context review at the head>
### Evidence
<screenshots, transcripts and repro commands the reviewer verifies>

## 8. Cost and wall time
<cost of the story's runs, hours from goal approval to this PR>
```

## Until the code lands

The Organizer seat is empty: the session acting in it writes this PR by hand from this template. The next story, "the organizer in
code", assembles sections 3, 4 and 8 from the tracker.
