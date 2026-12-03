# v120 Box egress allowlist — Design

Security-sensitive: the box's network is the last control between a misled agent and the outside world. Review on the
deep tier, plus a `/claude-security` pass on the diffs of tasks 2 and 3.

## Recommendation in short

Put each run's boxes on a per-run Docker `--internal` network whose only exit is a small CONNECT-only relay container,
attached to that network and to the default bridge. The network's bridge gets no host-side address, so a box cannot
reach the VM's own services either. The relay allows `api.anthropic.com` on port 443 and nothing else, and logs
every decision to the run's reports. Boxes get `HTTPS_PROXY` pointing at it. They have no route and no DNS of their own,
so a process that ignores the variable reaches nothing. TLS passes through as an opaque tunnel. The gate container stays
`--network none`. If the relay is down, nothing is dispatched.

## Approach ([REQ-V120-01] to [REQ-V120-08])

| Where | What |
|---|---|
| `orchestrator/container/egress_relay.py` (new) | The relay: Python stdlib, one file, mounted read-only into its container and run with `python3 -I`. CONNECT-only allowlist, JSON-lines log. [REQ-V120-01] [REQ-V120-03] [REQ-V120-05] |
| `orchestrator/egress.py` (new) | Host side, in the style of `gatebox.py`: `allow(raw)` (the `egress_allow` validator), the network and relay argv, `start`, `check`, `drain` (log to journal), `stop`. The relay file is always `Path(__file__).parent / "container" / "egress_relay.py"`, the Foreman's own copy, never one from a sandbox or worktree. [REQ-V120-02] [REQ-V120-04] [REQ-V120-05] |
| `orchestrator/specter_run.py#box_cmd` | `--network box["network"]`, `--sysctl net.ipv6.conf.all.disable_ipv6=1 --sysctl net.ipv6.conf.default.disable_ipv6=1`, `-e HTTPS_PROXY=http://<box["proxy"]>:3128 -e HTTP_PROXY=… -e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` in place of `--network bridge`. Both keys are required (`KeyError`, no default). The `shortcut:` goes. [REQ-V120-01] |
| `orchestrator/specter_run.py#load_config` | One call to `egress.allow(raw)` (default `["api.anthropic.com"]`), and the key in `warn_unknown`'s list. `specter_run.py` is pinned at 446 lines in `.specs/spec-kit.json`, so the logic lives in `egress.py`. [REQ-V120-02] |
| `orchestrator/task.py#run_task` | For the container runtime, `start` the relay right after `TaskRun(...)`, inside the `try` and before the `if plat:` block (resume posts nothing, so this is still before any platform write). `stop` in a `finally`. [REQ-V120-04] |
| `orchestrator/dispatch.py#Dispatch` | `check` before each dispatch; `drain` in a `finally` around `run_role`; the box dict gains `network` and `proxy`. [REQ-V120-04] [REQ-V120-05] |
| `orchestrator/tests/sections/egress.sh` (new), `container.sh`, `lib.sh` | The relay in process; the wiring through the fake docker. [REQ-V120-01] to [REQ-V120-06] |
| `tests/live/egress/probe.sh` (new) | The hand-run probe. [REQ-V120-07] |

```mermaid
flowchart LR
  subgraph VM["Colima VM (dockerd)"]
    subgraph NET["specter-RUN-net (--internal, inhibit_ipv4: no gateway address, no external DNS)"]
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

- Listens on all interfaces, port 3128. It reads one request head of at most 8 KiB within 10 s and decodes it as strict
  ASCII; anything else gets `400`. A method
  other than CONNECT gets `405`. A refused host or port gets `403`. A resolve or connect failure (10 s connect timeout; a resolver `ValueError` counts as a resolve failure) gets
  `502`. More than 32 open tunnels gets `503`. Every reply closes the connection except a `200`.
- Host check: lowercase, strip one trailing dot, require a DNS name (labels of 1 to 63 `[a-z0-9-]`, not starting or ending
  in `-`, at most 253 characters, at least two labels, an alphabetic last label). The check is exact equality with an
  allowlist entry, so an IP literal fails the name rule. The port must equal the string `443` (so `0443` and `+443` fail).
  From here on only the normalised name is used: it is what gets resolved, logged and connected, always to the constant
  443, never to the port text from the request. Then `getaddrinfo(name + ".", 443)` for IPv4 only (the trailing dot makes the lookup absolute, so glibc never applies the resolv.conf search list; the bare name stays what is logged and passed to `connect`), and a connect to each address in order for
  which `ipaddress.ip_address(a)` is IPv4, `is_global` and not `is_multicast` (IPv6 is never dialled: `is_global` is true for NAT64, site-local and v4-compatible forms of loopback and private addresses), until one succeeds. If no address is global, the request is refused with
  `non-global address`; if every global address fails, `502`. This keeps a poisoned or rebinding answer from turning the relay into a path to the VM gateway or
  to the Mac.
- Tunnel: after `HTTP/1.1 200 Connection established`, one thread per tunnel copies bytes in both directions with `select` until either side closes, or until 900 s
  pass with no byte in either direction (streamed API responses send ping events, so a live call should never idle that
  long; the probe's `claude -p` covers the common case). The relay never reads the tunnelled bytes, so there is no TLS
  termination and no CA.
- Log: one JSON line per decision, `{"ts", "verdict", "host", "port", "reason"}` with `verdict` one of `ready`, `allow`, `deny` (400, 403, 405, 503) or `error` (502), where `host` is the validated name or
  `(invalid)`. A `ready` line follows the bind. After 1000 `deny` lines one `deny` with `(invalid)` and `log capped` closes the deny log for the run (A3, #131); refusals go on, unlogged. The relay runs as the host uid with `--read-only`, `--cap-drop ALL`,
  `no-new-privileges`, `--memory 128m`, `--cpus 0.5`, `--pids-limit 128` (32 tunnels at one thread each, plus the
  listener and handlers still reading a head, fit under it), `--sysctl net.ipv4.ip_forward=0` and `--label specter-run=<run>`. Its only mounts are its own file (read-only) and
  `reports/egress/` (read-write). It gets no token and no environment beyond Docker's defaults.
- Image: the configured `box_image`, which already has `python3`, so no new image is needed.

### Lifecycle and failing closed

1. `egress.start(cfg, run_id, reports)` runs `docker network create --internal -o com.docker.network.bridge.inhibit_ipv4=true
   --label specter-run=<run> specter-<run>-net`, then `docker run -d --rm --init --name specter-<run>-egress
   --label specter-run=<run> … --network specter-<run>-net …`, then `docker network connect bridge specter-<run>-egress`.
   It then waits up to 10 s for the `ready` line. On any failure it removes whatever it created and raises
   `Halt(1, "egress proxy did not start: …", kind="infra")`. `run_task` calls it for every container-runtime task, with or
   without `--plan`, before the `if plat:` block, so an offline container run is fenced exactly like a platform run and a
   failed start halts before `claim` writes to the platform.
2. `check()` before every dispatch runs `docker container inspect --format {{.State.Running}} specter-<run>-egress` and
   expects `true`. Anything else raises `Halt(1, "egress proxy down", kind="infra")`. If the relay dies mid-dispatch, that
   dispatch fails or times out: with the relay refusing or gone, the CLI keeps retrying (about 30 CONNECTs in 45 s in the
   probe) until the dispatch timeout. The network-error retry (`Dispatch.dispatch`) goes through `dispatch_once`, so if it
   fires it hits `check` first and halts without paying for a second run.
3. `stop()` in `run_task`'s `finally` reuses `specter_run._box_kill` (kill by name, confirm gone), then
   `docker network rm specter-<run>-net`. A failure is a journal `warning`, not an escalation: a leftover relay forwards
   only to the allowlist and holds no secret.
4. Boxes have no fallback. `box_cmd` reads `box["network"]` and `box["proxy"]` with no default, so a box dict built
   without the relay raises `KeyError` instead of silently omitting `--network`, which Docker would read as the open
   default bridge. There is no config key to open the network. A rollback is a revert.

A leaked relay or network (after a SIGKILLed Foreman) is cleaned up by the run id, never by pattern. The README gets
this line: `docker rm -f specter-<run>-egress; docker network rm specter-<run>-net`, with
`docker ps -a --filter label=specter-run` and `docker network ls --filter label=specter-run` to list them.

### The network's own gateway

An `--internal` network still gets a bridge in the VM with an address (the `.1` of its subnet). A box can reach that
address, and traffic to it goes to the VM's INPUT chain, which Docker's internal-network rules (FORWARD) do not filter.
The probe of 2026-12-02 shows it on a fresh internal network (subnet 172.22.0.0/16, gateway 172.22.0.1):

```
curl: (1) Received HTTP/0.9 when not allowed        <- port 22: the Colima VM's sshd sent its banner
curl: (7) Failed to connect to 172.22.0.1 port 2375 after 0 ms: Connection refused
curl: (7) Failed to connect to 172.22.0.1 port 2376 after 0 ms: Connection refused
curl: (7) Failed to connect to 172.22.0.1 port 53 after 0 ms: Connection refused
curl: (7) Failed to connect to 172.22.0.1 port 80 after 0 ms: Connection refused
```

So every service listening in the VM is open to a box: sshd today, and any port a container publishes there.

**Hardening (chosen):** create the run network with `-o com.docker.network.bridge.inhibit_ipv4=true`. The bridge then
has no IPv4 address, so there is nothing on the VM side for a box to reach. The box and the relay still talk over the
bridge at layer 2, and the embedded DNS (127.0.0.11, inside each container) still resolves the relay's name. The option
stays in the repo and in the per-run network: no VM state, and G6 pins it in the `network create` argv.

**IPv6 link-local, closed by construction.** `--ipv6` only decides whether Docker hands out a v6 subnet. Linux gives
every interface that is up an `fe80::` address unless `disable_ipv6=1` is set, and that includes the run bridge in the VM
and the box's `eth0`. Docker's default `ping_group_range` lets a box send ICMPv6 echo without `CAP_NET_RAW`. A box could
then find the bridge's link-local address with an echo to `ff02::1%eth0` and reach the VM's sshd at
`[fe80::…%eth0]:22` if it listens on `::`. Engine 29.5.2 already sets `disable_ipv6=1` on the `eth0` of an IPv4-only
network (output below), but that is the engine's default, not ours. So `box_cmd` adds
`--sysctl net.ipv6.conf.all.disable_ipv6=1 --sysctl net.ipv6.conf.default.disable_ipv6=1`. These are per-namespace net
sysctls, which Docker allows with `--cap-drop ALL`, and G6 pins them in the box prefix. The relay gets
`--sysctl net.ipv4.ip_forward=0`, so it never routes between its two networks even if the image or engine default
changes.

**Pre-check, run 2026-12-02 by the controller** (one docker command, engine 29.5.2). It created a network with
`--internal -o com.docker.network.bridge.inhibit_ipv4=true`, started a listener named `spec131-relay` on port 3128, and
ran a box twice with `--cap-drop ALL`: without the two sysctls, then with them. The image has no `ping`, so a Python ICMPv6
datagram socket sends the echo to `ff02::1%eth0`. Output:

```
network create rc=0
inspect gateway=[invalid IP] subnet=172.22.0.0/16
=== box, no sysctls (gw tried: 172.22.0.1)
disable_ipv6(eth0)=1
if_inet6:
00000000000000000000000000000001 01 80 10 80       lo
ping: not in image
icmpv6 socket error: [Errno 101] Network is unreachable
curl: (7) Failed to connect to 172.22.0.1 port 22 after 0 ms: Connection refused
gw 172.22.0.1:22 rc=7
curl: (7) Failed to connect to 172.22.0.1 port 2375 after 0 ms: Connection refused
gw 172.22.0.1:2375 rc=7
relay by name: http_code=200
relay rc=0
=== box, with disable_ipv6 sysctls
disable_ipv6(eth0)=1
if_inet6:
ping: not in image
icmpv6 socket error: [Errno 99] Cannot assign requested address
curl: (7) Failed to connect to 172.22.0.1 port 22 after 0 ms: Connection refused
gw 172.22.0.1:22 rc=7
curl: (7) Failed to connect to 172.22.0.1 port 2375 after 0 ms: Connection refused
gw 172.22.0.1:2375 rc=7
relay by name: http_code=200
relay rc=0
cleaned
```

What it shows:
- **The engine accepts the option.** `docker network inspect` then reports the gateway as `invalid IP`, so the probe
  falls back to the subnet's `.1` when the gateway field is empty or not an address.
- **sshd is no longer reached.** Port 22 on `.1` now gets `Connection refused` (rc 7) where it got the sshd banner
  before. The live probe of 2026-12-03 showed who answers: with no gateway allocated, `.1` goes to the first container on
  the network, the relay, which listens only on 3128. The VM has no IPv4 address on the run network (`docs/evals/2026-12-03-box-egress.md`).
- **IPv6 is off in both runs.** `eth0` has no v6 address and the ICMPv6 echo cannot be sent; with the sysctls even the
  `lo` v6 address goes.
- **The box still reaches the relay by name** (HTTP 200).

Task 3's PR quotes this output as Evidence. The controller or the maintainer reruns it (docker commands prompt the
maintainer, so a dispatched builder never does) only if the engine is no longer 29.5.2. The builder starts after that
Evidence is posted. If the engine refuses the option or the gateway answers again, task 3 stops: the fallback, a VM firewall rule that drops
INPUT from a reserved egress subnet (networks made with `--subnet` from it), puts state in the VM outside the repo, so it
is the maintainer's call (O8). The live probe (task 4) rechecks the gateway on every run.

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

After each dispatch, in a `finally` around `run_role` (so a failed or timed-out dispatch is drained too), `drain()` journals one `egress` event: `{dispatch, allowed: <n>, refused: [{host, reason}]}`. It holds
at most 20 unique refused pairs, with `truncated: true` past that. Dispatches within a run are serial, so a log offset
attributes lines to a dispatch. The board attaches an event it has no handler for to the current step's raw events, so
the `egress` event shows there with no board change. shortcut: per-run
offsets attribute refusals to a dispatch only while a run dispatches one box at a time; key the log by box name when
batches run boxes in parallel.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Door | Why not |
|---|---|---|---|---|---|
| **Relay container on a per-run `--internal` network with no bridge address, box `HTTPS_PROXY` (chosen)** | A real network boundary: no route, no DNS without the relay, no VM address to reach. Hostname allowlist without tracking IPs. Lives in the repo, so a PR shows it and G6 tests it. Works on any dockerd (Colima, Docker Desktop, Linux) | One more container and network per run, about 1 s at start. A relay to maintain. Clients must honour the proxy variable (the CLI does; others simply fail) | Monitoring: the `egress` journal event per dispatch, `reports/egress/egress.jsonl` per run. Debugging: the log names every refused host and reason; `docker logs` and `docker network inspect` show live state. Rollback: revert the PR (code only, no state) | Two-way | — |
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
functions: G6 o6 checks that every box argv carries `--network specter-<run>-net` and that a box dict without
`network` raises `KeyError`. The relay section proves each refusal. Guard markers (`kit/scripts/guards.py`) on the host
equality, the port check, the `is_global` check and the method check prove that the `egress` section bites, and a marker
on `check` proves that o6 bites. `box_cmd` is one `return`, so a marker there would bite trivially; the `KeyError` case and
the pinned prefix guard it instead. The live probe is rerun on every CLI or engine upgrade.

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
  - `CONNECT allowed.test:22` and `CONNECT allowed.test:0443` get 403 `port`;
  - a head holding a non-ASCII byte gets 400;
  - `CONNECT 160.79.104.10:443` and `CONNECT [::1]:443` get 403 `invalid host`;
  - `CONNECT allowed.test.evil.test:443` and `CONNECT xallowed.test:443` get 403;
  - `GET http://allowed.test/` gets 405;
  - a 9 KiB head and a head not sent within the timeout get 400;
  - the 33rd tunnel gets 503.

  For `CONNECT ALLOWED.TEST.:443`, the reply is 200, `connect` was called with `("allowed.test", 443)`, and 64 KiB of
  random bytes go through the tunnel and come back unchanged. A resolver that returns only `10.0.0.1` gets 403
  `non-global address`. A resolver that returns `10.0.0.1`, then a global address whose connect fails, then a second global
  address gets a tunnel to the second global address, and `10.0.0.1` is never tried. The log lines parse as JSON, and a host
  holding `\x1b` is logged as `(invalid)`.
- `container.sh` (o6):
  - the box prefix now carries `--network specter-<run>-net`, the two `disable_ipv6` sysctls and the three variables, and
    holds no `bridge`;
  - the offline "container green" run (`plat=None`) makes the network and the relay like a platform run would;
  - `box_cmd` with a box dict lacking `network` (or `proxy`) raises `KeyError`;
  - the relay argv is pinned: its mounts (the relay file from the Foreman's own `orchestrator/container/`), its limits, its
    label, `--sysctl net.ipv4.ip_forward=0`, no `-e` of the token;
  - `network create` carries `--internal`, the `inhibit_ipv4` option and the label, and comes before the relay;
    `network connect bridge` comes after;
  - the record parser sets apart the relay's `run -d` record and the `network` records before it checks the boxes;
  - three failure modes, through fake-docker switch files (`$FAKE_DOCKER_LOG.egress-fail`, `.egress-noready`,
    `.egress-down`, `.egress-refused`), since `egress.py`'s docker client gets no test environment, like the gates'
    client: the relay never starts, it is never ready, and `inspect` says it is gone before the reviewer. Each halts `infra`, the dispatch count stays unchanged, and the journal ends with the relay
    killed and the network removed;
  - a planted refused line gives the `egress` event;
  - a symlinked log gives a `warning`.
- `config.sh` (o1): every bad `egress_allow` form in [REQ-V120-02] exits 2 naming it.
- o6's gate-container assertion and the o7 section unedited ([REQ-V120-06]).

Live, by hand: `tests/live/egress/probe.sh` (task 4) on the factory host, with the built box image and the token in the
shell. It uses `egress.start` and `specter_run.box_cmd` (the probe's commands replace the runner `cmd`), so it tests the
production argv. Checks, each one dated line:

- `curl -sS -o /dev/null -w '%{http_code}' https://api.anthropic.com/` returns an HTTP code (reachable);
- `curl https://example.com/` gets the relay's 403;
- `curl --noproxy '*' https://1.1.1.1/`, the VM gateway (192.168.5.2) and the run network's own gateway all fail to
  connect (curl rc 7; a banner or any HTTP reply is a fail). The gateway is read from `docker network inspect`, or is the
  subnet's `.1` when that field is empty or not an address (under `inhibit_ipv4` it reads `invalid IP`), on ports 22 and
  2375;
- `cat /proc/sys/net/ipv6/conf/eth0/disable_ipv6` prints `1`, and an ICMPv6 echo to `ff02::1%eth0` fails or gets no
  reply (`ping -6 -c1 -W2 ff02::1%eth0` where the image has `ping`, else the Python datagram socket of the pre-check);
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

Added after review on 2026-12-02 (blocker B2), open only if task 3's pre-check fails:

| # | Question | Options | Recommended |
|---|---|---|---|
| O8 | `inhibit_ipv4` refused, or the gateway still answers | (a) a VM firewall rule dropping INPUT from a reserved egress subnet (`colima ssh`, re-applied after `colima delete`), the run networks made from that subnet; (b) stop and rethink | **(a)**, written down in the README as a one-time host step with a live-probe check, because a box that can reach the VM's sshd is not fenced |

## Spec and doc impact

- `orchestrator/README.md`, "Container runtime": the box prefix in step 4, the relay in a new step, and the "Not isolated"
  paragraph's egress sentence (task 3).
- `docs/guardrails.md`: section 1's box row and the box-token row lose their #131 gap, a relay row is added, and the
  known-gaps row is closed with the probe's date (task 4).
- `.specs/features/v090-orchestrator/design.md`, the #131 verdict: one line pointing here once task 4 is done.
- `docs/overview/` roadmap at the next release (owner: the release).
