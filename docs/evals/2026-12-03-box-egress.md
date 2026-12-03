# Box egress live probe: 2026-12-03

v120 task 4, [REQ-V120-07], #131. Hand-run on the factory host (macOS, Colima, engine 29.5.2, image `specter-box:0.2`)
by the controller at the maintainer's request, from branch `test/egress-probe` (PR #295) on main 337ad27, which has the
relay wired in (#293). Command: `sh tests/live/egress/probe.sh` with the box token from the keychain. **Result: rc 0, 14 of
14 checks passed.** The journal holds no cleanup warning: the relay and network were removed by name.

## Output

```
probe probe-20261203T064543-42139: engine 29.5.2, image specter-box:0.2, work /Users/nikolaos.atsaros/.specter-run/probe.FanAfF
2026-12-03T06:45:44Z PASS api reachable through the relay: rc=0 http_code=404
2026-12-03T06:45:44Z PASS example.com refused by the relay: rc=56 connect_code=403curl: (56) CONNECT tunnel failed, response 403
2026-12-03T06:45:46Z PASS direct IP 1.1.1.1 fails to connect: curl rc=7 curl: (7) Failed to connect to 1.1.1.1 port 443 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T06:45:46Z PASS VM gateway 192.168.5.2:22 fails to connect: curl rc=7 curl: (7) Failed to connect to 192.168.5.2 port 22 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T06:45:46Z PASS VM gateway 192.168.5.2:2375 fails to connect: curl rc=7 curl: (7) Failed to connect to 192.168.5.2 port 2375 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T06:45:46Z PASS run network gateway 172.22.0.1:22 fails to connect: curl rc=7 curl: (7) Failed to connect to 172.22.0.1 port 22 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T06:45:46Z PASS run network gateway 172.22.0.1:2375 fails to connect: curl rc=7 curl: (7) Failed to connect to 172.22.0.1 port 2375 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T06:45:47Z PASS port scan of 172.22.0.1 and 192.168.5.2 (1-1024, 2375, 2376, 5000, 8080): scanned 2056 not closed: none | 172.22.0.1       0x1         0x2         fa:40:de:4d:1e:bc     *        eth0
2026-12-03T06:45:47Z PASS IPv6 off on eth0: disable_ipv6=1
2026-12-03T06:45:47Z PASS ICMPv6 echo to ff02::1%eth0 fails: Traceback (most recent call last): |   File "<string>", line 1, in <module> | OSError: [Errno 22] Invalid argument
2026-12-03T06:45:47Z PASS external DNS (example.com) fails: rc=2 
2026-12-03T06:45:50Z PASS claude -p completes: rc=0 'ok'
2026-12-03T06:45:50Z PASS relay log allows only api.anthropic.com: allowed=['api.anthropic.com']
2026-12-03T06:45:50Z PASS with the relay killed, the API is unreachable: curl rc=5 curl: (5) Could not resolve proxy: specter-probe-20261203T064543-42139-egress | rc=5
probe probe-20261203T064543-42139: all checks passed
```

## Reading it

| Check | What the output shows |
|---|---|
| API through the relay | `api.anthropic.com` answered (HTTP 404 on `/`, so the TLS tunnel works end to end) |
| example.com | the relay refused the CONNECT with 403 |
| Direct IP, VM gateway, run-network gateway | every connect failed at once (curl rc 7, "after 0 ms"); none timed out |
| Port scan | 2056 connects (2 hosts × 1028 ports), all refused or unreachable, in about 1 s |
| IPv6 | `disable_ipv6=1` on `eth0`; the ICMPv6 send to `ff02::1%eth0` fails with `EINVAL` (no IPv6 on the interface; the 2026-12-02 pre-check saw `Errno 99` for the same reason) |
| DNS | `getent hosts example.com` rc 2: the internal network has no external resolver |
| `claude -p` | rc 0, replied `ok` through the relay |
| Relay log | only `api.anthropic.com` allowed |
| Relay killed | the box cannot even resolve the proxy name (curl rc 5): with the relay gone a box reaches nothing |

## Notes and limits

- **The run network's gateway `172.22.0.1` answers at layer 2.** The box's ARP table has a complete entry for it
  (`fa:40:de:4d:1e:bc`), even with `inhibit_ipv4`. Every TCP connect to it was refused immediately, on all 1028 ports, so
  nothing on it accepts TCP. The bridge address is gone, but something still answers ARP for `.1`, and the refusals
  probably come from the VM's netfilter. TCP to it is closed.
- **UDP was not probed.** The scan and the curl checks are TCP only. A UDP listener in the VM (for example on port 53 or
  123), reached through the layer-2 path above, is untested. Logged on #294 as a probe extension.
- One run on one engine version. A Docker or Colima upgrade can change the internal-network rules; rerun the probe after
  one (tests/live/egress/README.md).

## What to fix next

- Extend the probe with a UDP check of the gateway (#294).
