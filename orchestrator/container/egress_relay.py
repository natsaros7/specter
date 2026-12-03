"""The box egress relay (v120): a CONNECT-only allowlist proxy. Python 3.8+, stdlib only, one file, run as `python3 -I`.

A box reaches the network only through this relay. It reads one request head, lets `CONNECT <allowed name>:443` through
as a byte-exact tunnel (no TLS termination) and refuses everything else. Only the normalised name is resolved, logged and
connected, always on the constant 443, and only to global addresses.

Replies: 200 tunnel, 400 bad head, 403 refused host or port, 405 not CONNECT, 502 resolve or connect failed, 503 too many
tunnels. Log: one JSON line per decision {ts, verdict (ready|allow|deny|error), host, port, reason}.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import ipaddress
import json
import os
import re
import select
import socket
import socketserver
import threading
import time

HEAD_MAX = 8192
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
NAME = re.compile(rf"(?:{LABEL}\.)+[a-z]{{1,63}}", re.A)
REPLY = {200: "Connection established", 400: "Bad Request", 403: "Forbidden", 405: "Method Not Allowed",
         502: "Bad Gateway", 503: "Service Unavailable"}


def name_ok(name):
    """A lowercase DNS name of at least two labels with an alphabetic last label: no IP literal, no single label."""
    return len(name) <= 253 and bool(NAME.fullmatch(name))


def _global(addr):
    try:  # IPv4 only: is_global is True for NAT64, site-local and v4-compatible IPv6 forms of loopback and private addresses
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return ip.version == 4 and ip.is_global and not ip.is_multicast


def _dial(name, port, addr):
    return socket.create_connection((addr, port), timeout=10)


def _resolve(name, port):
    return [ai[4][0] for ai in socket.getaddrinfo(name, port, family=socket.AF_INET, type=socket.SOCK_STREAM)]


def _tunnel(a, b, idle_s):
    a.settimeout(idle_s); b.settimeout(idle_s)  # a stalled peer fails sendall too, so idle ends the tunnel either way
    try:
        while True:
            ready, _, _ = select.select([a, b], [], [], idle_s)
            if not ready:
                return
            for s in ready:
                data = s.recv(65536)
                if not data:
                    return
                (b if s is a else a).sendall(data)
    except OSError:
        return


def serve(port, allow, log, connect=None, resolve=None, max_tunnels=32, idle_s=900, head_s=10, deny_max=1000):
    """Bind, write the ready line, return the server; the caller runs serve_forever(). `connect(name, port, addr)` and
    `resolve(name, port) -> [addr]` are injectable for the selftest. After `deny_max` deny lines one `log capped` deny is written
    and no more: a hostile box cannot fill the disk with refusals (one client wrote ~130 KB/s)."""
    connect, resolve, allow = connect or _dial, resolve or _resolve, set(allow)
    fd, lock, open_now = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o644), threading.Lock(), [0]
    denied = [0]

    def note(verdict, host, port_text, reason):
        with lock:
            if verdict == "deny":
                if denied[0] > deny_max:  # guard: ORCH_SELFTEST_ONLY=egress
                    return
                denied[0] += 1
                if denied[0] > deny_max:
                    host, port_text, reason = "(invalid)", "", "log capped"
            line = json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "verdict": verdict, "host": host,
                               "port": str(port_text)[:16], "reason": reason}) + "\n"
            os.write(fd, line.encode())

    def read_head(c):
        end, buf = time.monotonic() + head_s, b""
        while b"\r\n\r\n" not in buf and len(buf) <= HEAD_MAX:
            c.settimeout(max(end - time.monotonic(), 0.001))
            try:
                data = c.recv(HEAD_MAX)
            except OSError:
                return None
            if not data:
                return None
            buf += data
        head, _, rest = buf.partition(b"\r\n\r\n")
        return (head, rest) if len(head) < HEAD_MAX else None

    class Handler(socketserver.BaseRequestHandler):
        def refuse(self, code, host, port_text, reason, verdict="deny"):
            note(verdict, host, port_text, reason)
            self.request.sendall(f"HTTP/1.1 {code} {REPLY[code]}\r\nConnection: close\r\n\r\n".encode())

        def handle(self):
            c, up, held = self.request, None, False
            try:
                got = read_head(c)
                try:
                    line = got[0].decode("ascii").split("\r\n")[0].split(" ") if got else None  # strict ASCII
                except UnicodeDecodeError:
                    line = None
                if not line or len(line) != 3 or not line[2].startswith("HTTP/"):
                    return self.refuse(400, "(invalid)", "", "bad head")
                if line[0] != "CONNECT":  # guard: ORCH_SELFTEST_ONLY=egress
                    return self.refuse(405, "(invalid)", "", "method")
                host, _, port_text = line[1].rpartition(":")
                host = host[:-1] if host.endswith(".") else host
                host = host.lower()
                if not name_ok(host):
                    return self.refuse(403, "(invalid)", port_text, "invalid host")
                if host not in allow:  # guard: ORCH_SELFTEST_ONLY=egress
                    return self.refuse(403, host, port_text, "not allowed")
                if port_text != "443":  # guard: ORCH_SELFTEST_ONLY=egress
                    return self.refuse(403, host, port_text, "port")
                with lock:
                    held = open_now[0] < max_tunnels
                    open_now[0] += held
                if not held:
                    return self.refuse(503, host, 443, "too many tunnels")
                try:
                    addrs = resolve(host + ".", 443)  # absolute: glibc never applies the resolv.conf search list
                except (OSError, ValueError):  # ValueError: getaddrinfo cannot encode the name
                    return self.refuse(502, host, 443, "resolve failed", "error")
                use = []
                for a in addrs:
                    if not _global(a):  # guard: ORCH_SELFTEST_ONLY=egress
                        continue
                    use.append(a)
                if not use:
                    return self.refuse(403, host, 443, "non-global address")
                for a in use:
                    try:
                        up = connect(host, 443, a)
                        break
                    except OSError:
                        continue
                if up is None:
                    return self.refuse(502, host, 443, "connect failed", "error")
                note("allow", host, 443, "ok")
                c.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                if got[1]:
                    up.sendall(got[1])
                _tunnel(c, up, idle_s)
            except OSError:
                pass
            finally:
                if held:
                    with lock:
                        open_now[0] -= 1
                for s in (up, c):
                    if s:
                        s.close()

    # shortcut: connections still sending their head are not capped by max_tunnels, so a flood can deny this run's egress;
    # upgrade: a BoundedSemaphore in process_request if seen in a run
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address, daemon_threads = True, True

    srv = Server(("0.0.0.0", port), Handler)
    note("ready", "", srv.server_address[1], "ready")
    return srv


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=3128)
    ap.add_argument("--log", required=True)
    ap.add_argument("--allow", nargs="+", required=True, metavar="NAME")
    args = ap.parse_args()
    serve(args.port, args.allow, args.log).serve_forever()


if __name__ == "__main__":
    main()
