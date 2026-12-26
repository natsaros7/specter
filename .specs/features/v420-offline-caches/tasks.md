# v420 Gate dependency caches — Tasks

Deploy impact: specter's orchestrator and the operator's factory VM; no kit change (nothing installed into projects).
The operator rebuilds `specter-toolchain` (new tag `0.2`), adds `gate_cache` to each project's run config and runs
`specter_run.py cache` once per project; `specter-node` is created on first use. A run config that relied on the shared
`specter-acme-m2` volume without naming it gets no cache. Projects running the factory: nested `mvnw`, `.mvn/` and `.nvmrc`
become guarded.

## ▶ Resume here (2026-12-26)

- **Goal.** #861: a Maven-wrapper project's gates and a frontend's `npm ci` and `npm run build` pass in the gate container
  at `--network none`, from a per-project cache named in the run config, with the Node the project pins.
- **How.** One branch `feat/861-gate-dep-caches` from `main`; serial. Every code task touches `orchestrator/*` (guarded) and
  the gate container (trust layer): built by hand on deep, one deep review. Docker only on the `factory` profile.
- **Decisions.** Q1 to Q12 open (design.md Decisions); task 1 records them, and they go back to the
  coordinator before any code.
- **Gates.** `python3 kit/scripts/gates.py --specs .specs --head <sha> --base origin/main`, rc captured.

- [ ] 1 **Decision gate.** The maintainer picks Q1 to Q12 on the spec page; each recorded as `decided:` in design.md, the requirements a different pick names rewritten, the losing options in Trade-offs — [REQ-V420-02] [REQ-V420-03] [REQ-V420-04] [REQ-V420-06] [REQ-V420-07]
- [ ] 2 **Spike the fill and the offline run on factory.** Live, by hand; numbers and miss wording into design.md · after: 1 — [REQ-V420-01]
  Goal: the cache layout, copy cost, `go-offline` gap, offline variables and cache-miss lines task 3 to 5 use are measured, not guessed
  Done: `docs/evals/<date>-gate-dep-cache-spike.md`; design.md The spike with no `spike: pending`
- [ ] 3 **Key, mount, copy, guards; selftests moved.** Test first, then `load_config`, `argv(cache=)`, `PREP`, `GUARD_EXTRA`; `GATE_M2` and `runs_maven` gone · after: 2 — [REQ-V420-02] [REQ-V420-03] [REQ-V420-08] [REQ-V420-09] [REQ-V420-12]
  Goal: with the key a gate run mounts the configured cache read-only and copies both parts in; without it, today's argv minus the acme mount
  Read: design.md The key and the mount, Guards, Migration; `orchestrator/gatebox.py#argv`; `orchestrator/core.py#load_config`
  Gate: `sh tests/gates.sh --docker --only G6` exits 0
- [ ] 4 **Fill command, stamp check, cache misses.** Test first, then `orchestrator/depcache.py`, `specter_run.py cache`, the stamp check in both gate callers, `CACHE_MISS` · after: 3 — [REQ-V420-04] [REQ-V420-07]
  Goal: one command fills, proves and stamps a cache from a trusted commit; a run refuses an unstamped cache and holds on a miss
  Read: design.md The stamp check, Cache misses, The fill, Q6; `orchestrator/gatebox.py#sidecar`; `orchestrator/toolchain.py#prep`
  Gate: `sh tests/gates.sh --docker --only G6` exits 0
- [ ] 5 **Node from the root .nvmrc.** Test first, then `toolchain.node`, `prep_node`, `mount_node`, the toolchain stage and tag `0.2` · after: 3 — [REQ-V420-06]
  Goal: a project's pinned Node installed once into `specter-node` and first on the gate's `PATH`; no `.nvmrc`, no Node
  Read: design.md Node; `orchestrator/toolchain.py#jdk`; `orchestrator/toolchain.py#prep`
  Gate: `sh tests/gates.sh --docker --only G6` exits 0
- [ ] 6 **Docs and the acme move.** run-the-factory onboarding step, factory-config row, guardrails rows, README seeding, acme eval docs and `sandbox.sh --container`, CHANGELOG · after: 4, 5 — [REQ-V420-10] [REQ-V420-11]
  Gate: `sh tests/gates.sh --docker --only G4` and `--only G3` exit 0
- [ ] 7 **Live proof on factory.** Fill and run offline: a Maven-wrapper project and the npm fixture, `--network none` in the argv · after: 6 — [REQ-V420-05]
  Done: `docs/evals/<date>-gate-dep-cache.md` with the fill output, both green Gates blocks, the argv, the volume sizes
- [ ] 8 **Gate green.** `python3 kit/scripts/gates.py --specs .specs --head <sha> --base origin/main` exits 0; both `spec_lint.py` runs exit 0 · after: 7 — [REQ-V420-12]
- [ ] 9 **Close-out and PR.** Status `Done <date> (<PR>)`, design.md and the Drift Register true; one PR to `main` with the `### Behaviour`, `### Where to look`, `### Gates`, `### Review` and `### Verification` blocks and the `Deploy impact:` line · after: 8 — [REQ-V420-11] [REQ-V420-12]
