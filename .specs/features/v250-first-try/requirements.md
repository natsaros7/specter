# v250 First try: one gate entry point at an exact head, and a handover that passes the bar the first time — Requirements

Status: Approved 2026-12-12 (Q1 c and Q2 b by the maintainer; Q3 a by the controller; see design.md Decisions)
Tracker: #556 (one gate entry point) and #557 (first-try handover), part of #343 (goal). Branch `spec/v250-first-try`;
story branch `story/first-try/integration`. Size S: one kit script gains a mode, one kit script gains a subcommand and
two rule changes, one new kit script, one shell change by the controller, cards and playbooks.

## Why

Retro 5 (2026-12-11) and the v240 and v210 stories (2026-12-11/12) show the same two leaks: gate runs spent on a head
that was not the one merged, and PR bodies fixed by hand after the bar or a reviewer bounced them.

**Gate runs (#556).**

- Voided by a moving tree or head, five times: #384/#385 (Retro 4), `65cc62e` (v230 task 8) and #552 at `a06c628` read
  "tree changed during gates"; #585's run at `9ee9c89` was stopped after a review fix moved the head; #535's run at
  `51a3e11` failed G1 on a 242-character test line that the fixer had reported hygiene-clean, because it ran hygiene
  before its last edit.
- Typed by hand: the controller wrote the detached-worktree command (working rule 19) for every head, about 15 times
  across v240 and v210, and once removed a stopped run's container and worktree by hand.
- Spent on a head that cannot merge: #527's full run at `3ce71a5` went to a head that conflicted once its sibling #525
  merged (#508, 2026-12-11 08:39Z).
- Slow or false on the host: G3/G6 took 69 min on the host against about 9 in a container (v200 eval Finding 1); four
  host selftests at once gave a false rc=124 (#330); a story review's host o17 was stopped after 20 min.
- The block says only the end: `kit/scripts/gates.py` (lines 187-188 at `ec0a674`) stamps `- commit:` after the run,
  so a head that moved during it shows only as "tree changed".
- The container path needs a mount: `tests/gates.sh` (line 43 at `ec0a674`) bind-mounts the checkout, and
  `tests/gates.sh` (line 30 at `ec0a674`) notes that a runtime sharing only the home folder mounts anything else empty.
  The factory Colima profile (#438, 2026-12-11) shares only `~/.specter-run` and the projects folder, so a copy under
  `$TMPDIR` mounts empty there.

**Handovers (#557).**

- The bar refused #549: "In one line missing"; the builder wrote `**One line:**` from a scratch brief while
  `kit/playbooks/final-pr.md` (line 33 at `ec0a674`) says `**In one line:**`. `pr_body.py skeleton` does not exist;
  builders wrote bodies by hand again in #580 and #585.
- The blocker rule refused re-verify reviews that list closed findings: `pr_body.py check` flagged "Blocker 1/2/3" in
  #547's Notes, and `fill` refused #585's re-verify twice on "Blocker 1 (...): fixed". The controller reworded both
  review files by hand. The rule is `kit/scripts/pr_body.py` (lines 203-220 at `ec0a674`).
- No merged task line of v210, v220 or v230 was ticked; the v230 page read "0 of 7 tasks done" with 5 merged (#508).
  Factory-built task PRs tick themselves (#484); hand-run builders were never asked.
- #547's Evidence pointed at a local folder with "controller to push"; 2 of 60 bodies embed an image.
- `fill` and `check` want `- reviewed at:` to be the head: `kit/scripts/pr_body.py` (lines 258-264 at `ec0a674`) and
  `kit/scripts/pr_body.py` (lines 307-309 at `ec0a674`). Provenance, which the bar runs first, accepts a review followed
  by clean merges of the base: `kit/scripts/provenance.py` (lines 113-133 at `ec0a674`). After the story branch was
  merged into #580, a whole re-review ran only to satisfy `fill`.

## User story

As the controller (and any agent that gates or hands over a PR), I want one command that gates an exact head where it
is fast and honest, and one command that makes a PR body pass the bar before I hand it over, so that no gate run is
voided and no PR bounces for a reason a script could have fixed first.

## Requirements

Terms: **the copy** is a detached worktree of the head under `$TMPDIR`. **The block** is the `### Gates` block
`gates.py` prints. **Base findings** are `pr_body.check` findings that are not `review:` ones (parts, placeholder,
evidence, html).

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V250-01] | **One gate entry point at an exact head.** `gates.py --head SHA --base REF` SHALL first run `git merge-tree --write-tree REF SHA`; a conflict SHALL print `gates: <sha> conflicts with <REF>: rebase first. Nothing run` and exit 2 with no row run. Otherwise it SHALL add the copy (`git worktree add --detach`), run the Gates table of the copy's `.specs` in the copy, print the block, and remove the copy on every exit (green, red, an exception, SIGTERM or Ctrl-C). `--head` without `--base`, or a sha or ref git cannot resolve, SHALL exit 2 with nothing run. | `tests/gates_head_test.py` on a temporary repo: a row that writes into the source worktree while the run goes on, then a row that reads the copy: the block reads `verdict: ready`, `- commit:` the sha with no `+dirty` and no `tree changed` line; a head that conflicts with the base exits 2 with `rebase first` and no row's marker file exists; after a green run, a red run and a SIGTERM mid-run, `git worktree list` holds only the source and the copy's folder is gone; a missing `--base` exits 2. |
| [REQ-V250-02] | **The block says where the run started.** `gates.py` SHALL print `- started at: <sha>[+dirty]` (taken before the first row) on the line above `- commit:`. Consumers that read `- commit:` (ready.py, provenance.py, `pr_body.py fill`) SHALL read the block as today. | `tests/gates_head_test.py`: in `--head` mode both lines name the sha; in plain mode a row that commits makes them differ and `tree changed during gates` shows; `ready.check_gates` on a block with the new line gives the same result as without it. |
| [REQ-V250-03] | **Specter's container run works from any copy on the factory profile.** `tests/gates.sh --docker` SHALL, when the checkout is clean, stream `git archive HEAD` into the container over stdin instead of bind-mounting the checkout (a dirty checkout keeps today's mount); SHALL use `~/.colima/factory/docker.sock` when `DOCKER_HOST` is unset and that socket answers, else the current Docker; and SHALL exit 2 with `gates: no Docker (colima start factory), or run the bare sh tests/gates.sh on the host` when none answers, before any gate starts (in a `gates.py` run, that row reads `FAIL (exit 2)` with this line on stderr, never a Docker error mid-gate). The container SHALL carry a name and be removed when the script gets INT or TERM. The host run stays the bare command; the specter Gates table never calls it. | Scripted transcript in the task PR: from a copy under `$TMPDIR` with the factory profile up, `sh tests/gates.sh --docker --only G1` exits 0 (on `ec0a674` it exits 2 with `/src is empty`); `DOCKER_HOST=unix:///nonexistent sh tests/gates.sh --docker --only G1` exits 2 with the no-Docker line; after a TERM during G3, `docker ps -a` lists no gates container. |
| [REQ-V250-04] | **A body skeleton with the exact labels.** `pr_body.py skeleton` SHALL print the five summary parts with the labels the check reads (taken from the check's own label list), a before and after table, an `### Evidence` heading and the two fill marker lines, each slot a `<...>` placeholder. | `tests/merge_bar_test.py`: every printed label matches the check's label pattern; the raw skeleton gives placeholder findings (it cannot be handed over unfilled); the skeleton with every `<...>` replaced by a word gives no base finding. |
| [REQ-V250-05] | **One pre-handover command.** `handover.py --pr N --repo OWNER/NAME --task FEATURE/N [--shots DIR]` SHALL, in this order: refuse (exit 2, nothing written) a working tree with uncommitted changes; tick task N's line in `.specs/features/FEATURE/tasks.md` when it is unticked, commit only that file and push the branch; add every PNG, JPEG or GIF in DIR to the `evidence` branch at `<N>/<name>` without a worktree and without a force push (a rejected push refetches and retries once), and write one `![name](https://raw.githubusercontent.com/OWNER/NAME/evidence/<N>/<name>)` line per file under the body's `### Evidence` heading (adding the heading above the fill markers when missing, never a link twice); run `hygiene.py`; then run `pr_body.check` on the body: any base finding exits 1 with its lines, else it prints `handover: ready at <sha>` and exits 0. A second run changes nothing. | `tests/handover_test.py` on a temporary repo with a bare remote and a fake `gh`: the tick lands as one commit on the remote and a second run makes none; a shot lands on `evidence` at `<N>/<name>` and the body gets its link once over two runs; a body without "In one line" exits 1 naming it; a dirty tree exits 2 with no commit, push or PATCH; a task line already ticked makes no commit. |
| [REQ-V250-06] | **A closed blocker is not an open one** (design.md Q1). In the Review scope, a list item or bold lead naming BLOCKER(S) whose words after an optional id and parenthesis start with `fixed`, `closed` or `resolved` SHALL not count as a blocker. Every other blocker form keeps failing, headings included. | `tests/merge_bar_test.py`: `- Blocker 1 (scratch-copy PR attribution): fixed. ...` and `- **Blocker 2** resolved at 9ee9c89` pass under `### Notes`; `- Blocker 1: the null case still crashes` under `### Notes` fails; `### Blockers` followed by `- Blocker 1: fixed` fails as today; every existing blocker case keeps its result. |
| [REQ-V250-07] | **The reviewed sha's relation to the head is provenance's** (design.md Q2). `pr_body.check(body, head)` and `fill` SHALL require one `- reviewed at:` line holding a 7 to 40 hex sha, and SHALL no longer require it to be a prefix of the head. The Gates commit and the gates line stay bound to the head. The bar runs provenance before the check, unchanged. | `tests/merge_bar_test.py`: a body whose `- reviewed at:` is an older sha, with Gates and gates line at the head, passes `check(body, head)` and `fill` writes it; a non-hex or doubled `- reviewed at:` still fails; the existing merge-bar case where provenance fails still refuses, nothing merged. |
| [REQ-V250-08] | **Cards and playbooks call the two commands.** `next-task.md` step 8 and `final-pr.md` SHALL start a body from `pr_body.py skeleton` and run `handover.py` before the handover comment, and the builder card SHALL say the same for a brief that has the builder push (its Never list keeps commits with whoever hands over otherwise); the inspector card and `review-loop.md` SHALL cite the controller's gates line and never re-run G3 or G6 (a reviewer may run one named test to check a claim); the gate steps SHALL name `gates.py --head SHA --base REF` as the one way an agent gates. AGENTS.md's gate paragraph is the maintainer's file: the story PR proposes its text (design.md "AGENTS.md"). | `sh tests/gates.sh --only G4` exits 0 (org_check reads the cards); `grep -l "handover.py" kit/roles/builder.md kit/playbooks/next-task.md kit/playbooks/final-pr.md` lists all three; `grep -l "gates.py --specs .specs --head" kit/roles/inspector.md kit/docs/review-loop.md kit/playbooks/next-task.md` lists all three. |
| [REQ-V250-09] | **Everything else stays as it is, and the story proves itself.** The bar's checks refuse nothing new; no new dependency; Python 3.8 clean; every gate green. The story's own task PRs from task 4 on are gated with `gates.py --head` and handed over with `handover.py`. | `sh tests/gates.sh --docker` exits 0 at every task head; the story PR's Evidence links the `--head` transcripts and the first-try bar runs of tasks 4 and 5. |

## Out of scope

- **A gate run in the bar.** `merge_bar.py` keeps trusting the block; a commit status posted by the line is #343 slice 2.
- **Starting or stopping Colima from a gate** (design.md Q3): the controller starts the factory profile for a wave.
- **AGENTS.md itself**: the story PR proposes the paragraph; the maintainer edits and merges it.
- **Evidence for private repos**: raw links open only for readers of the repo; specter is public.
- **Factory-built task PRs**: they tick themselves (#484); `handover.py` is for hand-run builders and the controller.
