# v266 Workspace becomes an object the task run owns: Design

## Approach

The seam goes where the worktrees and their containment already live: `orchestrator/workspace.py#Workspace`. The class
keeps its method bodies, because their attribute names (`self.task_wt`, `self.inv`, `self.head`, and so on) become the
object's own attributes. What changes is who may write them: after this story only the object does.

The interface the stations call, on `self.ws` (or `run.ws`):

| Group | Member | Callers after the move |
|---|---|---|
| Lifecycle | `open(base, expect=None)`: add the base and task worktrees detached at `base`, record `adm`, set `base` and `head`, record the invariants | prepare, spec_station |
| | `review_tree()` returns the fresh reviewer worktree at `head` and re-records `gitdir` and `work`; `review_clean()` is True when the reviewer left it untouched | review |
| | `expect(name)`: one more entry the work folder may hold | route |
| | `export(n)` returns `gatesdir/<n>` with the head exported for the gate container | gaterun |
| | `cleanup()`: remove the worktrees, the work folder, prune | task, record, spec_station |
| Reads at the base | `at_base(path)`, `kit(script, *args)`, `guarded(files)` | assemble, dispatch, passlist, prepare, review, spec_station, build, operations |
| Task worktree | `git(*args, errors=)`, `commit(message, ident, round)`, `nested_repos()` | build, publish, review, spec_station, passlist |
| Containment | `snapshot()`, `verify(who)` | dispatch, build, gaterun, publish, review, spec_station |
| Read-only state | `sandbox`, `work`, `base_wt`, `task_wt`, `review_wt`, `gatesdir`, `base`, `head`, `inv` | every station |

Private after the move: `gitstate`, `taskgit`, `adm`. Leaving the class: `changed` (to `Build`), `check_remote` and
`gates_env` (module functions in `workspace.py`). The deletion test: delete the object and the worktree setup reappears
in two stations, the invariant writes in four, and the containment check in six.

Steps, each one commit that keeps G6 green:

1. **Characterise** ([REQ-V266-01]). `orchestrator/tests/workspace_test.py` pins the uncovered paths against today's classes
   (requirements.md's table), and five `# guard:` markers go on `verify` and `commit`. The test builds a real git
   sandbox in a temp dir; the TaskRun case patches `task.STATE`, the SpecRun case passes a stand-in platform with
   `owned()`, `fetch()` and `bot_user_id=None`. The setup-failure cases pre-create `work/base` with a file in it.
2. **Introduce the object** ([REQ-V266-02], [REQ-V266-03]). `Workspace.__init__(sandbox, work, journal)` sets the paths under `work`; `open()` replaces
   both setups' worktree and invariant code; `commit` takes `round`; `cleanup()` replaces `_cleanup`. `TaskRun` and
   `SpecRun` drop the base class, build `self.ws`, and define `base` and `head` as properties over it. A temporary
   `__getattr__` on both classes forwards the Workspace names (a fixed tuple; anything else, `ws` included, raises
   `AttributeError`) so the stations not yet moved still run, and a `__setattr__` refuses those names, so a write that
   step 2 missed fails G6 at once instead of shadowing `ws`. Both carry a `shortcut:` comment and go in step 4.
3. **Move the remaining writes and trim** ([REQ-V266-03], [REQ-V266-05]). `review_tree()`, `review_clean()`, `expect()` and `export()` take the code
   from review.py, route.py and gaterun.py; `check_remote`, `gates_env` and `changed` leave the class.
4. **Move every read and delete the bridge** ([REQ-V266-04]). Each station reads `self.ws.<name>`; the three stand-in fixtures set a
   `ws` stand-in; the bridge goes; `workspace_test.py` gains the `ast` check that no station reads a Workspace name off
   `self` or `run`.
5. **Docs, gate, review, PR** ([REQ-V266-06]): the docstrings, README and `docs/guardrails.md`; every
   `orchestrator/*.py` at or under 400 lines with the long-line pins unchanged.

## Decisions

- **`base` and `head` stay readable on the run as properties** ([REQ-V266-02]). The object owns them (only `open`,
  `commit` and `resume.recover` write them), but 67 reads in 10 files, most for PR text, stay `self.base` and `self.head`.
  A `shortcut:` comment names the trigger: the first station that becomes its own object (v270 or #677) takes them from
  `self.ws`.
- **`sandbox` stays on the run too.** It is set once and never written, and 40 reads use it for platform and publish
  calls that are not the workspace's.
- **`reports`, `outbox`, `inputs` and `runs` stay on the run.** They are the run's I/O folders, not worktrees; #677 decides
  whether copy-out moves them.
- **`expect` is a parameter of `open`.** `prepare.setup` records a fixed list of six names and the spec station records
  the folder's listing. Merging them into one listing would let a stray entry at setup pass `verify` later.
- **`review_tree()` and `review_clean()` stay two calls.** A context manager that checks on exit would save one name but
  hide a tripwire in a `with` block's exit.
- **`operations.card_guarded` keeps its unbound call** on a `SimpleNamespace` with `base_wt`, `sandbox`, `base` and
  `journal`. Building a Workspace there would need a `work` folder it does not have.
- **Characterisation uses guards plus one unit file.** Guards prove a section bites on a removed branch; the unit file
  covers the halts no section reaches. No fixture or section assertion changes.

Questions, decided 2026-12-18 by the controller on the maintainer's delegation (#76): the default of each.

- **Q1. The spec station's setup message.** Today `prepare.setup` halts with `r.stderr.strip() or head` and the spec
  station with `r.stderr.strip()`. One `open()` uses the first. The texts differ only when git prints nothing on stderr,
  and no section asserts either. Default: the first.
- **Q2. Fixture edits.** #682 says "no fixture changes beyond imports". Three stand-in fixtures (o22's `tr.inv` and
  `tr.work`, `operations_test.py`'s `guard_check` stub, `review_test.py`'s `bad_cites` stub) set names that move to
  `ws`. Keeping them unchanged would need run properties for `inv`, `work`, `task_wt`, `kit` and `guarded`, which is the
  coupling this story removes. Default: they set a `ws` stand-in; no assertion changes.
- **Q3. `gatebox.export`'s signature after v265.** v265 task 4 changes `gatebox.export` and `gaterun.gate_container`.
  `export(n)` passes whatever v265 lands; step 3 is written against the merged code.

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Properties for `base` and `head` | 67 reads untouched; the diff stays reviewable | stations still read the shas off `self`; a reader must know they come from `ws` |
| Temporary `__getattr__` bridge (steps 2 to 4) | every step is a green commit; a partial revert works | for two commits a name resolves by magic; a missed write fails loudly (the bridge's `__setattr__` refuses it) |
| One `open()` for both runs | one setup to change for #677; the duplicate 13 lines go | the spec station's empty-stderr message may change (Q1) |
| Bodies kept, attribute names kept | small diff in `workspace.py`; guard lines there don't move | `self.inv` inside the class reads the same as the old mixin, so the move is visible only in callers |
| Interface of 14 methods | each one replaces code that wrote `inv`, `adm` or `head`, or a duplicate | not much smaller than today's 13; the gain is that writes have one owner, not fewer names |

## Tests

- New `orchestrator/tests/workspace_test.py`, run by o4: the characterisation cases of [REQ-V266-01], the `__mro__` and
  `head` setter cases of [REQ-V266-02], and the `ast` check of [REQ-V266-04].
- Guards on `verify` (o4e) and `commit`'s nested check (o7); the guards already on `route.py` (o22),
  `spec_station.py` (o31) and `dispatch.py` (o22) re-run where their lines change.
- Whole G6 at each step; G1 and G4 at the end.

## Rollout / rollback

Orchestrator: next run. No config key, no journal event, no state format changes. Rollback: revert the commits; each
step is green on its own, so reverting from the top down is safe at any step.

## Tasks

### Task 1
- **Touches:** new `orchestrator/tests/workspace_test.py`, `orchestrator/tests/sections/line.sh`,
  `orchestrator/workspace.py` (guard markers only)

### Task 2
- **Touches:** `orchestrator/workspace.py`, `orchestrator/task.py`, `orchestrator/spec_station.py`,
  `orchestrator/prepare.py`, `orchestrator/record.py`, `orchestrator/build.py`, `orchestrator/passlist.py`,
  `orchestrator/tests/workspace_test.py`

### Task 3
- **Touches:** `orchestrator/workspace.py`, `orchestrator/review.py`, `orchestrator/route.py`, `orchestrator/gaterun.py`,
  `orchestrator/prepare.py`, `orchestrator/publish.py`, `orchestrator/build.py`, `orchestrator/tests/workspace_test.py`

### Task 4
- **Touches:** `orchestrator/assemble.py`, `orchestrator/build.py`, `orchestrator/dispatch.py`, `orchestrator/escalate.py`,
  `orchestrator/gaterun.py`, `orchestrator/passlist.py`, `orchestrator/prepare.py`, `orchestrator/publish.py`,
  `orchestrator/record.py`, `orchestrator/review.py`, `orchestrator/route.py`, `orchestrator/spec_station.py`,
  `orchestrator/task.py`, `orchestrator/tests/sections/escalate.sh`, `orchestrator/tests/operations_test.py`,
  `orchestrator/tests/review_test.py`, `orchestrator/tests/workspace_test.py`

### Task 5
- **Touches:** `orchestrator/task.py` (docstring), `orchestrator/workspace.py` (docstring), `orchestrator/README.md`,
  `docs/guardrails.md`, `CHANGELOG.md`
