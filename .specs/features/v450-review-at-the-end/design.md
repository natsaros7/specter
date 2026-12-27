# v450 Review at the end — Design

## Two kinds of guarded path ([REQ-V450-01])

`orchestrator/workspace.py#HELD` lists the gate-runner and toolchain homes, and `GUARD_EXTRA` stays the union, so the
host-mode refusal and every other caller see the same globs as before. `Workspace.guarded(files, held=False)` leaves
`HELD` out. `Workspace.held(files, runtime)` returns the files that `guarded` finds and `guarded(held=False)` does not.
That is two runs of the base's `tiers.py` child, and the second runs only on the first's hits. So a path an entry script,
a Knowledge link or a `tiers.py` glob also guards is hard by construction. One more rule keeps a gate runner hard in any
form its row runs it (`timeout 900 sh scripts/gate.sh`, `cd -P api && ./mvnw`, `bash "$PWD/x"`, a loop over
`scripts/test-*.sh`): `orchestrator/gatebox.py#row_names` takes the last path component of every word of every base row,
and the second `tiers.py` run gets each as the globs `<name>`, `*/<name>`, `<name>/*` and `*/<name>/*` (a file, or a
folder a row runs such as `run-parts scripts/gates.d`), so `tiers.hit` matches them under the tier label's own fold. It over-matches on purpose: a word that only looks like a name keeps a path hard, which is the old
behaviour. A script a row runs only through another script (a `guards` command in `spec-kit.json`, a helper a gate script
sources) is no row word: like the tests an entry script runs, it can be built, and the review reads it. With no table to
read, `held` holds nothing.

| Path kind | Why it is guarded | After v450 (container) |
|---|---|---|
| Judge and rules: `tiers.py` globs, `orchestrator/*`, the driver, `requirements.md`, `tasks.md`, the kit, any path a Gates row names, ratchet, pass list | a run could change what judges it | hard stop, unchanged |
| Gate runners and toolchain pins: `scripts/*`, `mvnw`, `.mvn/*`, `.sdkmanrc`, `.nvmrc` | an edit could fake a green gate, or change the JDK the gate uses | built when named; the PR waits for the maintainer |

Host runtime keeps every path hard. There the gates run on the host, and the host-mode refusal (`orchestrator/gatebox.py#refusal`) lets a
row run only guarded scripts, so a held edit would be an agent-written script running on the maintainer's machine.

## Named paths and the trust check ([REQ-V450-02])

`orchestrator/workspace.py#named` is the one reader: `by_hand` and the trust check both use it. It takes the backticked spans of the design Touches and of the task's own line, plus each span's whitespace words, so
`` `bash -n scripts/load.sh` `` names `scripts/load.sh` (#882). Matching is exact: a glob in Touches names nothing.

Named is the right test because the task's line and its `requirements.md` are guarded and come from a spec the maintainer
merged (the spec approval station): the person who reviews the PR at the end already agreed that this task changes that
file. The design's Touches line is not guarded, so a run could widen it. That widens only what waits for the same review,
never what merges on its own.

`orchestrator/build.py#trust_check` computes the hits as before, then takes `held(hits)` that the task names out of them and journals
them as `held`. Whatever is left halts as before, with the same `guarded-task` or `tripwire` kind.

A gate round runs the task's own copy of a held script. A gate that ran the base's copy would test nothing of the change
(task 3's own check is `bash -n scripts/load.sh`). In container runtime the gate container keeps that copy off the host.
A faked green there costs only the maintainer's review, which the PR waits for anyway, so the hold's reason says the
gates ran the task's own copy and names the paths: the review knows where to look. A script a Gates row names, the part
that decides what runs and what passes, stays hard. The review at the bar into the integration branch runs at the
factory's usual depth; the maintainer's own read at the end is the deep one. `.sdkmanrc` and `.nvmrc` pick the gate's JDK and Node from the base
(`orchestrator/toolchain.py#prep`), so a change to them is gated on the old toolchain. The maintainer reads that in the
diff before the merge.

| Option | For | Against |
|---|---|---|
| A. The task's copy, container only (taken) | the gate tests the change; the box keeps it off the host | a hostile edit can fake its own green: the maintainer's review is the check |
| B. The base's copy for held paths | a gate the task cannot touch | tests nothing of a script change; restoring files per round adds a path that can drift |
| C. Keep the hard stop (before) | nothing to review | the factory builds almost nothing on a repository whose gate runners live in `scripts/` |

## The hold ([REQ-V450-03])

`orchestrator/publish.py#hold` sets `self.stop` to `Halt(kind="maintainer-review")` when the trust check passed held paths and nothing
else stopped the run. In platform mode it runs after `bar_check`, so a body finding keeps its own decision (its reason gains the held paths), and
`post_text` keeps the ready text for this kind. The draft flag comes with the PR's creation, so a failed label write still
leaves a PR the organizer holds (`orchestrator/task_loop.py#waiting` skips drafts). `run_task` raises the stop after the push as for any
draft, and `escalate` labels the PR and posts the maintainer's action. The maintainer marks the PR ready and merges it, or
marks it ready and removes the label so the bar merges it on the next run, or closes it.

The `pushed` journal line carries the kind, and `orchestrator/resume.py#recover` reads it back (`decision` for anything else), so a
resumed run ends on the same hold.

| Option | For | Against |
|---|---|---|
| A. A draft PR with the ready text, labelled (taken) | the organizer already holds drafts and labels; the draft comes with the PR | the maintainer marks it ready before merging |
| B. A ready PR, only labelled | one click less | a failed label write leaves a PR the bar merges without a person |
| C. The tier label (`human: required`) | one rule for both | the bar into an integration branch reads no tier: nothing holds the PR there today |

## Briefs, plan, spec guard and card guard ([REQ-V450-04] [REQ-V450-05] [REQ-V450-06])

`orchestrator/dispatch.py#held_brief` fills `{held}` in `builder.md` and `planner-fix.md` from `held(named)`. The guarded glob list stays whole,
so the writer still sees every path that halts. `orchestrator/spec_station.py#by_hand` returns `(lines, buildable, hand)`, where `hand` counts the by-hand tasks. It
moved from `operations.py` to sit beside its main user, the spec guard, and to keep `operations.py` under its line budget.
A word inside a command counts only when it is held: a hard path there is most often the gate script the task runs
(`` `sh scripts/check.sh` passes ``), and counting it would send back every story of a project whose tasks name their gate. `orchestrator/spec_station.py#guard_check` raises `AllGuarded` when
`hand == buildable`. `orchestrator/operations.py#card_guarded` asks `guarded(held=False)` in the container runtime, so a held path counts as
buildable.

## Docs ([REQ-V450-07])

`docs/guardrails.md`, `docs/lifecycle.md` (T16, T34, K29, K55, K62; `docs/overview/task-flow.html` is generated from it),
`docs/glossary.md`, `docs/how-it-works.md`, `orchestrator/README.md` (the plan line and the rung table) and
`docs/run-the-factory.md` (the held task PR at a wait point).
