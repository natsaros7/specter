# v120 Box egress allowlist — Design

Security-sensitive: the box's network is the last control between a misled agent and the outside world. Review on the
deep tier, plus a `/claude-security` pass on the diffs of tasks 2 and 3.

## Recommendation in short

Put each run's boxes on a per-run Docker `--internal` network whose only exit is a small CONNECT-only relay container,
attached to that network and to the default bridge. The relay allows `api.anthropic.com` on port 443 and nothing else, and logs
every decision to the run's reports. Boxes get `HTTPS_PROXY` pointing at it. They have no route and no DNS of their own,
so a process that ignores the variable reaches nothing. TLS passes through as an opaque tunnel. The gate container stays
`--network none`. If the relay is down, nothing is dispatched.

## Approach ([REQ-V120-01] to [REQ-V120-08])

| Where | What |
|---|---|
| `orchestrator/container/egress_relay.py` (new) | The relay: Python stdlib, one file, mounted read-only into its container and run with `python3 -I`. CONNECT-only allowlist, JSON-lines log. [REQ-V120-01] [REQ-V120-03] [REQ-V120-05] |
| `orchestrator/egress.py` (new) | Host side, in the style of `gatebox.py`: the network and relay argv, `start`, `check`, `drain` (log to journal), `stop`. [REQ-V120-04] [REQ-V120-05] |
| `orchestrator/specter_run.py#box_cmd` | `--network <run net>`, `-e HTTPS_PROXY=… -e HTTP_PROXY=… -e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` in place of `--network bridge`; the `shortcut:` goes. [REQ-V120-01] |
| `orchestrator/specter_run.py#load_config` | `egress_allow` (default `["api.anthropic.com"]`), validated. [REQ-V120-02] |
| `orchestrator/task.py#run_task` | Start the relay after `resume` and before `claim`; stop it in a `finally`. [REQ-V120-04] |
| `orchestrator/dispatch.py#Dispatch` | `check` before each dispatch; `drain` after it; the box dict gains `network` and `proxy`. [REQ-V120-04] [REQ-V120-05] |
| `orchestrator/tests/sections/egress.sh` (new), `container.sh`, `lib.sh` | The relay in process; the wiring through the fake docker. [REQ-V120-01] to [REQ-V120-06] |
| `tests/live/egress/probe.sh` (new) | The hand-run probe. [REQ-V120-07] |

```mermaid
flowchart LR
  subgraph VM["Colima VM (dockerd)"]
    subgraph NET["specter-RUN-net (--internal: no gateway, no external DNS)"]
      BOX["agent box<br/>HTTPS_PROXY=http://specter-RUN-egress:3128"]
      RELAY["specter-RUN-egress<br/>egress_relay.py"]
    end
    BRIDGE(("default bridge"))
    GATE["gate container<br/>--network none"]
  end
  BOX -- "CONNECT api.anthropic.com:443" --> RELAY
  RELAY -- "TLS bytes, untouched" --> BRIDGE --> API["api.anthropic.com"]
  BOX -. "anything else: 403, logged" .-> RELAY
  RELAY -- "egress.jsonl (reports/, never in a box)" --> FOREMAN["Foreman (host): journal 'egress'"]
```

### The relay

- Listens on all interfaces, port 3128. It reads one request head of at most 8 KiB within 10 s; anything else gets `400`. A method
  other than CONNECT gets `405`. A refused host or port gets `403`. A resolve or connect failure (10 s connect timeout) gets
  `502`. More than 32 open tunnels gets `503`. Every reply closes the connection except a `200`.
- Host check: lowercase, strip one trailing dot, require a DNS name (labels of 1 to 63 `[a-z0-9-]`, not starting or ending
  in `-`, at most 253 characters, at least two labels, an alphabetic last label). The check is exact equality with an
  allowlist entry, so an IP literal fails the name rule. Then `getaddrinfo(host, 443)`, and a connect to the first address
  for which `ipaddress.ip_address(a).is_global` holds. If no address is global, the request is refused with
  `non-global address`. This keeps a poisoned or rebinding answer from turning the relay into a path to the VM gateway or
  to the Mac.
- Tunnel: after `HTTP/1.1 200 Connection established`, two threads copy bytes until either side closes, or until 900 s
  pass with no byte in either direction (streamed API responses send ping events, so a live call should never idle that
  long; the probe's `claude -p` covers the common case). The relay never reads the tunnelled bytes, so there is no TLS
  termination and no CA.
- Log: one JSON line per decision, `{"ts", "verdict", "host", "port", "reason"}`, where `host` is the validated name or
  `(invalid)`. A `ready` line follows the bind. The relay runs as the host uid with `--read-only`, `--cap-drop ALL`,
  `no-new-privileges`, `--memory 128m`, `--cpus 0.5`, `--pids-limit 64`. Its only mounts are its own file (read-only) and
  `reports/egress/` (read-write). It gets no token and no environment beyond Docker's defaults.
- Image: the configured `box_image`, which already has `python3`, so no new image is needed.

### Lifecycle and failing closed

1. `egress.start(cfg, run_id, reports)` runs `docker network create --internal --label specter-run=<run> specter-<run>-net`,
   then `docker run -d --rm --init --name specter-<run>-egress … --network specter-<run>-net …`, then
   `docker network connect bridge specter-<run>-egress`. It then waits up to 10 s for the `ready` line. On any failure it
   removes whatever it created and raises `Halt(1, "egress proxy did not start: …", kind="infra")`, so the task halts
   before `claim` writes to the platform.
2. `check()` before every dispatch runs `docker container inspect --format {{.State.Running}} specter-<run>-egress` and
   expects `true`. Anything else raises `Halt(1, "egress proxy down", kind="infra")`. If the relay dies mid-dispatch, that
   dispatch fails or times out: with the relay refusing or gone, the CLI keeps retrying (about 30 CONNECTs in 45 s in the
   probe) until the dispatch timeout. The network-error retry (`Dispatch.dispatch`) goes through `dispatch_once`, so if it
   fires it hits `check` first and halts without paying for a second run.
3. `stop()` in `run_task`'s `finally` reuses `specter_run._box_kill` (kill by name, confirm gone), then
   `docker network rm specter-<run>-net`. A failure is a journal `warning`, not an escalation: a leftover relay forwards
   only to the allowlist and holds no secret.
4. Boxes have no fallback. `box_cmd` has no branch that emits `bridge`, and there is no config key to open the network. A
   rollback is a revert.

### How the claude CLI uses the relay

Claude Code reads `HTTPS_PROXY` and opens a CONNECT tunnel to `api.anthropic.com` on port 443, as its network-configuration
documentation says and as the 2026-12-02 probe showed for 2.1.332 (requirements, "Why"). It does not need `NO_PROXY`.
`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` turns off telemetry, error reporting and the update check, so no other host
is ever asked for. The image already sets `DISABLE_AUTOUPDATER=1`. `HTTP_PROXY` points at the relay too, so a plain-HTTP
client gets a `405` instead of a hang. A CLI upgrade (`CLAUDE_VERSION` in the Dockerfile) reruns the live probe, because
the host list is the CLI's behaviour, not ours.

### TLS

CONNECT tunnelling with no interception. The relay sees the host and port in the CONNECT line and nothing after it. The
box validates the server certificate against its own system CA store, unchanged. What a tunnel allows is "this host, port
443". Everything inside is out of view (see "Residual risks").

### DNS

On an `--internal` network Docker's embedded DNS answers container names and forwards nothing outside for a container
attached only to internal networks. The probe shows `getent hosts example.com` exits 2 on engine 29.5.2. The relay is
also on the bridge, so it resolves names. Boxes therefore cannot use DNS as a side channel, and the relay is the only
resolver that matters. The live probe rechecks this on every run, so an engine change that starts forwarding shows up
there.

### The gate container

Unchanged. `gatebox.argv` keeps `--network none` and is never given the run network. G6 o7's argv assertion stays as it
is ([REQ-V120-06]).

### Journal

After each dispatch, `drain()` journals one `egress` event: `{dispatch, allowed: <n>, refused: [{host, reason}]}`. It holds
at most 20 unique refused pairs, with `truncated: true` past that. Dispatches within a run are serial, so a log offset
attributes lines to a dispatch. The board reads unknown events as nothing, so no board change is needed. shortcut: per-run
offsets attribute refusals to a dispatch only while a run dispatches one box at a time; key the log by box name when
batches run boxes in parallel.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Door | Why not |
|---|---|---|---|---|---|
| **Relay container on a per-run `--internal` network, box `HTTPS_PROXY` (chosen)** | A real network boundary: no route, no DNS without the relay. Hostname allowlist without tracking IPs. Lives in the repo, so a PR shows it and G6 tests it. Works on any dockerd (Colima, Docker Desktop, Linux) | One more container and network per run, about 1 s at start. A relay to maintain. Clients must honour the proxy variable (the CLI does; others simply fail) | Monitoring: the `egress` journal event per dispatch, `reports/egress/egress.jsonl` per run. Debugging: the log names every refused host and reason; `docker logs` and `docker network inspect` show live state. Rollback: revert the PR (code only, no state) | Two-way | — |
| Do nothing | No work | Open egress: the token and the code can go anywhere, the Mac's loopback services are reachable, R3 is blocked by its own entry rule | Nothing to watch, nothing logged | Two-way now; one-way the day something leaks | Fails the R3 entry rule and the guardrails' known gap |
| Same shape, tinyproxy or squid in place of the stdlib relay | Mature code with years of use. A config-only filter | A new image to pin and patch. Filter semantics in regex config (tinyproxy `Filter` with `FilterDefaultDeny`, squid `dstdomain` ACLs) that we must get right anyway. Text logs to parse. Not runnable in G6 without Docker, so the selftest could only check config text | Monitoring: proxy access log, parsed. Debugging: two config languages. Rollback: revert, plus an image to remove | Two-way | O2: the relay's whole policy is about 100 lines a reviewer reads in one sitting, and G6 drives it for real; the tools' extra features (caching, auth, HTTP inspection) are surface we would turn off |
| iptables/nftables rules in the Colima VM (`DOCKER-USER` chain) | No proxy, no client cooperation. Catches every protocol | Rules work on IPs, and the API host's addresses can change, so the allowlist needs a refresher job. The rules live in the VM, outside the repo: lost on `colima delete`, invisible to a PR, untestable in G6. Needs root in the VM. Colima only | Monitoring: kernel counters, no hostnames. Debugging: `iptables -L` inside the VM, no per-dispatch attribution. Rollback: flush rules by hand, easy to leave half-applied | Two-way in principle; in practice a hidden, drifting host state | Not reviewable, not tested, not portable, and an IP list is the wrong unit for a hostname rule |
| `--network none` plus a host-side relay over a mounted socket | The box has no network at all | The CLI needs TCP, so the box needs a socket-to-TCP shim (an image change). A unix socket across Colima's VM file share is not reliable. The relay runs on the macOS host under the operator's uid, outside any container, next to his keychain, where host scanners slow it and a relay bug lands on the host | Monitoring: a host process to supervise. Debugging: across the VM boundary. Rollback: stop a host daemon | Two-way | It moves the one network-facing component from a throwaway container onto the operator's machine |
| Per-host DNS pinning (`--add-host api.anthropic.com:<ip>`, no resolver) | Trivial | No control: the box stays on the bridge and can connect to any IP literal. Pinned IPs go stale | Nothing logged | Two-way | It only changes name lookup; it is not an egress control |

**Fit:** It closes the R3 entry gap (#131) and the three guardrails rows, and it bounds the token's reach to the one
host where it is valid · verdict: must, before R3.

**Reversibility and future look:** Two-way. It is code, a config key with a safe default and two per-run Docker objects,
and a revert restores today's state. It leaves room for later steps: an allowlist per role (the reviewer may need less), a
Maven mirror for a project that cannot run offline, and a parallel batch (a key per box name in the log). Fitness
functions: G6 greps `box_cmd` for `bridge`, the relay section proves each refusal, and the live probe is rerun on every
CLI or engine upgrade.

**What it couples:** The box now depends on the relay being up. That is the point: it fails closed. It moves no deploy
boundary. On partial failure (the relay dies) the task halts as `infra`, the existing escalation path, and no data is
lost because the worktree stays.

## Residual risks

- **The allowed host as a channel.** An agent holding another account's API key (planted in a repository or an issue it
  reads) can send data to `api.anthropic.com` under that account. Blocking this needs TLS interception and a key check,
  which this design rejects (a CA in the box, a relay that holds plaintext and the token). The diff scan before the push and
  the text screen still stand. shortcut: no inspection inside the API tunnel; revisit if a repository with secrets beyond
  its code joins the factory.
- **Other local containers.** The relay also listens on the default bridge, so another container there can use it, but
  only to reach the allowlist.
- **A SIGKILLed Foreman** leaves the relay and network running. Both are named `specter-<run>-*`, hold no secret, and are
  listed by `docker ps -a --filter label=specter-run`. They are never removed by pattern (lessons: no kill by pattern).

## Tests

G6, red first, no network and no Docker:

- `egress` section, the relay in process: start `egress_relay.serve` on loopback, port 0, in a thread with
  `allow={"allowed.test"}`, and an injected `connect` that records every call and links to a local echo server. For each
  of these, assert the status and that `connect` was never called:
  - `CONNECT evil.test:443` gets 403 `not allowed`;
  - `CONNECT allowed.test:22` gets 403 `port`;
  - `CONNECT 160.79.104.10:443` and `CONNECT [::1]:443` get 403 `invalid host`;
  - `CONNECT allowed.test.evil.test:443` and `CONNECT xallowed.test:443` get 403;
  - `GET http://allowed.test/` gets 405;
  - a 9 KiB head and a head not sent within the timeout get 400;
  - the 33rd tunnel gets 503.

  For `CONNECT ALLOWED.TEST.:443`, the reply is 200, and 64 KiB of random bytes go through the tunnel and come back
  unchanged. A resolver that returns only `10.0.0.1` gets 403 `non-global address`. The log lines parse as JSON, and a host
  holding `\x1b` is logged as `(invalid)`.
- `container.sh` (o6):
  - the box prefix now carries `--network specter-<run>-net` and the three variables, and holds no `bridge`;
  - the relay argv is pinned (its mounts, limits, no `-e` of the token);
  - `network create --internal` comes before the relay, and `network connect bridge` after;
  - three failure modes, through fake-docker switches: the relay never starts, it is never ready, and `inspect` says it is
    gone before the reviewer. Each halts `infra`, the dispatch count stays unchanged, and the journal ends with the relay
    killed and the network removed;
  - a planted refused line gives the `egress` event;
  - a symlinked log gives a `warning`.
- `config.sh` (o1): every bad `egress_allow` form in [REQ-V120-02] exits 2 naming it.
- o7 unedited ([REQ-V120-06]).

Live, by hand: `tests/live/egress/probe.sh` (task 4) on the factory host, with the built box image and the token in the
shell. It uses `egress.start` and `specter_run.box_cmd` (the probe's commands replace the runner `cmd`), so it tests the
production argv. Checks, each one dated line:

- `curl -sS -o /dev/null -w '%{http_code}' https://api.anthropic.com/` returns an HTTP code (reachable);
- `curl https://example.com/` gets the relay's 403;
- `curl --noproxy '*' https://1.1.1.1/` and the VM gateway fail to connect;
- `getent hosts example.com` fails;
- `claude -p 'reply ok'` exits 0;
- the relay log holds only `api.anthropic.com` as allowed;
- after `docker kill` of the relay, `curl https://api.anthropic.com/` from a fresh box fails.

The probe cleans up by name.

## Rollout / rollback

There is no flag. The container runtime always uses the relay once task 3 merges. Order: task 2 (relay, unused), task 3
(wired; sandbox runs now go through it), task 4 (the maintainer runs the probe and dates the guardrails rows). Then R3 may
start. Rollback: revert task 3's PR; task 2 alone changes no behaviour.

## Open questions for the maintainer

**Answered 2026-12-02 by the maintainer: (a) for all seven, as recommended.**

| # | Question | Options | Recommended |
|---|---|---|---|
| O1 | Which control? | (a) relay container on a per-run internal network; (b) VM firewall rules; (c) `--network none` plus a host relay; (d) DNS pinning; (e) nothing | **(a).** The only option that is reviewable in a PR, tested in G6, portable across dockerd hosts and fail-closed by construction (no route without the relay) |
| O2 | What runs as the relay? | (a) a stdlib CONNECT-only relay, `orchestrator/container/egress_relay.py`, in the existing box image; (b) tinyproxy or squid in a new pinned image | **(a).** About 100 lines of policy that G6 drives for real, no new image or dependency, and the log is JSON the Foreman already knows how to read. (b) is the fallback if review finds the relay hard to trust |
| O3 | Allowlist contents | (a) `api.anthropic.com` only; (b) also Maven Central; (c) also `github.com`; (d) also the CLI's telemetry hosts | **(a).** The probe saw only the API host. Builders work offline on the seeded volume (no `mvnw` call without `-o` in 35 runs). The box has no repository and no platform token, and all platform calls are the Foreman's, on the host. Telemetry is turned off with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`. A project that cannot build offline adds its mirror in its own run configuration |
| O4 | Relay down or not started | (a) fail closed: halt `infra`, no dispatch, no fallback, no switch to open the network; (b) fall back to the bridge with a warning | **(a).** A fallback is the open network with extra steps. Rollback is a revert, which is two-way |
| O5 | What happens on a refused host? | (a) journal it (an `egress` event per dispatch), the task goes on; (b) escalate the task on any refusal | **(a).** An agent trying `pip install` is noise that would make runs fragile. The journal and the run log give the forensics. Revisit with (b) if a refused host ever shows up in a run whose diff also looks wrong |
| O6 | Who merges tasks 2 and 3 (trust layer: box isolation)? | (a) the controller at the orchestrator bar (gates at head, clean deep-tier review at head, Evidence checked) plus a `/claude-security` pass on the diff; (b) the maintainer | **(a)**, with the maintainer running the live probe (task 4) as the R3 entry check. Choose (b) if you want your own eyes on the relay before it carries R3 |
| O7 | External DNS on the internal network | (a) rely on the engine (no forwarding for internal-only containers, seen on 29.5.2) and recheck in the live probe; (b) add a probe box at every run start | **(a).** (b) costs a container start per run to recheck something only an engine upgrade can change; the probe is rerun on upgrades |

## Spec and doc impact

- `orchestrator/README.md`, "Container runtime": the box prefix in step 4, the relay in a new step, and the "Not isolated"
  paragraph's egress sentence (task 3).
- `docs/guardrails.md`: section 1's box row and the box-token row lose their #131 gap, a relay row is added, and the
  known-gaps row is closed with the probe's date (task 4).
- `.specs/features/v090-orchestrator/design.md`, the #131 verdict: one line pointing here once task 4 is done.
- `docs/overview/` roadmap at the next release (owner: the release).
