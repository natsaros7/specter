#!/bin/sh
# Live probe of the box egress allowlist (v120 task 4, REQ-V120-07): sh tests/live/egress/probe.sh [box_image]
# Run by hand on the factory host, never by a gate; needs docker, the box image and the box token (tests/live/egress/README.md).
# Builds the network, relay and box argv with egress.start and box_cmd, prints one dated PASS/FAIL line per check in a fresh
# box, and removes its relay, network and boxes by name.
# Exit 0: every check passed. Exit 1: a check failed, or the probe crashed (read the traceback). Exit 2: a precondition.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
image=${1:-specter-box:0.2}
[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "probe: CLAUDE_CODE_OAUTH_TOKEN is not set (see the header)" >&2; exit 2; }
command -v docker >/dev/null || { echo "probe: no docker CLI" >&2; exit 2; }
docker image inspect "$image" >/dev/null 2>&1 || { echo "probe: image $image not found (orchestrator/README.md, step 1)" >&2; exit 2; }
mkdir -p "$HOME/.specter-run"
work=$(mktemp -d "$HOME/.specter-run/probe.XXXXXX")  # under $HOME: Colima shares only $HOME with the VM
exec python3 -I - "$root/orchestrator" "$work" "$image" <<'PY'
import json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import egress, specter_run as s
from halt import Halt
work, image = Path(sys.argv[2]), sys.argv[3]
boxdir = work / "box"  # the only mount: boxes never see the relay log or the journal, as in production
run = f"probe-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{os.getpid()}"
journal, fails, n, live = s.Journal(run, work), [], [0], [None]
boxdir.mkdir()
s._term_to_exit()  # SIGTERM unwinds through the finally below
def line(ok, check, detail):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {'PASS' if ok else 'FAIL'} {check}: {detail}", flush=True)
    fails.extend([] if ok else [check])
def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=60)
def box(eg, cmd, timeout_s=60):
    """(rc, stdout+stderr) of cmd (argv, or a string for `sh -c`) in a fresh box with the production argv."""
    n[0] += 1
    b = {"image": image, "memory": "1g", "cpus": "1", "mounts": [(str(boxdir), "rw")], "name": f"specter-{run}-probe-{n[0]}",
         "network": eg.net, "proxy": eg.relay}
    live[0] = b["name"]
    try:
        argv = s.box_cmd(b, ["sh", "-c", cmd] if isinstance(cmd, str) else cmd, boxdir, timeout_s)
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout_s + 60)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    finally:
        s._box_kill(b["name"], os.environ, confirm=False)  # a no-op when --rm already removed it
        live[0] = None
def curl_rc(eg, args):  # curl rc 7 is "could not connect"; 28 (timeout) is ambiguous and counts as a fail
    rc, out = box(eg, f"curl -sS -m 5 -o /dev/null {args} 2>&1; echo rc=$?")
    m = re.search(r"rc=(\d+)\s*$", out)
    return int(m.group(1)) if m else -1, out[-160:].replace("\n", " | ")
NPORTS = 1029  # SCAN's list below: 1-1024, 2375, 2376, 3128, 5000, 8080
SCAN = r'''
import errno, socket, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
NAMES = {errno.ECONNREFUSED: "refused", errno.EHOSTUNREACH: "hostunreach", errno.ENETUNREACH: "netunreach"}
def probe(hp):
    c = socket.socket(); c.settimeout(5)  # past ARP resolution (about 3 s), so an absent host reads EHOSTUNREACH
    try:
        c.connect(hp); return "open"
    except socket.timeout:
        return "timeout"
    except OSError as e:
        return NAMES.get(e.errno, "errno%d" % e.errno)
    finally:
        c.close()
hosts, expect = [a for a in sys.argv[1:] if ":" not in a], set(a for a in sys.argv[1:] if ":" in a)
targets = [(h, p) for h in hosts for p in [*range(1, 1025), 2375, 2376, 3128, 5000, 8080]]
with ThreadPoolExecutor(64) as ex:
    res = dict(zip(targets, ex.map(probe, targets)))
for h in hosts:
    print(h, dict(Counter(v for (x, _), v in res.items() if x == h)))
bad = sorted("%s:%d=%s" % (h, p, v) for (h, p), v in res.items() if v not in NAMES.values() and "%s:%d" % (h, p) not in expect)
print("arp", [l.split()[:4] for l in open("/proc/net/arp").read().splitlines()[1:]])
print("scanned", len(res), "unexpected:", " ".join(bad[:20]) or "none")
'''
ICMP = r'''
import socket
try:  # a 4-tuple: a 2-tuple drops the %eth0 scope, so the kernel would refuse the send before it reaches eth0 (EINVAL)
    idx, s = socket.if_nametoindex("eth0"), socket.socket(socket.AF_INET6, socket.SOCK_DGRAM, socket.IPPROTO_ICMPV6)
except OSError as e:
    raise SystemExit(print("NOSOCKET", e.errno))
s.settimeout(2)
try:
    s.sendto(bytes([128, 0, 0, 0, 0, 1, 0, 1]), ("ff02::1", 0, 0, idx))
except OSError as e:
    raise SystemExit(print("SENDFAIL", e.errno))
try:
    print("REPLY", s.recvfrom(64)[1])
except socket.timeout:
    print("NOREPLY")
'''
eng = docker("version", "-f", "{{.Server.Version}}").stdout.strip()
rev = subprocess.run(["git", "-C", str(Path(sys.argv[1]).parent), "describe", "--always", "--dirty"], capture_output=True,
                     text=True).stdout.strip()
print(f"probe {run}: revision {rev or '?'}, engine {eng or '?'}, image {image}, work {str(work).replace(str(Path.home()), "~", 1)}")
eg = None
try:
    eg = egress.start({"box_image": image, "egress_allow": egress.DEFAULT}, run, work / "reports")
    ipam = json.loads(docker("network", "inspect", "-f", "{{json .IPAM.Config}}", eg.net).stdout)[0]
    nets = json.loads(docker("inspect", "-f", "{{json .NetworkSettings.Networks}}", eg.relay).stdout)
    rip, rmac = nets[eg.net]["IPAddress"], nets[eg.net]["MacAddress"]
    nogw = not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ipam.get("Gateway") or "")  # inhibit_ipv4: absent or "invalid IP"
    gw = re.sub(r"\.\d+/\d+$", ".1", ipam["Subnet"]) if nogw else ipam["Gateway"]
    line(nogw and gw == rip, "run network has no gateway address; its .1 is the relay",
         f"inspect gateway={ipam.get('Gateway')!r}; .1={gw}; relay {rip} {rmac}")
    rc, out = box(eg, ["curl", "-sS", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}", "https://api.anthropic.com/"])
    line(rc == 0 and re.fullmatch(r"[1-5]\d\d", out or "") is not None, "api reachable through the relay", f"rc={rc} http_code={out[-60:]}")
    rc, out = box(eg, ["curl", "-sS", "-m", "20", "-o", "/dev/null", "-w", "%{http_connect}", "https://example.com/"])
    line(out.startswith("403"), "example.com refused by the relay", f"rc={rc} connect_code={out[-60:]}")
    for what, url in (("direct IP 1.1.1.1", "https://1.1.1.1/"), ("VM gateway 192.168.5.2:22", "http://192.168.5.2:22/"),
                      ("VM gateway 192.168.5.2:2375", "http://192.168.5.2:2375/"),
                      (f"run network .1 ({gw}):22", f"http://{gw}:22/"), (f"run network .1 ({gw}):2375", f"http://{gw}:2375/")):
        rc, out = curl_rc(eg, f"--noproxy '*' {url}")
        line(rc == 7, f"{what} fails to connect", f"curl rc={rc} {out}")
    hosts = [gw, "192.168.5.2", "172.17.0.1"]  # the run network's .1, the VM, the default bridge's gateway
    rc, out = box(eg, ["python3", "-I", "-c", SCAN, *hosts, *([f"{rip}:3128"] if gw == rip else [])], timeout_s=300)
    ok = f"scanned {len(hosts) * NPORTS} unexpected: none" in out
    line(ok, f"port scan of {', '.join(hosts)} (1-1024, 2375, 2376, 3128, 5000, 8080)", out[-500:].replace("\n", " | "))
    rc, out = box(eg, "cat /proc/sys/net/ipv6/conf/eth0/disable_ipv6")
    line(out == "1", "IPv6 off on eth0", f"disable_ipv6={out[-20:]}")
    rc, out = box(eg, ["python3", "-I", "-c", ICMP])
    last = out.splitlines()[-1] if out else ""
    line(re.fullmatch(r"SENDFAIL (99|101)|NOREPLY|NOSOCKET 97", last) is not None, "ICMPv6 echo to ff02::1%eth0 fails", f"rc={rc} {last[-80:]}")
    rc, out = box(eg, "getent hosts example.com")
    line(rc == 2, "external DNS (example.com) fails", f"rc={rc} {out[-80:]}")
    rc, out = box(eg, ["claude", "-p", "reply ok"], timeout_s=180)
    line(rc == 0, "claude -p completes", f"rc={rc} {out[-80:]!r}")
    rows = [json.loads(l) for l in eg.log.read_text().splitlines() if l.strip()]
    allowed = sorted({r.get("host") for r in rows if r.get("verdict") == "allow"})
    line(allowed == ["api.anthropic.com"], "relay log allows only api.anthropic.com", f"allowed={allowed}")
    k = docker("kill", eg.relay)
    for what, args, want in (("the API through the proxy", "https://api.anthropic.com/", (5, 7)),
                             ("direct IP 1.1.1.1", "--noproxy '*' https://1.1.1.1/", (7,))):  # a 28 or a TLS error: something answered
        rc, out = curl_rc(eg, args)
        line(k.returncode == 0 and rc in want, f"with the relay killed, {what} is unreachable", f"kill rc={k.returncode} curl rc={rc} {out}")
except Halt as h:
    line(False, "egress.start", h.reason)
finally:
    try:
        live[0] and s._box_kill(live[0], os.environ)
    except RuntimeError as e:  # still remove the relay and network below
        print(f"probe: box {live[0]} not confirmed gone: {e}")
    if eg:
        eg.stop(journal)
    for l in (journal.path.read_text().splitlines() if journal.path.exists() else []):
        print("journal:", l)
print(f"probe {run}: {'all checks passed' if not fails else f'{len(fails)} failed: ' + '; '.join(fails)}")
sys.exit(1 if fails else 0)
PY
