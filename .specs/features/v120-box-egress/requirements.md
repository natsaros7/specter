# v120 Box egress allowlist — Requirements

Status: In progress
Tracker: #131 (one issue per task, filed as each starts). Branch `spec/box-egress`. Size M.

## Why

Verified on `main` 2026-12-02 (`85b52fa`):

- `orchestrator/specter_run.py#box_cmd` starts every agent box with `--network bridge`, Docker's default network, under the
  comment `shortcut: open egress on the default bridge network, upgrade to an allowlist proxy before any non-sandbox repo`.
  The orchestrator README ("Container runtime", the "Not isolated" paragraph) says the same: the agent can reach the
  internet and the Mac's loopback services through the VM's host gateway, and the model token lives in its environment.
- `docs/guardrails.md` lists it three times: the box row of section 1 ("network is the open default bridge"), the box-token
  row ("egress is open (#131)") and the known-gaps row "before any repository beyond the sandbox (R3 entry)".
- The v090 design ("Slice 2", the #131 verdict) made this an R3 entry ticket: slice 2 added no secret to the box, but R3
  runs the factory on specter itself, a repository beyond the sandbox.

What the box needs on the network, checked 2026-12-02:

- **The Claude API only.** In a box (`specter-box:0.1`, Claude Code 2.1.332) on a `docker network create --internal`
  network with a logging proxy that refused every request, `claude -p` with `HTTPS_PROXY` set sent only
  `CONNECT api.anthropic.com:443` (about 30 tries in 45 s), with and without `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`.
  So the CLI honours `HTTPS_PROXY` and tunnels with CONNECT.
- **No Maven repository.** Builders run `./mvnw -o` against the seeded `specter-box-m2` volume (README step 2). Across the
  35 runs under `~/.specter-run/runs/`, the 108 recorded Bash commands that call `mvnw` all pass `-o`. One offline miss
  (`shop-common` SNAPSHOT, r1 run 3, E4) ended as a red step, which the builder worked around. Nothing was downloaded.
- **No GitHub.** The box mounts no repository (README: "git inside the box finds no repository").
  `orchestrator/platform_gh.py#parse` refuses a runner whose `env_pass` names a platform token. Every platform call runs on the host, in `orchestrator/platform_gh.py`
  (`Platform.gh`, `Platform.api`), with the token in that child's environment only. No recorded box Bash command calls
  `curl`, `wget`, `git clone`, `git fetch`, `git push` or `gh`.
- **The internal network holds on this engine.** Docker 29.5.2 on Colima 0.10.3: in a box on an `--internal` network,
  `getent hosts example.com` exits 2, and `curl https://1.1.1.1` and `curl http://192.168.5.2/` (the VM gateway) exit 7.
  The proxy's container name resolved through Docker's embedded DNS.
- **But the internal network's own gateway answers.** In a box on a fresh `--internal` network (subnet 172.22.0.0/16,
  gateway 172.22.0.1), `curl --noproxy '*' -m 3 http://172.22.0.1:22/` got `Received HTTP/0.9 when not allowed`: the
  Colima VM's sshd sent its banner. Ports 2375, 2376, 53 and 80 got `Connection refused`, which still means the address
  is reachable. Traffic to the bridge's own address goes to the VM's INPUT chain, and Docker's internal-network rules
  (FORWARD) do not filter it. So every service listening in the VM is open to a box, including sshd and any port a
  container publishes there. The same day's pre-check (design.md "The network's own gateway") shows the fix: with
  `inhibit_ipv4`, port 22 gets `Connection refused` and no banner. IPv6 is off in the box.

## User story

As specter's maintainer, I want every agent box to reach only the hosts I list (today the Claude API), and every other
connection refused and recorded, so that a misled or hostile agent cannot send the code or the model token anywhere else,
and the factory can work on specter itself.

## Requirements

### [REQ-V120-01] The box reaches only allowlisted hosts

- In the container runtime, every agent box SHALL join a per-run Docker network created with `--internal` and with no
  host-side address on its bridge (`-o com.docker.network.bridge.inhibit_ipv4=true`, design.md "The network's own
  gateway"). Its only other member is the egress relay. A box SHALL reach no address of the VM or the host, over IPv4
  or IPv6, link-local included: every box argv carries `--sysctl net.ipv6.conf.all.disable_ipv6=1` and
  `--sysctl net.ipv6.conf.default.disable_ipv6=1`, and the relay carries `--sysctl net.ipv4.ip_forward=0`.
- `box_cmd` SHALL require `box["network"]` and `box["proxy"]`, with no default: a box dict without them raises
  `KeyError`, so no path can drop `--network` (Docker's default is the open bridge). Boxes SHALL never get
  `--network bridge`, `host` or any other network.
- The relay SHALL forward only `CONNECT <host>:443` requests whose host, lowercased and with one trailing dot removed,
  equals an allowlist entry exactly. It SHALL refuse: any other method, including plain HTTP; a port other than 443; an
  IP literal; a host that is not a valid DNS name; a suffix or prefix match (`api.anthropic.com.evil.test`,
  `evil-api.anthropic.com`); a request head that is not strict ASCII; and a host that resolves only to non-global
  addresses (loopback, private, link-local). The port SHALL match as the string `443`. The relay SHALL resolve, log and
  connect only the normalised name, always to the constant port 443, trying each global address in order.
- Acceptance: the G6 `egress` section drives the real relay in process and gets a refusal, with no upstream connect, for
  each case above, and a tunnel for an allowlisted host. G6 o6 finds that every box argv carries
  `--network specter-<run>-net` and the two `disable_ipv6` sysctls, that `network create` carries `--internal` and the `inhibit_ipv4` option, and that
  `box_cmd` with a box dict lacking `network` raises `KeyError`. The live probe (REQ-V120-07) shows the same through
  Docker, the gateway included.

### [REQ-V120-02] The allowlist belongs to the run configuration

- The allowlist SHALL come from the run configuration key `egress_allow`, a list of exact DNS names, by default
  `["api.anthropic.com"]`. The port is fixed at 443 and is not configurable.
- `load_config` SHALL exit 2, naming `egress_allow`, through a validator in `orchestrator/egress.py`, for an entry that is not a string, is empty, holds a wildcard, a
  port, a scheme or an IP literal, or fails the DNS-name check, and for a list that is empty or longer than 10 entries.
- No file in a repository, worktree or PR SHALL feed the allowlist.
- Acceptance: G6 config cases exit 2 naming `egress_allow`; the relay's argv holds exactly the configured names.

### [REQ-V120-03] TLS passes through untouched

- The relay SHALL tunnel bytes after its `200 Connection established` reply without reading, logging or changing them.
  It SHALL not terminate TLS, add a CA to the box or need one. The box SHALL get no CA file, no `NODE_EXTRA_CA_CERTS` and
  no `SSL_CERT_FILE`.
- Acceptance: G6 sends arbitrary bytes, including non-UTF-8, both ways through a tunnel and gets them back unchanged;
  the box prefix holds no CA mount or variable.

### [REQ-V120-04] Fail closed

- The Foreman SHALL create the network and start the relay for every container-runtime task, with or without a
  platform, before the platform block (`resume`, `claim`) and so before any platform write and any dispatch. It SHALL
  wait for the relay's `ready` line. If the network or the relay does not start, the task SHALL halt as
  `infra` with nothing dispatched.
- Before every dispatch it SHALL confirm that the relay container is running. If it is not, the task SHALL halt as `infra`
  ("egress proxy down") with no dispatch. There SHALL be no fallback to an open network and no setting that turns the
  allowlist off.
- At the end of a run (success, halt, stop or SIGTERM), the Foreman SHALL kill the relay by name, confirm it is gone, and
  remove the network. A failure there SHALL be journaled as a `warning`.
- A box SHALL resolve no external name: only the relay resolves names.
- Acceptance: G6 with the fake docker shows the relay and network made for an offline container run (o6 "container
  green", `plat=None`) as for a platform run. Three failure cases (the relay fails to start, is never ready, is down
  before the second dispatch) each halt `infra` with the dispatch count unchanged, and the relay is killed and the network removed in every case; the live
  probe shows a box with no external DNS and no route without the relay.

### [REQ-V120-05] Refusals are recorded

- The relay SHALL write one JSON line per decision (`ready`, `allowed`, `refused` with a reason, `error`) to a log in the
  run's `reports/` directory, which is never mounted into a box. A host in the log SHALL be a validated DNS name or the
  literal `(invalid)`.
- Deny lines SHALL be capped at 1000 per relay (per run): the next deny writes one `deny` line with host `(invalid)` and
  reason `log capped`, and later denies are refused unlogged. `allow` and `error` lines are not capped.
- After each dispatch, in a `finally` around the agent run so a failed or timed-out dispatch is drained too, the Foreman
  SHALL journal one `egress` event: the dispatch name, the count of allowed tunnels, and
  the unique refused hosts with their reasons, at most 20. It SHALL read the log with `O_NOFOLLOW`, as a regular file,
  from the offset where it last stopped, at most 1 MB each time.
- A refusal SHALL not fail the task.
- Acceptance: G6 plants a refused line (including a host holding control characters) and finds the `egress` event with
  the clean host or `(invalid)`; a symlinked or oversize log journals a `warning` and reads nothing.

### [REQ-V120-06] The gate container and host mode are unchanged

- The gate container SHALL keep `--network none` and SHALL never join the egress network. The host runtime is out of
  scope: it has no box, and platform mode already refuses it.
- Acceptance: o6's gate-container argv assertion (the `gates` record's `expected` list in
  `orchestrator/tests/sections/container.sh`) passes unedited, and the o7 section passes unedited.

### [REQ-V120-07] Proved before R3

- A hand-run live probe, `tests/live/egress/probe.sh`, SHALL build the network, relay and box argv with the
  orchestrator's own code. It SHALL check, in a real box:
  - the API host is reachable through the relay;
  - a non-allowlisted host gets a 403;
  - a direct IP connection, the VM gateway (192.168.5.2), the run network's own gateway (ports 22 and 2375; the subnet's
    `.1` when `network inspect` gives no address) and external DNS all fail;
  - `/proc/sys/net/ipv6/conf/eth0/disable_ipv6` reads `1`, and an ICMPv6 echo to `ff02::1%eth0` fails;
  - `claude -p` completes;
  - with the relay stopped, a box reaches nothing.
- It SHALL print one dated line per check. The maintainer runs it on the factory host. The dated result goes into
  `docs/evals/` and the three `docs/guardrails.md` rows before R3 starts. The `shortcut:` in `box_cmd` and the README's
  "Not isolated" sentence on egress SHALL be replaced in the same change that wires the relay.
- Acceptance: the probe report exists and every check passes; G6 o6 finds `--network specter-<run>-net` in every box
  argv and the `KeyError` for a box dict without `network`.

### [REQ-V120-08] Behaviour outside this change is unchanged

- The box's mounts, limits, token handling, kill path and the network-error retry SHALL stay as they are.
- Acceptance: G6 passes with o6 edited only where the new objects show:
  - the box-prefix assertion (the network, the two `disable_ipv6` sysctls, the two proxy variables,
    `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`), and the relay argv with its `ip_forward` sysctl;
  - the box dicts its drivers pass to `run_role` (adding `network` and `proxy`);
  - the docker-log parser, which must set apart the relay's `run -d` record and the `network` records from the boxes
    and the gate container.

  Every other section passes unedited; `orchestrator/tests/lib.sh`'s fake docker gains the relay and network calls.

## Out of scope

- Inspecting traffic to the allowed host. An agent holding another account's API key can still send data to
  `api.anthropic.com`; blocking that needs TLS interception (design.md, "Residual risks").
- Egress for host-runtime agents, gate containers (already none) and the Foreman's own platform calls.
- Per-dispatch allowlists, wildcard entries, a Maven or npm mirror for the box.
- Parallel runs sharing one relay (each run has its own).

## Open decisions

- O1 to O7 in [design.md](design.md#open-questions-for-the-maintainer), each with a recommendation. Task 1 records the
  answers — maintainer.
