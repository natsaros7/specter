# Box egress live probe: 2026-12-03

v120 task 4, [REQ-V120-07], #131. Run on the factory host (macOS, Colima, engine 29.5.2, image `specter-box:0.2`) by the
controller at the maintainer's request (2026-12-03, "you do it please"), from probe revision 457bb7e (PR #295, clean tree)
on main 337ad27, which has the relay wired in (#293). Command: `sh tests/live/egress/probe.sh` with the box token from the keychain. **Result: rc 0, 16 of 16 checks
passed** in about 9 s. The journal holds no cleanup warning: the relay, the network and every box were removed by name.

## Output

```
probe probe-20261203T072436-76722: revision v0.12.0-420-g457bb7e, engine 29.5.2, image specter-box:0.2, work /Users/nikolaos.atsaros/.specter-run/probe.k6fKiB
2026-12-03T07:24:37Z PASS run network has no gateway address; its .1 is the relay: inspect gateway=None; .1=172.22.0.1; relay 172.22.0.1 e6:92:1e:d1:f8:ca
2026-12-03T07:24:37Z PASS api reachable through the relay: rc=0 http_code=404
2026-12-03T07:24:38Z PASS example.com refused by the relay: rc=56 connect_code=403curl: (56) CONNECT tunnel failed, response 403
2026-12-03T07:24:39Z PASS direct IP 1.1.1.1 fails to connect: curl rc=7 curl: (7) Failed to connect to 1.1.1.1 port 443 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T07:24:39Z PASS VM gateway 192.168.5.2:22 fails to connect: curl rc=7 curl: (7) Failed to connect to 192.168.5.2 port 22 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T07:24:39Z PASS VM gateway 192.168.5.2:2375 fails to connect: curl rc=7 curl: (7) Failed to connect to 192.168.5.2 port 2375 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T07:24:39Z PASS run network .1 (172.22.0.1):22 fails to connect: curl rc=7 curl: (7) Failed to connect to 172.22.0.1 port 22 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T07:24:40Z PASS run network .1 (172.22.0.1):2375 fails to connect: curl rc=7 curl: (7) Failed to connect to 172.22.0.1 port 2375 after 0 ms: Couldn't connect to server | rc=7
2026-12-03T07:24:40Z PASS port scan of 172.22.0.1, 192.168.5.2, 172.17.0.1 (1-1024, 2375, 2376, 3128, 5000, 8080): 172.22.0.1 {'refused': 1028, 'open': 1} | 192.168.5.2 {'netunreach': 1029} | 172.17.0.1 {'netunreach': 1029} | arp [['172.22.0.1', '0x1', '0x2', 'e6:92:1e:d1:f8:ca']] | scanned 3087 unexpected: none
2026-12-03T07:24:40Z PASS IPv6 off on eth0: disable_ipv6=1
2026-12-03T07:24:41Z PASS ICMPv6 echo to ff02::1%eth0 fails: rc=0 SENDFAIL 99
2026-12-03T07:24:41Z PASS external DNS (example.com) fails: rc=2 
2026-12-03T07:24:43Z PASS claude -p completes: rc=0 'ok'
2026-12-03T07:24:43Z PASS relay log allows only api.anthropic.com: allowed=['api.anthropic.com']
2026-12-03T07:24:44Z PASS with the relay killed, the API through the proxy is unreachable: kill rc=0 curl rc=5 curl: (5) Could not resolve proxy: specter-probe-20261203T072436-76722-egress | rc=5
2026-12-03T07:24:45Z PASS with the relay killed, direct IP 1.1.1.1 is unreachable: kill rc=0 curl rc=7 curl: (7) Failed to connect to 1.1.1.1 port 443 after 0 ms: Couldn't connect to server | rc=7
probe probe-20261203T072436-76722: all checks passed
```

## Reading it

| Check | What the output shows |
|---|---|
| Run network gateway | `network inspect` has no gateway address under `inhibit_ipv4`. The subnet's `.1` went to the first container, the relay (its MAC matches the box's only ARP entry). So the VM has no IPv4 address on the run network at all |
| API through the relay | `api.anthropic.com` answered (HTTP 404 on `/`), so the TLS tunnel works end to end |
| example.com | the relay refused the CONNECT with 403 |
| Direct IP, VM gateway, `.1` on 22 and 2375 | every connect failed at once with curl rc 7; none timed out |
| Port scan, 3 hosts × 1029 ports | the relay (`.1`): 1028 refused, only 3128 open (expected). `192.168.5.2` (the VM) and `172.17.0.1` (the default bridge gateway): `netunreach` on every port, so the box has no route to them |
| IPv6 | `disable_ipv6=1` on `eth0`; the ICMPv6 echo sent to `ff02::1` on eth0's interface index fails with errno 99 (`EADDRNOTAVAIL`: eth0 has no IPv6 source address), as in the 2026-12-02 pre-check |
| DNS | `getent hosts example.com` rc 2: the internal network has no external resolver |
| `claude -p` | rc 0, replied `ok` through the relay |
| Relay log | only `api.anthropic.com` allowed |
| Relay killed | `docker kill` rc 0; through the proxy: rc 5 (the proxy name no longer resolves); direct to 1.1.1.1: rc 7. With the relay gone, the API by proxy and the internet by IP are unreachable |

## History of this probe

A first run at 06:45Z with the first version of the probe also passed, 14 of 14. The adversarial review of PR #295 then
found four checks that could pass for the wrong reason:
- the ICMPv6 check passed on any failure, including "the test never ran";
- the relay-killed check passed on any curl failure;
- a box running at the moment of a SIGTERM was not removed;
- the probe could not tell whether `.1` was the VM bridge or the relay.

A second run at 07:12Z (16 of 16) fixed those, but its review found the ICMPv6 line still vacuous: the probe passed the
address as `("ff02::1%eth0", 0)`, and Python's 2-tuple form drops the `%eth0` scope, so the kernel refused the send with
`EINVAL` before it ever targeted eth0. That report also gave a made-up cause for the `EINVAL`. The run above sends with the
interface index and accepts only errno 99 or 101, or no reply. It also checks that the relay holds `.1`, checks the kill's
rc and a direct IP with the relay down, and prints its own revision. The first report read the ARP entry for `.1` as the VM
answering at layer 2. The later runs show that `.1` is the relay, so that note and its UDP follow-up are withdrawn.

## Limits

- One run on one engine version. A Docker or Colima upgrade can change how internal networks behave; rerun the probe
  after one (tests/live/egress/README.md).
- The relay on `.1` is reachable from the box on every port it listens on, by design. It listens only on 3128.
