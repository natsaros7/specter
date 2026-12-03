if sect egress "egress relay in process: allowlist, port, global addresses, byte-exact tunnel, statuses, log (v120)"; then
# No Docker, no network: the relay runs on loopback with an injected connect (to a local echo server) and resolve.
python3 -I - "$O" "$TMP" <<'PY' || fail "egress: the relay broke a rule above"
import json, os, socket, sys, threading
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1] + "/container")
import egress_relay as R

echo = socket.socket(); echo.bind(("127.0.0.1", 0)); echo.listen(8)
def _echo(c):
    while True:
        d = c.recv(65536)
        if not d:
            return c.close()
        c.sendall(d)
def _accept():
    while True:
        threading.Thread(target=_echo, args=(echo.accept()[0],), daemon=True).start()
threading.Thread(target=_accept, daemon=True).start()
calls, ADDRS, DOWN = [], ["8.8.8.8"], set()
def connect(name, port, addr):
    calls.append((name, port, addr))
    if addr in DOWN:
        raise OSError("down")
    return socket.create_connection(("127.0.0.1", echo.getsockname()[1]))
asked = []
def resolve(name, port):
    asked.append(name)
    if ADDRS is None:
        raise OSError("nxdomain")
    if ADDRS == "bad":
        raise UnicodeEncodeError("idna", "x", 0, 1, "label too long")
    return list(ADDRS)
n = [0]
def start(**kw):
    n[0] += 1
    log = f"{sys.argv[2]}/egress{n[0]}.jsonl"
    srv = R.serve(0, {"allowed.test"}, log, connect=connect, resolve=resolve, **kw)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1], log
def head(s):
    b = b""
    while b"\r\n\r\n" not in b:
        d = s.recv(4096)
        if not d:
            break
        b += d
    return b
def ask(port, raw, wait=True):
    s = socket.create_connection(("127.0.0.1", port)); s.settimeout(5); s.sendall(raw)
    b = head(s)
    if wait:
        s.close()
    return int(b.split(b" ")[1]), s
def last(log):
    return [json.loads(l) for l in open(log)][-1]
def refuse(port, log, raw, status, reason=None, host=None):
    before = len(calls)
    got, _ = ask(port, raw)
    assert got == status, (raw[:60], got, status)
    assert len(calls) == before, ("connect called for", raw[:60])
    row = last(log)
    assert reason is None or row["reason"] == reason, (raw[:60], row)
    assert host is None or row["host"] == host, (raw[:60], row)
def conn(t, v="HTTP/1.1"):
    return f"CONNECT {t} {v}\r\nHost: x\r\n\r\n".encode()

port, log = start()
assert json.loads(open(log).readline())["reason"] == "ready", "a ready line follows the bind"
refuse(port, log, conn("evil.test:443"), 403, "not allowed")
refuse(port, log, conn("allowed.test:22"), 403, "port")
refuse(port, log, conn("allowed.test:0443"), 403, "port")
refuse(port, log, conn("allowed.test:+443"), 403, "port")
refuse(port, log, conn("160.79.104.10:443"), 403, "invalid host")
refuse(port, log, conn("[::1]:443"), 403, "invalid host")
refuse(port, log, conn("allowed:443"), 403, "invalid host")
refuse(port, log, conn("allowed.test.evil.test:443"), 403)
refuse(port, log, conn("xallowed.test:443"), 403)
refuse(port, log, conn("a\x1bb.test:443"), 403, "invalid host", "(invalid)")
refuse(port, log, b"GET http://allowed.test/ HTTP/1.1\r\nHost: allowed.test\r\n\r\n", 405, "method")
refuse(port, log, "CONNECT allowed.test:443 HTTP/1.1\r\nX: é\r\n\r\n".encode(), 400, host="(invalid)")
refuse(port, log, b"CONNECT allowed.test:443 HTTP/1.1\r\nX: " + b"a" * 9000 + b"\r\n\r\n", 400)
ADDRS[:] = ["10.0.0.1", "192.168.5.2", "::1", "fe80::1%eth0"]
refuse(port, log, conn("allowed.test:443"), 403, "non-global address", "allowed.test")
# IPv4 only, no multicast: an IPv6 answer (even a global-looking or v4-embedded one) and a multicast one are never dialled
for bad in (["2001:4860:4860::8888"], ["64:ff9b::7f00:1", "fec0::1", "::127.0.0.1"], ["224.0.0.1"]):
    ADDRS[:] = bad
    refuse(port, log, conn("allowed.test:443"), 403, "non-global address", "allowed.test")
# a resolver error that is not an OSError (a label getaddrinfo cannot encode) is a 502, not a traceback
ADDRS = "bad"; before = len(calls); got, _ = ask(port, conn("allowed.test:443")); assert got == 502 and len(calls) == before, got
assert last(log)["verdict"] == "error", last(log)
ADDRS = ["10.0.0.1"]
# a connect failure is a 502, and still the non-global address is never tried
ADDRS = ["10.0.0.1", "8.8.8.8"]; DOWN.add("8.8.8.8")
before = len(calls); got, _ = ask(port, conn("allowed.test:443")); assert got == 502, got
assert [c[2] for c in calls[before:]] == ["8.8.8.8"], calls[before:]
ADDRS = None; before = len(calls); got, _ = ask(port, conn("allowed.test:443")); assert got == 502 and len(calls) == before
# the address order: the non-global one is never tried, the failing global one is skipped, the next one carries the tunnel
ADDRS = ["10.0.0.1", "8.8.8.8", "1.1.1.1"]; before = len(calls)
got, s = ask(port, conn("allowed.test:443"), wait=False); assert got == 200, got
assert [c[2] for c in calls[before:]] == ["8.8.8.8", "1.1.1.1"], calls[before:]
s.close()
# the tunnel: the name is normalised and connected on the constant 443, and 64 KiB come back unchanged
before = len(calls)
got, s = ask(port, conn("ALLOWED.TEST.:443"), wait=False); assert got == 200, got
assert calls[before][:2] == ("allowed.test", 443), calls[before]
assert asked[-1] == "allowed.test.", ("the resolver gets the absolute name", asked[-1])
blob = os.urandom(65536); s.sendall(blob); back = b""
while len(back) < len(blob):
    d = s.recv(65536); assert d, "tunnel closed early"; back += d
assert back == blob, "tunnel is not byte-exact"
s.close()
rows = [json.loads(l) for l in open(log)]
assert all(set(r) == {"ts", "verdict", "host", "port", "reason"} for r in rows), rows[:2]
assert rows[-1]["verdict"] == "allow" and rows[-1]["host"] == "allowed.test", rows[-1]
# a head not sent within head_s is a 400; a tunnel past max_tunnels is a 503
p2, l2 = start(head_s=0.3)
s = socket.create_connection(("127.0.0.1", p2)); s.settimeout(5); s.sendall(b"CONNECT allowed")
assert head(s).startswith(b"HTTP/1.1 400"), "a slow head must get 400"; s.close()
ADDRS = ["8.8.8.8"]; DOWN.clear()
p3, l3 = start(max_tunnels=1)
got, held = ask(p3, conn("allowed.test:443"), wait=False); assert got == 200
refuse(p3, l3, conn("allowed.test:443"), 503)
held.close()
# A3: the deny lines per run are capped; one final "log capped" line, then no more denies, while other verdicts still log
p4, l4 = start(deny_max=5)
for _ in range(9):
    ask(p4, conn("evil.test:443"))
denies = [r for r in map(json.loads, open(l4)) if r["verdict"] == "deny"]
assert len(denies) == 6 and denies[-1]["reason"] == "log capped" and denies[-1]["host"] == "(invalid)", denies
assert all(r["reason"] == "not allowed" for r in denies[:5]), denies
got, s = ask(p4, conn("allowed.test:443"), wait=False); assert got == 200, "a capped log still serves allowed hosts"
s.close()
assert last(l4)["verdict"] == "allow" and sum(r["verdict"] == "deny" for r in map(json.loads, open(l4))) == 6
PY
fi
