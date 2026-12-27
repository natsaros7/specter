# Live probe of the box egress allowlist

Proves on the factory host that a box reaches only `api.anthropic.com`, through the relay, and nothing else: no other host,
no direct IP, no VM or run-network gateway, no external DNS, no IPv6. Spec: `.specs/features/v120-box-egress/`
([REQ-V120-07], design "Tests", live). An agent runs it, not a gate.

## Run it (an agent, on the maintainer's OK)

```
docker image inspect specter-box:0.2 >/dev/null     # built per orchestrator/README.md "Container runtime", step 1
export CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s specter-factory-claude -w)   # macOS
export CLAUDE_CODE_OAUTH_TOKEN=$(cat ~/.specter-keys/claude-token)                         # Linux: a 600 file
sh tests/live/egress/probe.sh > ~/probe-$(date -u +%Y%m%d).txt 2>&1; echo "rc=$?"
```

It takes about 10 seconds. Exit 0 means every check passed. Exit 1 means a check failed, or the probe crashed (read the
traceback). Exit 2 means a precondition is missing: the token, the docker CLI or the image. It builds the network, relay and box argv with the orchestrator's own
`egress.start` and `core.box_cmd`, so it tests the production argv. Each check runs in a fresh box that mounts only an empty folder (as in
production, a box never sees the relay log), and prints one dated `PASS` or `FAIL` line. The first line names the probe's git revision (`-dirty` if the tree had changes). The run's relay log and journal stay in `~/.specter-run/probe.*/` as evidence. Its relay,
network and boxes are removed by name at the end, SIGTERM included.

## The checks

| Check | Pass |
|---|---|
| `https://api.anthropic.com/` through the relay | curl rc 0 and an HTTP code |
| `https://example.com/` through the relay | the relay's `403` to the CONNECT |
| Direct `https://1.1.1.1/`, VM gateway `192.168.5.2` on ports 22 and 2375 (no proxy) | curl rc 7 (could not connect) |
| The run network has no gateway address (`network inspect`), and its `.1` is the relay | both; the line names the relay's IP and MAC |
| The run network's `.1` on ports 22 and 2375 | curl rc 7 |
| Port scan of `.1`, `192.168.5.2` and `172.17.0.1` (the default bridge): ports 1-1024, 2375, 2376, 3128, 5000, 8080 | every port refused or unreachable, except 3128 when `.1` is the relay; per-host outcome counts and the ARP table are printed |
| `/proc/sys/net/ipv6/conf/eth0/disable_ipv6` | `1` |
| ICMPv6 echo to `ff02::1` on eth0's interface index | the box prints `SENDFAIL 99`, `SENDFAIL 101`, `NOREPLY` or `NOSOCKET 97` (no IPv6 in the kernel); anything else fails, `SENDFAIL 22` (the send never targeted eth0) and a missing python included |
| `getent hosts example.com` | rc 2 (not found) |
| `claude -p 'reply ok'` | rc 0 |
| The relay log | only `api.anthropic.com` allowed |
| `docker kill` of the relay (rc 0), then from a fresh box: the API through the proxy, and 1.1.1.1 direct | proxy: curl rc 5 or 7; direct: rc 7 (a 28 or a TLS error means something answered) |

A curl rc 28 (timeout) is a **fail**, not a pass. A timeout means something swallowed the packets without refusing them,
and that can hide a listener behind a filter. The port scan treats a timed-out port the same way. Rerun it, and if the
timeout repeats, read the scan line for the port and raise it on #131.

## After the run

The dated output goes into `docs/evals/<date>-box-egress.md`, with the engine version from the first line. If every check
passed, `docs/guardrails.md` closes the #131 gaps, and v120 task 4 and the feature's Status become `Done` (tasks.md task 4).
