# Guardrails catalog

Every check and guardrail in specter on one page, grouped by layer. Before this page they were spread over the Gates
table, the autonomy template, the v090 design, the orchestrator README, the lessons ledger and the code.

## How to read this

Each layer has one table. The columns:

- **Guardrail**: the rule.
- **What it stops**: the failure it prevents, in one line.
- **Where**: the `path#symbol` that enforces it (a plain path when no one symbol does), or `platform` for a setting on the hosting side.
- **Proven by**: the case that turns red when the guardrail is removed. `G6 o14` is a section of
  `orchestrator/selftest.sh` (a letter after it is the `O16_CASE` or `O17_CASE` selector); `G3 13b` is a case id in
  `tests/sections/*.sh`; `guard o5` is a `# guard:` marker that `kit/scripts/guards.py` mutates in G6 to prove its case
  goes red; `live` is the hand-run check `tests/live/github/factory_limits.py` (report:
  [2026-12-01](evals/2026-12-01-factory-limits.md)). "not traced" means no case was found.
- **Status**: **tested** means a case goes red without it. **enforced** means code or the platform enforces it, but no
  gate case was found that proves it. **policy only** means prose and a human keep it.
- **Gap / shortcut**: the known limit. A `path#symbol` names the function, class or constant that holds its `shortcut:`
  comment. `spec_lint.py --cites` checks every one in G4 (this page is in `cite_docs`).

Run `python3 kit/scripts/guards.py --specs .specs --all --list` for the current guard markers.

## Threat summary

Specter treats everything an agent writes as hostile: its code, its report, its test output, the files it plants in a
worktree, and any text that reaches a prompt or a PR. Remote output is hostile too: `gh` responses, PR bodies, labels and
comments on the platform, and gate output produced by code the agent wrote. What specter trusts is short. It trusts the
base commit (the rules, the Gates table, the autonomy profile and the kit scripts read at the base sha, never from the
working tree or the PR), the run configuration (by default under `~/.specter-run/`, outside the repository, where a PR does not reach it), the maintainer's logins
listed in `platform.maintainers`, and the platform's own refusals once they have been checked live. Verdicts come from
kit scripts run as programs from a trusted worktree of the base, never from agent text. The orchestrator opens PRs; it
never approves or merges. A task PR reaches its story's integration branch only through the merge bar
(`kit/scripts/merge_bar.py`), a script and never an agent, which merges when provenance holds at the head; the driver
(`tests/live/factory/line.py`) or the session running the story calls it. Only the Maintainer merges the final story PR
into `main` (#343, #368).

**Host runtime.** Containment on the host detects a buggy or over-eager agent; it is no guarantee against a deliberate
adversary running as the same user. After every dispatch and gate run, and before every commit and trust check, `task`
compares the shared repository's config, hooks and `info/`, every ref, the sandbox tree, a sha256 manifest of the trusted
base worktree, both worktrees' HEAD and the task worktree's `.git` file with what it recorded at setup; any difference
escalates (`orchestrator/workspace.py#verify`). Its own git calls ignore hooks, fsmonitor, global and system git config,
start no background maintenance and use an explicit git dir per worktree. Host Gates rows are limited (layer 1) and an edit
to `.specs/spec-kit.json` passes only as a ratchet (layer 3). Knowingly left to the container runtime: a descendant that
calls `setsid`, network access and `git push` with keychain credentials, writes anywhere outside the sandbox and the run
dir, tampering with the journal and reports, object-store tampering, and interference with other same-user processes. The
gate run has a timeout (`timeout_s`), but the gates child honours the user's global and system git config, so a gate is
worker-influenced code that `verify` only checks afterwards.

## 1. Agent box and gate container

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| Each agent dispatch runs in a throwaway `docker run --rm` box: non-root uid, `--cap-drop ALL`, `no-new-privileges`, memory, CPU and pids limits, no docker socket, clean `HOME` | an agent reaching the host, the operator's files or the docker daemon | `orchestrator/core.py#box_cmd` | G6 o6 (docker prefix) | tested | |
| Boxes reach the network only through a per-run CONNECT-only relay: an `--internal` network with `inhibit_ipv4` and IPv6 off, `HTTPS_PROXY` to the relay, the allowlist `egress_allow` (default `api.anthropic.com`) on port 443 to global addresses only; the relay is checked before each dispatch, its refusals journaled, and it fails closed | a box leaking what it holds to any other host, or reaching the VM, the Mac or the docker daemon over the network | `orchestrator/egress.py`, `orchestrator/container/egress_relay.py`, `orchestrator/core.py#box_cmd` | G6 `egress`, G6 o6, live (`docs/evals/2026-12-03-box-egress.md`, 16 of 16 on 2026-12-03) | tested | the deny log is capped per run (#294) |
| Box mounts the run's folders: base read-only, task worktree read-write for builders, review inputs read-only, one fresh outbox; the orchestrator's own files are never mounted; and its own Maven cache volume | an agent editing the trusted base, its prompts or gate outputs | `orchestrator/dispatch.py#box` | G6 o6 (docker prefix), G6 o6b (pre-existing outbox) | tested | the Maven cache volume is shared and writable across runs (#132) |
| `runtime: container` needs `container_allowed` with a real date and an approver | the container runtime being switched on without a recorded OK | `orchestrator/core.py#load_config` | G6 o1 (bad `container_allowed`) | tested | |
| A host-mode runner with `Bash`, `bypassPermissions` or `--dangerously-skip-permissions` in any argument is refused | an agent with a shell on the host | `orchestrator/core.py#BOX_ONLY`, `orchestrator/core.py#load_config` | G6 o6 (host runner refused) | tested | host agents still read files outside their worktree (`orchestrator/README.md`, probe of 2026-11-29) |
| The report is read with `O_NOFOLLOW`, as a regular file of at most 1 MB, from an outbox that did not exist before | a symlinked or huge report reading or flooding host files | `orchestrator/stream.py#_open_regular`, `orchestrator/workspace.py#read_report` | G6 o6b (symlinked, oversize, existing outbox) | tested | |
| Deadline and kill: `timeout` inside the box, then `docker kill` and `docker container inspect` must say it is gone; host mode kills by process group | a stuck or orphaned agent holding a slot or running on | `orchestrator/core.py#_box_kill`, `orchestrator/core.py#run_role` | G6 o6b (lingering box, failing kill, SIGTERM), G6 o3 (hang, fork-and-hang) | tested | host mode: a descendant that calls `setsid` escapes (`orchestrator/core.py#run_role`); a signal between the fork and the pid store can orphan the agent or the gates (`orchestrator/core.py#run_role`, `orchestrator/gaterun.py#gates_host`) |
| Gates run in a second container: `--network none`, no `HOME`, no socket, the export the only writable mount, the project's own dependency cache (`gate_cache`: Maven and npm) mounted read-only and copied in, with `npm_config_offline`, `MAVEN_ARGS=--offline` and the JVM's `user.home` on the gate's HOME (any uid, `JAVA_TOOL_OPTIONS`), the base's `.sdkmanrc` JDK (`specter-jdk`) and `.nvmrc` Node (`specter-node`) read-only; `.sdkmanrc`, `.nvmrc` and every `mvnw` and `.mvn/` are guarded, so a JDK, Node or wrapper change is a by-hand change. Only `specter_run.py cache` writes the cache: the default branch's tip or a `--ref` the maintainer names, never a task run's commit, through the gate's own `docker run` with the network on, and the cache is stamped only after a proof run, for that repository's root commit (a fill refuses a volume stamped for another, a run halts on one), never from a shallow clone, and never while a container mounts it (a copy that fails anyway holds the run, no red); with `gate_docker` the proof and the gates have network, so the cache only speeds them up (the stamp says `"offline": false`). With `gate_docker` the gate keeps `--cap-drop ALL` and the host's uid but joins its own rootless Docker sidecar's network namespace: a hostile diff then reaches that run's daemon fully (any inner container, `--privileged` included, inside rootlesskit's user namespace), open outbound from the run's own bridge (the internet and whatever the VM routes: the Mac's loopback listeners through `host.lima.internal`, the VM's sshd on the bridge gateway; the Mac's LAN not measured), and the run's tree volume; never the VM's Docker socket | agent-written gate code reaching the network, the host or the next run's cache | `orchestrator/gatebox.py#argv`, `orchestrator/gatebox.py#sidecar`, `orchestrator/toolchain.py#prep`, `orchestrator/depcache.py#fill` | G6 o7 (export, container row, `gate_runtime_test.py`, `depcache_test.py`, `fill_reach_test.py`) | tested | the fill runs the trusted commit's rows with open outbound and a writable cache (`orchestrator/depcache.py#fill`); with `gate_docker`, open outbound (the Mac's loopback included), per-run image pulls, an empty build cache per run (`orchestrator/gatebox.py#sidecar`) and an uncapped sidecar disk |
| The gates see an export of the head's tracked files only, after `git clean -ffdx`; a nested `.git`, a symlink or a gitlink halts the task | a planted repo config, filter or link running on the host or escaping the worktree | `orchestrator/workspace.py#nested_repos`, `orchestrator/build.py#trust_check`; `orchestrator/gatebox.py#export` | G6 o7 (nested repo, link, commit-link, unreadable dir) | tested | |
| A green gate run must end in exactly one `### Gates` block; output is capped at 10 MB; an export past 4 GB halts | a gate faking a green block or filling the host | `orchestrator/gaterun.py#gates`, `orchestrator/gatebox.py#OUT_MAX`, `orchestrator/gatebox.py#EXPORT_MAX` | G6 o7 (second Gates block) | tested | the output cap applies in container mode only; size is checked after the run (`orchestrator/gatebox.py#EXPORT_MAX`) |
| Host-mode Gates rows may only be `sh`, `bash` or `python3` on a guarded script, or `mkdir -p`; anything else is refused before the first dispatch | a worker-edited build file running on the host | `orchestrator/gatebox.py#refusal` | G6 o7 (host row refused, allowlisted rows pass) | tested | a guarded script that calls a build tool still runs worker files (`orchestrator/gatebox.py#refusal`) |
| Host-mode containment check after every dispatch: repo config, hooks, refs, the sandbox tree and a sha256 manifest of the base worktree must match setup | an agent writing outside its worktree or tampering with the trusted copy | `orchestrator/workspace.py#verify` | G6 o4e (escape, tag, sandbox write, base write, gate tamper) | tested | detects a buggy agent, not a same-uid adversary (`orchestrator/workspace.py#verify`) |
| The orchestrator's own git runs with hooks, fsmonitor, global and system config off, no submodule recursion, no maintenance | a planted hook or filter running inside the trusted process | `orchestrator/core.py#SAFE`, `orchestrator/core.py#NOCONF` | G6 o4 (sandbox hook), G6 o4e (fsmonitor, global filter) | tested | |
| Only the gates child inherits `DOCKER_HOST`, `DOCKER_CONTEXT` and `DOCKER_CONFIG`; agents and the tier and ready children do not | agents reaching the docker daemon | `orchestrator/core.py#GATES_ENV_EXTRA` | G6 o4d (agent and tier children see no `DOCKER_*`) | tested | hygiene, not isolation, in host mode (`orchestrator/core.py#GATES_ENV_EXTRA`) |
| The box never mounts the project's gate cache (`gate_cache`), only its own `specter-box-m2` | an agent planting a jar that the trusted gates later run | `orchestrator/core.py#box_cmd` | G6 o6 | tested | the box cache is shared and writable across runs (`orchestrator/README.md`, #132) |
| Run limits: `max_dispatches` 1 to 7, `timeout_s` 60 to 14400 | a runaway task spending tokens or time | `orchestrator/core.py#load_config` | G6 o1 (bad `timeout_s`, `max_dispatches`) | tested | |
| `tests/gates.sh --docker` copies tracked and unignored files into a `python:3.12` container with the source read-only and `--memory 2g` | host scanners and a stray `__pycache__` skewing gate runs | `tests/gates.sh` | not traced | enforced | image tag not pinned by digest (`tests/gates.sh`) |

## 2. Gates G1 to G6

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| G1: every shell file parses (`sh -n`), then `hygiene.py` | a syntax error or a size regression landing | `tests/gates.sh` (G1) | G3 34b | tested | |
| G2: the acme-shop example specs lint and their citations resolve; zero citations fails | a broken example or a citation check that counts nothing | `tests/gates.sh` (G2) | not traced | enforced | |
| G3: the selftest; a set `SELFTEST_ONLY` prints `G3 PARTIAL` and exits 1 | a partial run reported as green | `tests/gates.sh`, `tests/selftest.sh` | not traced | enforced | |
| G4: specter's own specs, citations, README checks, the AGENTS.md gate rows and the company-structure check (`tests/org_check.py`); a release must refresh `docs/overview/` | stale specs, README or overview shipping | `tests/gates.sh` (G4), `tests/readme_check.py`, `tests/agents_gates.py`, `tests/org_check.py` | G3 34c (covers the AGENTS.md rows only), G3 37 (org check) | tested | |
| G5: the acme-shop build in a container; must run when the diff touches `examples/acme-shop/` outside `.specs/` | a broken example build | `tests/acme-build.sh` | not traced | policy only | `gates.sh` does not run it; a human decides when it applies |
| G6: the orchestrator selftest and, beside it, `guards.py` on every guard whose line changed (all of them when there is no merge base) | an orchestrator regression, a guard that no longer bites | `tests/gates.sh` (G6) | G3 34d | tested | |
| `gates.py` runs only the Gates table's commands, stdin closed, stops at the first failure, reports `tree changed during gates` and the commit taken after the run; a placeholder or a row without one code span exits 2 | a gate that edits the tree, a guessed command, a hanging prompt | `kit/scripts/gates.py#main` | G3 section 11 (`gates:` cases) | tested | no timeout (`kit/scripts/gates.py#execute`); untracked file content not compared (`kit/scripts/gates.py#tree`) |
| Pre-push hook: every pushed sha must be `HEAD`, the tree clean, no assume-unchanged or skip-worktree files; it unsets `SELFTEST_ONLY`, `ORCH_SELFTEST_ONLY`, `BASE_VERSION` and `GUARDS` | pushing code the gates did not test | `.githooks/pre-push` | not traced | enforced | local only: `--no-verify` or `SPECTER_SKIP_GATES=1` skips it; not a platform required check (specter's own Guardrails row stays undeclared) |
| The session that dispatched a builder re-runs the gates at the PR head after the builder returns (the maintainer's session rule); in a factory run Gates & tools runs them | trusting a builder's own gate claim | `docs/retro/ledger.md` working rule 6, `kit/roles/gates-and-tools.md` | none | policy only | |

## 3. Trust check and trust paths

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| Guarded paths (the profile, the installed kit, Knowledge targets, agent files, `.gitattributes`, `.gitmodules`) always take the last Tiers row; `--check` fails a guarded path listed in a higher tier | an agent loosening the rules it runs under | `kit/scripts/tiers.py#GUARDED`, `kit/scripts/tiers.py#guarded_globs` | G3 13b | tested | the skills-folder list is kept by hand (`kit/scripts/tiers.py#GUARDED`) |
| Ratchet-aware exception: an edit to `.specs/spec-kit.json` passes the trust check only if it changes the three ratcheted hygiene keys alone (`pins`, `long_lines`, `functions`) and every change tightens: a pin lowered, removed when its file is gone or under a `budgets` glob, or added for a file new in the git tree and under no `budgets` glob; a `long_lines` count lowered or removed; a `functions` entry removed. Anything else, a raised or added limit, a pin removed for a present, unbudgeted file, a pin removed and another added, or unparsable JSON, still halts | a worker raising its own size budget or editing other trust settings | `orchestrator/ratchet.py#check`, `orchestrator/build.py#trust_check` | G6 o20 (lowered, newfile, raised, other, malformed) | tested | `budgets` and every other key still halt |
| Paths are compared NFKC and case-folded, as APFS and NTFS open them | a guarded file renamed to a lookalike spelling | `kit/scripts/tiers.py#hit` | G3 13b (folding filesystem names) | tested | |
| The profile and Tiers table are read at the base, never the working tree | a branch relabelling itself by editing the table | `kit/scripts/tiers.py#profile_at` | G3 13b (branch rewrites the table), G3 13e B2 | tested | |
| Orchestrator trust check: the base's `tiers.py` guarded globs plus `GUARD_EXTRA` (the orchestrator, `requirements.md`, `tasks.md`, gate scripts, `mvnw`, `.mvn/`), the entry script of each Gates row at base (`tests/gates.sh` on specter; not the tests it runs; only a segment whose first word is `sh`, `bash` or `python3` then the script, or `./<script>`: `sh -e x`, `env X=1 sh x` and `timeout N sh x` are not parsed; host mode's row check still wants the script guarded on purpose) and, when `.specs/kit` is a link, its target (`kit/*` on specter; a link outside the base halts), run in an isolated child; a hit is a tripwire and no PR. In the container runtime a held path (`HELD`: the gate scripts under `scripts/`, `mvnw`, `.mvn/`, `.sdkmanrc`, `.nvmrc`) that the task names in its Touches or its own `tasks.md` line passes, unless a hard rule above also guards it or a word of a base Gates row ends in its file name or one of its folders (any form, `run-parts scripts/gates.d` too: `timeout`, `env`, `cd -P api && ./mvnw`, `"$PWD/x"`, a loop over `scripts/test-*.sh`, any letter case); the run then ends on a draft task PR that keeps its ready text and waits for the maintainer (`maintainer-review`, v450) | a worker diff that edits a trust-layer file, or the harness or kit that judges it | `orchestrator/build.py#trust_check`, `orchestrator/workspace.py#guarded`, `orchestrator/workspace.py#GUARD_EXTRA`, `orchestrator/workspace.py#held`, `orchestrator/publish.py#hold`, `orchestrator/gatebox.py#entry_scripts`, `orchestrator/gatebox.py#row_names` | G6 o4e (trust, orchwrite, reqwrite, taskswrite, rename), G6 o7 (trust halt before the gates; a named held path gated, pushed and held, an unnamed one, a row's script or host runtime halting; `held_test.py`), G6 o16 case h (the platform draft, labelled), G6 `gates_test.py` SelfHostTest (link target, repoint, outside and base links) and GateHarnessTest (entry scripts), G6 `operations_seat_test.py` LinkedKitCardTest (a `kit/` card) | tested | the orchestrator keeps its own list beside `tiers.py` (design.md step 4); a task that edits its own spec always escalates (`orchestrator/workspace.py#GUARD_EXTRA`); a held edit gates with the task's own copy, so it can fake its own green in the gate container, and the maintainer's review of the held PR is the check (`orchestrator/publish.py#hold`; the reason names the paths and says so); `.mvn/wrapper.properties` picks the Maven the wrapper downloads, so a held edit there changes the build tool the gate runs; a script a row runs only through another script (a helper the gate script sources, a `guards` command in `spec-kit.json`) is no row word, so a task that names it can change it |
| Every kit script (tiers, sort_diff, ready) runs from the base worktree as an isolated child | a PR shipping a patched verdict script | `orchestrator/workspace.py#kit` | not traced | enforced | |
| Preconditions: the spec at the tip has `Status: In progress`, no open DECISION, and `spec_lint.py` passes for it | running an unapproved spec | `orchestrator/core.py#preconditions` | G6 o2 | tested | Status and task lines read by the kit's parsers (`orchestrator/core.py#task_items`), a line the kit does not read as a plain number is no task |
| Prompts carry the spec and briefs at the base, the templates, and the run's own gate output, diff and agent reports; no issue body or PR comment reaches a prompt | prompt injection through tracker text | `orchestrator/dispatch.py#dispatch_once` | not traced | enforced | |
| The run configuration lives by default under `~/.specter-run/`, outside every repository | a PR changing the limits it runs under | `orchestrator/core.py#STATE` (a default; `--config` can point elsewhere) | not traced | policy only | |

## 4. Merge gate: `ready.py` and `provenance.py`

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| The `### Gates` block must match the base's Gates table row for row, every row `pass`, commit equal to the head and not dirty; a PR that changes the table goes to a human | a PR that edits or skips gates and claims green | `kit/scripts/ready.py#check_gates` | G3 11b (a PR that edits the table) | tested | equal commands do not mean equal scripts (`kit/scripts/ready.py#main`) |
| Review block: two model ids, `rules:` a prefix of the base, `rounds:` at most 2, one verdict table; an open blocker is not ready; a verdict row hidden outside the table is not ready | merging past an open blocker or a forged table | `kit/scripts/ready.py#check_review` | G3 11c (incl. #211 rows outside the table), G3 13e A6 | tested | rounds are declared, not counted; some table shapes are missed (`kit/scripts/ready.py#check_review`) |
| A shared model family is a warning, and reports Human `none` as `spot` | one model family marking its own homework as trivial | `kit/scripts/ready.py#family` | G3 11c, G3 13c2 | tested | fixed vendor lists (`kit/scripts/ready.py#family`); the factory is Claude only (#252) |
| A reviewer below the label's tier is a warning in `ready.py` | an under-tier review passing | `kit/scripts/ready.py#check_review` | G3 11e | tested | warning only (`kit/scripts/ready.py#check_review`); the orchestrator halts instead (layer 11) |
| Verification lines need a REQ defined at the head and a path that is a regular file there (no `..`, absolute path or symlink) | citing evidence that does not exist | `kit/scripts/ready.py#check_verification` | G3 11d | tested | `req_id_pattern` comes from the working tree (`kit/scripts/ready.py#main`) |
| PR text is parsed, never run; HTML comments and fenced code count for nothing | a PR body executing code or hiding rows | `kit/scripts/ready.py#visible` | G3 11b (a gate-looking command stays inert), G3 11e (commented and fenced Gates blocks), G3 ready.sh (#232 fences) | tested | |
| `--auto-merge` exits 0 only for `ready`, Human `none` and no warning; a `Human-Findings:` line in the PR text or a range commit bars it | an agent PR reaching auto-merge with a caveat | `kit/scripts/ready.py#main` | G3 13e B1, G3 13e t14 | tested | |
| `provenance.py`: the gates hold at the head, and the reviewed sha is the head or every commit after it is a clean merge of the base | a fix pushed after the review, an ungated merge of the base | `kit/scripts/provenance.py#check` | G3 33 | tested | the SHAs are self-reported in the PR body (`kit/scripts/provenance.py`) |
| Merge, at either level (task PR into the integration branch, final PR into `main`), only after `provenance.py` passes, with `gh pr merge --match-head-commit <sha>` | a push between the check and the merge | `docs/retro/ledger.md` working rule 6 | none | policy only | |
| The shipped auto-merge workflow: actions pinned by sha, same-repo head and trusted author only, never a head ending in `/integration` (a final story PR), no `GITHUB_TOKEN`, approve and merge bound to the checked sha, approvals dismissed on a failed re-check | a fork PR, a moved head or a final story PR being auto-merged | `kit/templates/github/specter-auto-merge.yml` | G3 14b (text checks) | tested | text only: no live platform run |

## 5. Tiers and autonomy

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| `tiers.py --check`: unique tiers, a glob per row, Human never decreasing, last row `required`, no placeholder | a profile that grants more than it says | `kit/scripts/tiers.py#parse_tiers` | G3 13b | tested | |
| Human `none` only on the lowest row, with every Guardrails row declared, the tier `eligible` and the base at the `merged_ref` tip; otherwise `spot` | no-human merges before the evidence is in | `kit/scripts/tiers.py#label`, `kit/scripts/tiers.py#earned` | G3 13c, G3 13c2, G3 13e | tested | |
| A `none` change over the size cap, touching a Git LFS pointer, a filtered path, or editing a test other than by adding lines is `spot` | a large or test-weakening change merging without a human | `kit/scripts/tiers.py#small` | G3 13c2 (t23, t31, t70b to t70d) | tested | whole patch held in memory; git below 2.40 fails closed (`kit/scripts/tiers.py#small`); an added skip marker passes, the reviewer's `complexity:` is the backstop |
| Evidence counts merged, reverted, escaped and human-caught per tier from history, prints a `demote:` line on a breach, and edits nothing | a tier keeping `none` after it starts breaking things | `kit/scripts/tiers.py#evidence` | G3 13c evidence, G3 13c demote | tested | a recently dated commit deep in history widens the window (`kit/scripts/tiers.py#evidence`) |
| Guardrails rows count as declared only with a named enforcer and a past date | a placeholder row unlocking `none` | `kit/scripts/tiers.py#parse_guardrails` | G3 13c, G3 14b | tested | specter records the declaration and probes nothing |
| Specter's own profile: `trust` tier (kit scripts, tests, AGENTS.md, steering) needs a deep reviewer and a human on the final story PR (trust-layer sign-off is decision A, #343); no tier is `none` | a trust-layer change merging on a light review | `.specs/steering/autonomy.md` | none | policy only | branch protection on main is not set, and that row stays undeclared |
| Human `none` stays off for factory PRs until an eval justifies it | the factory merging without a human | design.md decision 13 (O5) | none | policy only | |
| Fix-round cap: Builder, Builder, deep fix round, then escalation (the ladder of #343 is #369); one counter for gate and review failures | an agent looping on its own failure | `orchestrator/dispatch.py#ROUNDS`, `orchestrator/task.py#to_green` | G6 o4 (red after Builder, Builder, Planner) | tested | the kit's cap is fixed at 2 (`kit/docs/review-loop.md`) |

## 6. Secrets

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| The platform token is minted per run by `token_cmd`: the App key read from the keychain, signed with `openssl`, the auth header passed to `curl` on stdin; no key file | a long-lived key or token on disk or on argv | `orchestrator/app-token.sh`, `orchestrator/platform_gh.py#token` | G6 o13 (app-token.sh greps) | tested | |
| A failing `token_cmd` reports its exit code and line count, never its output | a token printed in an error | `orchestrator/platform_gh.py#token` | G6 o13 (failing, empty, two-line token command) | tested | |
| The token stays in memory and reaches a `gh` or `git` child only through that child's env: `ENV_ALLOW`, `GH_TOKEN`, an empty `GH_CONFIG_DIR`, `GIT_TERMINAL_PROMPT=0`; re-minted after 50 minutes | the token in `os.environ`, a file, the journal, or `gh` falling back to the operator's login | `orchestrator/platform_gh.py#_env` | G6 o13 (token only in gh's env, not under `~/.specter-run`) | tested | |
| A runner whose `env_pass` names `GH_TOKEN`, `GITHUB_TOKEN` or their enterprise forms is refused | the platform token entering a box | `orchestrator/platform_gh.py#TOKEN_VARS`, `orchestrator/platform_gh.py#parse` | G6 o13 (env_pass refused) | tested | |
| The box's model token comes from the keychain into the shell and is passed as `-e NAME`, never its value | the box token on argv, in the config or the journal | `orchestrator/core.py#BOX_TOKEN` | G6 o6 (token value in the journal), sweep | tested | the token lives in the box's env; the box can reach only the allowlisted API |
| Child envs are built from an allow-list, never `os.environ` or a copy; a subprocess call with no `env=` needs a reason | a secret inherited by every child | `orchestrator/srclint.py` rule 2 | G6 lint | tested | |
| Pushed-diff tripwire: every pushed commit's patch (`--text --no-ext-diff --no-textconv`) is scanned for the box token, the platform token, any `env_pass` value, token and private-key shapes and `$HOME`; a hit pushes nothing | a secret leaving in the pushed history, even one a later round removed | `orchestrator/publish.py#tripwire`, `orchestrator/scan.py#leak` | guard o14, G6 o14 (each leak, undo case) | tested | exact values and a few shapes, so an encoded or split secret passes (`orchestrator/scan.py#leak`) |
| Token shapes in posted text read withheld | a token in a PR, issue or comment body | `orchestrator/scan.py#SECRET`, `orchestrator/scan.py#pr_text` | G6 o15 (advisory with a token shape) | tested | a few well-known shapes, no entropy check (`orchestrator/scan.py#SECRET`) |
| Closing secret sweep: no fake secret in any child argv, run stdout, stderr or journal; the recorder is proved on a planted value first | a secret leaking through a path no case looked at | `orchestrator/selftest.sh` (sweep), `orchestrator/fakes/rec` | G6 sweep | tested | G6 has no real box to sweep (`docs/retro/lessons.md`) |

## 7. Platform

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| The App's token lists exactly one installation repository, the factory sandbox | the bot writing to any other repository | platform (App installation) | live | enforced | |
| The bot cannot push to `main`, merge into `main` (before or after approval), use the merges API or write `main` through the Contents API | the bot landing code | platform (ruleset O9, admin-only bypass) | live | enforced | |
| The bot cannot push a branch outside `orch/**` | the bot writing anywhere but its own branches | platform (branch ruleset) | live | enforced | |
| The bot cannot push a tag | a forged release | platform (tag ruleset O10) | live | enforced | |
| The bot cannot approve its own PR or change repository settings | self-approval, loosening the rules | platform (App permissions) | live | enforced | the bot can approve a PR another login opened (live, recorded); outside the sandbox the review rule needs "require approval of the most recent reviewable push" |
| Actions are disabled on the sandbox | an `orch/*` PR carrying a workflow that runs with a repository token | platform (repository setting) | disabled by hand after the live run (which recorded it enabled); not re-checked | enforced | no script re-checks it |
| The orchestrator pushes one `refs/heads/orch/...` refspec: no force, no tags, hooks off, from its own bare clone to the explicit URL | `refs/replace/` or tag pushes, which the platform accepts | `orchestrator/platform_gh.py#push` | G6 o14 (git argv: token, force, tags) | tested | `refs/replace/` is a code-only control (live: accepted) |
| `api()` pins `repos/<repo>/` and opens only GET, POST and PATCH on issue lists, issue comments and the label list, GET alone on item events; no DELETE, PUT or PATCH of an issue | a method or route held in a variable escaping the source grep | `orchestrator/platform_gh.py#api` | guard o16a, G6 o16 a, G6 o17t k | tested | |
| Source grep: no approve, merge, close, branch delete or `specter:escalated` removal in `orchestrator/`, in string or list form; each form is proved on a scratch file first | a platform call that merges or releases | `orchestrator/selftest.sh` (o13 `RE`) | G6 o13 | tested | the grep stays: the merge bar lives in the kit (`kit/scripts/merge_bar.py`, #335), not in `orchestrator/` |
| Writes are the default and check the STOP file and the `specter:stop` label first, journaled before and after; only named read helpers pass `write=False` | an unguarded or unjournaled write | `orchestrator/platform_gh.py#_go`; `orchestrator/srclint.py` rule 3 | guard o13, G6 lint | tested | |
| Every `gh` call names `--repo` or, for `gh api`, pins `repos/<repo>/`, and runs from an empty directory | a checkout's config picking the target repository | `orchestrator/platform_gh.py#gh` | G6 o13 (gh records) | tested | |
| Find, then create: list endpoints (never search), keyed on the bot author and the marker; no write is retried in a run | a duplicate PR, issue or comment | `orchestrator/platform_gh.py#_find`, `orchestrator/platform_gh.py#_list` | G6 o14 (rerun), G6 o16 b, c | tested | |
| The local remote must be absent or marked as specter's, never a sandbox remote, and no `insteadOf` rewrite may exist | a push landing in someone else's repository | `orchestrator/workspace.py#check_remote` | G6 o5e (coll, ins, pushu, urlc, urlf) | tested | any rewrite halts (`orchestrator/workspace.py#check_remote`) |
| Platform mode requires `runtime: container`, a sandbox at the tip of the story's integration branch (the remote's `main` for its first task), and the three `specter:` labels | host-mode agents near the platform, a stale base | `orchestrator/platform_gh.py#start`, `orchestrator/platform_gh.py#missing_labels`; `orchestrator/prepare.py#precheck` | G6 o13 (host runtime), G6 o14 (base behind), G6 o15 (missing label), G6 o24 | tested | the default branch is fixed as `main` (`orchestrator/prepare.py#precheck`) |
| The live check itself runs offline against a fake `gh` and a bare repo | the live script silently passing a non-refusal | `tests/live_limits.sh` | G6 o12 | tested | |

## 8. Posted text

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| Every posted body goes through `pr_text`: a line `scan_text.py` flags (no allow-list), a token shape or a hidden link-reference line reads `(agent-directed text withheld)`; control and invisible characters read `?` | agent text instructing the bots and humans that read a PR | `orchestrator/scan.py#pr_text`, `kit/scripts/scan_text.py` | G6 o5e (inj), G6 o15 (flagged advisory), G3 29 | tested | a tripwire, not a classifier (`kit/scripts/scan_text.py`) |
| The marker is appended after the screen and built from the feature, task, run id and sha only | a forged marker, or the screen eating the marker | `orchestrator/publish.py#open_pr` (PR body); `orchestrator/platform_gh.py#_body` (comments, issues) | G6 o14 (body marker) | tested | |
| `$HOME` reads `~` in every posted body | the operator's machine named in public | `orchestrator/scan.py#tilde` | G6 o14, G6 o15 | tested | |
| Bodies are cut under 65,000 characters, at a line end | a rejected post, a half line | `orchestrator/record.py#body` (its `BODY_MAX`) | G6 o15 (over-long body), G6 o16 g | tested | |
| The plan issue's body is never edited; only the bot's marked comment is | the bot rewriting the maintainer's plan | `orchestrator/platform_gh.py#api` | G6 o15 (no call edits the plan issue) | tested | |
| Escalation text: agent and gate text fenced, control characters stripped, capped; the Paths section stays local | terminal escapes or local paths reaching the issue | `orchestrator/escalation.py#clean`, `orchestrator/escalation.py#post_text` | G6 o4d (control character, fence line), G6 o17e f (no Paths) | tested | |
| Reviewer inputs: each flagged line of the builder's report is masked; past 5 the whole report is withheld | the builder steering the reviewer | `orchestrator/review.py#screened` | G6 o11 (masked, withheld) | tested | an instruction no phrase matches still reaches the reviewer |
| A scanner that does not load withholds the report and escalates | a broken scanner passing everything | `orchestrator/record.py#NOSCAN` | G6 o11 (missing scanner) | tested | |
| A task run's advisories stay in its PR's Review table and the story files one follow-up issue at close, so the PR body `ready.py` checked never changes | a body edit after the readiness check | `orchestrator/follow_up.py#Inspection` | G6 o15 (`orchestrator/tests/inspection_test.py`) | tested | |
| The orchestrator reads back labels, PR and event metadata, and only its own marked comments, by bot author | another login's comment steering the run | `orchestrator/platform_gh.py#_find`; `orchestrator/resume.py#ours` | G6 o16 b | tested | |

## 9. Resume and human release

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| Before any dispatch the task is reconciled against the Slice 2 table, rows 1 to 15, and a last row that escalates anything else with no write | a rerun redoing or duplicating work | `orchestrator/resume.py#decide` | G6 o17 to o17t, cases a to q | tested | |
| A close or branch delete clears a task only when the newest such event is by a login in `platform.maintainers` that is not the bot; a missing actor escalates | the bot or a stranger releasing an escalated task | `orchestrator/resume.py#human`, `orchestrator/resume.py#closed_gone` | guard o17e e (the two actor markers, `orchestrator/resume.py#human`) | tested | |
| Every page of an item's events is read, and the newest event wins | an old event on page one deciding | `orchestrator/platform_gh.py#events` | guard o17e e | tested | |
| A removed `specter:escalated` label clears a run only when a maintainer removed it from that run's own item | an earlier run's cleared item releasing a later one | `orchestrator/resume.py#quiet_rows` | G6 o17e g, l | tested | |
| An escalated item, open or closed, holds the task; no code removes the label | an agent retrying past the cap | `orchestrator/resume.py#escalation_row`; o13 source grep | G6 o17e h, G6 o13 | tested | |
| A recorded PID counts as alive only with the same start time | a reused PID reading as a live run | `orchestrator/resume.py#proc_start` | G6 o17 d | tested | |
| A run interrupted before its push (killed, no end line in its journal) starts fresh only when its recorded start time and a `ps` that answers prove the process gone and no task branch, PR or journaled push exists (row 12a, one `reset` line); without either it escalates; a run that ended on STOP goes to row 15 | a half-done run continuing on unknown state | `orchestrator/resume.py#quiet_rows` | G6 o17 d | tested | |
| A ticked prerequisite counts only once its `orch/` PR is merged | a task running on a base that lacks its prerequisite | `orchestrator/resume.py#unmerged` | G6 o17j j | tested | |
| A refused push's local branch is reused, but never forced over a branch the remote holds | overwriting a remote branch | `orchestrator/publish.py#push_platform` | guard o17j q | tested | |
| STOP wins and exits 3: the file is checked before every dispatch and platform write, the `specter:stop` label at the start and before every platform write (mid-task it acts only at the push); a broad `except` re-raises it | a stop swallowed into an escalation | `orchestrator/core.py#stop_requested`, `orchestrator/platform_gh.py#check`; `orchestrator/srclint.py` rule 1 | G6 o4e (STOP), G6 o16 d, e, G6 lint | tested | removing the stop label is not actor-checked (`orchestrator/platform_gh.py#stopped`) |
| One invocation per task at a time | two runs racing on one task | `orchestrator/task.py#run_task` takes an exclusive lock per sandbox and, with a platform, per task before resume (`orchestrator/workspace.py#lock`); `orchestrator/resume.py#quiet_rows` row 11 exits 0 on a live recorded PID | G6 o17t u (held locks, a lock freed by kill -9), G6 o17 d (the alive case) | tested | the locks live under one machine's state folder: runs of one task on two machines are not stopped |

## 10. Code-quality checks

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| srclint 1: a broad `except` re-raises `Halt` and `Stop` first, or says why | a STOP or an escalation swallowed (#249) | `orchestrator/srclint.py` | G6 lint | tested | |
| srclint 2: no child env from `os.environ`; a subprocess call with no `env=` needs a reason | a token inherited by a child (#241) | `orchestrator/srclint.py` | G6 lint | tested | a name counts as a copy anywhere in the file (`orchestrator/srclint.py#check`) |
| srclint 3: `write=False` only inside `platform_gh.py`'s read helpers | a write skipping the STOP check and journal (#241) | `orchestrator/srclint.py#READS` | G6 lint | tested | a new read helper is added by hand, in review |
| Guard mutations: each marked protection is removed in a scratch copy and its case must go red; a case red with nothing removed fails | a test that passes with the protection gone | `kit/scripts/guards.py` | G3 34d | tested | changing a case's test alone does not select its guard (`kit/scripts/guards.py#main`); the baseline has no timeout (`kit/scripts/guards.py#run`); a marker on a continued line breaks (`kit/scripts/guards.py#mutate`) |
| Hygiene ratchets: file budgets with exact pins, an 80-line function budget whose exceptions carry a `shortcut:` comment, long-line counts, the `VAR=x func` lint | files and functions growing until agents copy the mess | `kit/scripts/hygiene.py` | G3 34 | tested | the functions over budget are listed in `hygiene.functions` of `.specs/spec-kit.json`, each with its `shortcut:` comment (#191, #203) |
| Every `Halt(1)` in `orchestrator/` names a kind that `escalation.py` maps to a category and action | an escalation with no next step | `orchestrator/escalation.py#KINDS` | G6 o9 | tested | |
| Seeded property tests | edge cases the example cases miss | `tests/prop.py` | G6 o12, G3 35 | tested | |
| `spec_lint.py`: tasks, decisions, review rounds, the autonomy profile, citations | specs drifting from the code they cite | `kit/scripts/spec_lint.py` | G3 11, G3 13a, G3 citations.sh | tested | git below 2.31 ignores `GIT_CONFIG_COUNT` (`kit/scripts/spec_lint.py`) |
| Spec-sync pre-commit hook in installed projects | code committed without its spec change | `kit/hooks/pre-commit`, `kit/scripts/spec_sync_check.py` | not traced | enforced | local hook, `--no-verify` skips it |

## 11. Review process

| Guardrail | What it stops | Where | Proven by | Status | Gap / shortcut |
|---|---|---|---|---|---|
| The reviewer model id must differ from the builder's; it runs in a fresh process, in a detached worktree of the head, with the rules read at the base | a builder reviewing its own work | `orchestrator/core.py#load_config`; `orchestrator/review.py#review` | G6 o1 (same model refused), G6 o5 | tested | same family allowed (#252) |
| The review's model must reach the label's tier: `runners.inspector` when it does, else the inspector's command on `runners.planner.model` when that is deep and not the builder's; else the run halts as `decision` before the review | a light review of a critical change | `orchestrator/review.py#tier`, `orchestrator/review.py#pick_runner` | guard o5 | tested | the tier comes from the model id's family (`orchestrator/dispatch.py#FAMILY_TIER`) |
| The reviewer's worktree must be clean after it exits | a reviewer quietly fixing code | `orchestrator/review.py#review` | G6 o5b (redit), G6 o5d (pyc) | tested | |
| A decorated or malformed verdict row fails closed; a review with no verdict table gets one reformat dispatch, and a second malformed table or a reformat with fewer complete blockers halts `review-shape` | a reformat turning a blocked review clean | `orchestrator/review.py#parse_review`, `orchestrator/review.py#verdict`, `orchestrator/review.py#complete_blockers` | G6 o5e (#209), G6 o5c (shape), `orchestrator/tests/review_test.py` | tested | a blocker missing Location, Evidence, Trigger or Consequence is an advisory with a journal warning, as `kit/scripts/ready.py` reads it (D8) |
| Containment and trust-layer fixes are built on the deep tier from the first round | patching instances instead of the class | `docs/retro/ledger.md` working rule 3 | none | policy only | |
| A fresh review at the head, the gates re-run, and provenance before any merge; a fix wave gets its own review | merging a head nobody reviewed | `docs/retro/ledger.md` working rule 6 | `provenance.py` checks the claim (layer 4) | policy only | |
| Builder security checklist (#136), nine items, in every builder brief | the secret, credential, actor, refusal and catch-all traps reviews kept finding | issue #136 | items 1, 2, 3, 5, 7, 8 have scripted checks (layers 6, 7, 10) | policy only | items 4 (actor checks), 6 (refusal by reason text) and 9 (catch-all row) are not scriptable (`docs/retro/lessons.md`) |
| Every review finding gets a lessons row and the strongest check that fits: script, then checklist line, then the row | a lesson living only in a chat | `docs/retro/lessons.md` | none | policy only | |
| Sprints end in a retro; working rules come from it, and a rule that repeats becomes a check | the same pain recurring | `docs/retro/ledger.md` | none | policy only | |

## Known gaps

These are open on purpose. Each has a `shortcut:` comment or an issue; most name a trigger, and rows without one say so.

| Gap | Where it is recorded | Upgrade trigger |
|---|---|---|
| The box Maven cache is shared and writable across runs | `orchestrator/README.md`, #132 | re-seed per run when it matters; the gates' cache is never exposed |
| One model family: the factory is Claude only, so `ready.py` warns on every factory PR and Human `none` stays off for them | design.md decision 13, `kit/scripts/ready.py#family`, #252 | a second vendor or an eval that justifies a rule change |
| A task escalated in two runs gets two escalation items: the key holds the run id (#256, folded into #504) | `orchestrator/escalate.py#publish` | when R2 runs show it again (#256's verdict: noise for a human, not a safety issue) |
| Removing `specter:stop` is not actor-checked | `orchestrator/platform_gh.py#stopped` | when a scheduled run exists (O6) |
| No bound on how often one task restarts on row 12a: each run killed before its push starts the task fresh | `orchestrator/resume.py#quiet_rows` | when a task is killed twice in a row |
| The bot can approve a PR another login opened; only O9 keeps that harmless on the sandbox | `docs/evals/2026-12-01-factory-limits.md` | outside the sandbox: "require approval of the most recent reviewable push" and/or code owners without the bot |
| `refs/replace/` pushes are accepted by the platform; only the orchestrator's single refspec stops them | design.md O10 | none named |
| The secret scan matches exact values and a few token shapes; an encoded or split secret passes | `orchestrator/scan.py#SECRET`, `orchestrator/scan.py#leak` | a real secret scanner before R3 |
| `scan_text.py` is a tripwire: synonyms, homoglyphs and split text pass | `kit/scripts/scan_text.py` | extend the phrase list when a new phrasing shows up; the container is the boundary |
| `provenance.py` trusts the SHAs the PR body reports | `kit/scripts/provenance.py` | slice 2 takes the reviewed sha from a platform review's `commit_id` |
| `ready.py`: equal Gates commands do not mean equal scripts, `req_id_pattern` comes from the working tree, an under-tier reviewer is only a warning, rounds are declared | `kit/scripts/ready.py#main`, `kit/scripts/ready.py#check_review` | as each comment says |
| `gates.py` has no timeout and does not compare untracked file content | `kit/scripts/gates.py#execute`, `kit/scripts/gates.py#tree` | when a gate can hang or edits untracked files |
| Host-mode containment is detection only: a same-uid adversary, `setsid`, build tools behind a guarded script | `orchestrator/workspace.py#verify`, `orchestrator/core.py#run_role`, `orchestrator/gatebox.py#refusal` | the container runtime, which platform mode already requires |
| Headless agents in host mode load the operator's user-scope agent instructions and settings | `docs/factory-config.md` (Runner notes) | the container runtime's clean `HOME` removes it |
| The gate container's disk use is checked after the run | `orchestrator/gatebox.py#EXPORT_MAX` | none named |
| The `--docker` gate image is not pinned by digest | `tests/gates.sh` | when CI uses it |
| Specter's own `main` has no branch protection and no CI; the pre-push hook is local and skippable | `.specs/steering/autonomy.md` Guardrails | a maintainer decision; the Guardrails row stays undeclared until then |
| G6 has no real box, so the secret sweep cannot cover what a box sees | `docs/retro/lessons.md` | builder checklist item 1 covers it meanwhile |
| A committed `merged_ref` naming the branch itself makes `HEAD` the base and hides its commits in staged mode | `kit/scripts/tiers.py#committed_ref` | only `--range` binds; upgrade if staged labels ever gate a merge |
| git below 2.31 ignores `GIT_CONFIG_COUNT` in `tiers.py` and `spec_lint.py` | `kit/scripts/tiers.py`, `kit/scripts/spec_lint.py` | refuse older git if a job can run one |
| The path key folds more than APFS or a case-sensitive disk, so a case variant on Linux can take a lower tier | `kit/scripts/spec_lint.py#fold` | when a project runs files by exact case-variant names |
| `ready.py` reads verdict rows with its own parser beside `task.parse_review` | `kit/scripts/ready.py#check_review` | v110 task 16 (#184) makes it one kit helper |
| Actions being off on the sandbox is checked only by the hand-run live check | `docs/evals/2026-12-01-factory-limits.md` | the next live run |
