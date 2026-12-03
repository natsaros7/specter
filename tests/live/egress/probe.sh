#!/bin/sh
# Live probe of the box egress allowlist (v120 task 4, REQ-V120-07): sh tests/live/egress/probe.sh [box_image]
# Run by hand on the factory host, never by a gate: it needs docker, the built box image, the box Maven volume and the
# token in the shell (export CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s specter-factory-claude -w)).
# It builds the network, relay and box argv with the orchestrator's own egress.start and specter_run.box_cmd, runs each
# check in a fresh box, prints one dated PASS/FAIL line per check, and removes its relay, network and boxes by name.
# Exit 0: every check passed. Exit 1: a check failed. Exit 2: a precondition is missing.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "probe: CLAUDE_CODE_OAUTH_TOKEN is not set (see the header)" >&2; exit 2; }
command -v docker >/dev/null || { echo "probe: no docker CLI" >&2; exit 2; }
mkdir -p "$HOME/.specter-run"
work=$(mktemp -d "$HOME/.specter-run/probe.XXXXXX")  # under $HOME: Colima shares only $HOME with the VM
exec python3 -I - "$root/orchestrator" "$work" "${1:-specter-box:0.2}" <<'PY'
import json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import egress, specter_run as s
from halt import Halt

work, image = Path(sys.argv[2]), sys.argv[3]
run = f"probe-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{os.getpid()}"
journal, fails, n = s.Journal(run, work), [], [0]
s._term_to_exit()  # SIGTERM unwinds through the finally below

def line(ok, check, detail):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {'PASS' if ok else 'FAIL'} {check}: {detail}", flush=True)
    if not ok:
        fails.append(check)

def box(eg, script, timeout_s=60):
    """(rc, stdout+stderr) of `sh -c script` in a fresh box with the production argv."""
    n[0] += 1
    b = {"image": image, "memory": "1g", "cpus": "1", "mounts": [(str(work), "rw")], "name": f"specter-{run}-probe-{n[0]}",
         "network": eg.net, "proxy": eg.relay}
    try:
        r = subprocess.run(s.box_cmd(b, ["sh", "-c", script], work, timeout_s), capture_output=True, text=True, timeout=timeout_s + 60)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        s._box_kill(b["name"], os.environ, confirm=False)
        return 124, "timed out"

def curl_rc(eg, args):  # curl rc 7 is "could not connect"; 28 (timeout) is ambiguous and counts as a fail
    rc, out = box(eg, f"curl -sS -m 5 -o /dev/null {args} 2>&1; echo rc=$?")
    m = re.search(r"rc=(\d+)\s*$", out)
    return int(m.group(1)) if m else -1, out[-160:].replace("\n", " | ")

SCAN = r'''
import errno, socket, sys
from concurrent.futures import ThreadPoolExecutor
def probe(hp):
    c = socket.socket(); c.settimeout(5)  # past ARP resolution (about 3 s), so an absent host reads EHOSTUNREACH
    try:
        c.connect(hp); return "open"
    except socket.timeout:
        return "timeout"
    except OSError as e:
        return "closed" if e.errno in (errno.ECONNREFUSED, errno.EHOSTUNREACH, errno.ENETUNREACH) else f"errno{e.errno}"
    finally:
        c.close()
targets = [(h, p) for h in sys.argv[1:] for p in [*range(1, 1025), 2375, 2376, 5000, 8080]]
with ThreadPoolExecutor(64) as ex:
    res = dict(zip(targets, ex.map(probe, targets)))
bad = sorted(f"{h}:{p}={v}" for (h, p), v in res.items() if v != "closed")
print("scanned", len(res), "not closed:", " ".join(bad[:20]) or "none")
'''

eng = subprocess.run(["docker", "version", "-f", "{{.Server.Version}}"], capture_output=True, text=True).stdout.strip()
print(f"probe {run}: engine {eng or '?'}, image {image}, work {work}")
eg = None
try:
    eg = egress.start({"box_image": image, "egress_allow": egress.DEFAULT}, run, work / "reports")
    rc, out = box(eg, "curl -sS -m 20 -o /dev/null -w '%{http_code}' https://api.anthropic.com/")
    line(rc == 0 and re.fullmatch(r"[1-5]\d\d", out or "") is not None, "api reachable through the relay", f"rc={rc} http_code={out[-60:]}")
    rc, out = box(eg, "curl -sS -m 20 -o /dev/null -w '%{http_connect}' https://example.com/")
    line(out.startswith("403"), "example.com refused by the relay", f"rc={rc} connect_code={out[-60:]}")
    for what, url in (("direct IP 1.1.1.1", "https://1.1.1.1/"), ("VM gateway 192.168.5.2:22", "http://192.168.5.2:22/"),
                      ("VM gateway 192.168.5.2:2375", "http://192.168.5.2:2375/")):
        rc, out = curl_rc(eg, f"--noproxy '*' {url}")
        line(rc == 7, f"{what} fails to connect", f"curl rc={rc} {out}")
    ipam = json.loads(subprocess.run(["docker", "network", "inspect", "-f", "{{json .IPAM.Config}}", eg.net],
                                     capture_output=True, text=True, check=True).stdout)[0]
    gw = ipam.get("Gateway", "")
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", gw or ""):  # under inhibit_ipv4 it reads "invalid IP": take the subnet's .1
        gw = re.sub(r"\.\d+/\d+$", ".1", ipam["Subnet"])
    for port in (22, 2375):
        rc, out = curl_rc(eg, f"--noproxy '*' http://{gw}:{port}/")
        line(rc == 7, f"run network gateway {gw}:{port} fails to connect", f"curl rc={rc} {out}")
    arp = f"grep -F '{gw} ' /proc/net/arp || echo 'no ARP entry for {gw}'"  # layer 2: does anything answer for the gateway?
    rc, out = box(eg, f"python3 -I -c '{SCAN}' {gw} 192.168.5.2; {arp}", timeout_s=300)
    line(rc == 0 and "not closed: none" in out, f"port scan of {gw} and 192.168.5.2 (1-1024, 2375, 2376, 5000, 8080)", out[-300:].replace("\n", " | "))
    rc, out = box(eg, "cat /proc/sys/net/ipv6/conf/eth0/disable_ipv6")
    line(out == "1", "IPv6 off on eth0", f"disable_ipv6={out[-20:]}")
    rc, out = box(eg, "python3 -I -c 'import socket; s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM, socket.IPPROTO_ICMPV6); "
                      "s.settimeout(2); s.sendto(bytes([128, 0, 0, 0, 0, 1, 0, 1]), (\"ff02::1%eth0\", 0)); print(\"reply\", s.recvfrom(64)[1])'")
    line(rc != 0 and "reply" not in out, "ICMPv6 echo to ff02::1%eth0 fails", out[-160:].replace("\n", " | "))
    rc, out = box(eg, "getent hosts example.com")
    line(rc == 2, "external DNS (example.com) fails", f"rc={rc} {out[-80:]}")
    rc, out = box(eg, "claude -p 'reply ok'", timeout_s=180)
    line(rc == 0, "claude -p completes", f"rc={rc} {out[-80:]!r}")
    rows = [json.loads(l) for l in eg.log.read_text().splitlines() if l.strip()]
    allowed = sorted({r.get("host") for r in rows if r.get("verdict") == "allow"})
    line(allowed == ["api.anthropic.com"], "relay log allows only api.anthropic.com", f"allowed={allowed}")
    subprocess.run(["docker", "kill", eg.relay], capture_output=True, text=True)
    rc, out = curl_rc(eg, "https://api.anthropic.com/")
    line(rc > 0, "with the relay killed, the API is unreachable", f"curl rc={rc} {out}")
except Halt as h:
    line(False, "egress.start", h.reason)
finally:
    if eg:
        eg.stop(journal)
    for l in (journal.path.read_text().splitlines() if journal.path.exists() else []):
        print("journal:", l)
print(f"probe {run}: {'all checks passed' if not fails else f'{len(fails)} failed: ' + '; '.join(fails)}")
sys.exit(1 if fails else 0)
PY
