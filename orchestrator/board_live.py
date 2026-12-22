"""specter_run.py serve: the control room (v370). The board rendered per request at http://127.0.0.1:<port>/, a version at /v
that the page polls to swap itself in place, a health snapshot (docker, containers, each live run's process and its agent's
latest calls), and STOP from the page. Stdlib only, loopback only; GET changes nothing; POST needs this start's token.
Journal, stream and docker text is untrusted: board_view escapes all of it."""
import hashlib
import hmac
import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import board
import board_model
import board_proc
import board_view
import core

PORT = 8765
HEALTH_S = 10  # docker is asked this often, in one thread, so a slow daemon never holds a page
QUIET_S = 600  # a live run with no journal line and no agent output this long reads quiet (REQ-V370-05)
TOOLS = 5
CLIP = 120
TAIL = 512_000  # stream-json lines carry whole tool results: the latest calls are read from the file's tail only
TARGET = ("file_path", "path", "pattern", "command", "url", "description", "prompt")  # what a call is about, first found wins
FORM_MAX = 4096


def clip(v, n=CLIP):
    v = " ".join(str(v).split())
    return v if len(v) <= n else v[:n - 1] + "…"


# --- health (REQ-V370-05) ------------------------------------------------------------------------------------------------------

def _docker(args, env):
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=8, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        return None, clip(e, 200)
    return (r.stdout, None) if r.returncode == 0 else (None, clip(r.stderr or f"exit {r.returncode}", 200))


DOCKER_ENV = ("PATH", "HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG")  # what the docker CLI reads to find its daemon


def health(env=None):
    """The docker the server's environment names: its server version and running containers; None and the error when it fails."""
    env = env if env is not None else {k: os.environ[k] for k in DOCKER_ENV if k in os.environ}
    out, err = _docker(["version", "--format", "{{.Server.Version}}"], env)
    rows = []
    if out is not None:
        ps, err = _docker(["ps", "--format", "{{.Names}}\t{{.Image}}\t{{.RunningFor}}"], env)
        rows = [[clip(c, 80) for c in line.split("\t")[:3]] for line in (ps or "").splitlines() if line.count("\t") >= 2]
    where = env.get("DOCKER_HOST") or (f"context {env['DOCKER_CONTEXT']}" if env.get("DOCKER_CONTEXT") else "the current docker context")
    home = os.path.expanduser("~")
    where = where.replace(home, "~") if len(home) > 1 else where  # a screenshot names no home
    return {"docker": clip(out.strip(), 40) if out is not None and out.strip() else None, "error": err, "containers": rows, "at": time.time(),
            "endpoint": clip(where, 120)}


def tool_calls(path, n=TOOLS):
    """The last n tool calls of an agent's stream-json stdout: [name, target]. Only tool_use blocks are read, never a result."""
    try:
        with open(path, "rb") as f:
            size = f.seek(0, 2)
            f.seek(max(size - TAIL, 0))
            lines = f.read().decode("utf-8", "replace").splitlines()[1 if size > TAIL else 0:]  # a cut first line is dropped
    except OSError:
        return []
    work = str(Path(path).parent.parent)  # <work>/reports/<name>.stdout: a target reads relative to the run's checkout
    rel = lambda t: t.replace(work + "/base/", "").replace(work + "/", "")
    calls = []
    for line in lines:
        try:
            e = json.loads(line)
        except (ValueError, RecursionError):
            continue
        msg = e.get("message") if isinstance(e, dict) and e.get("type") == "assistant" else None
        content = msg.get("content") if isinstance(msg, dict) else None
        for b in content if isinstance(content, list) else ():
            if isinstance(b, dict) and b.get("type") == "tool_use":
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                calls.append([clip(b.get("name"), 40), clip(rel(next((inp[k] for k in TARGET if isinstance(inp.get(k), str)), "")))])
    return calls[-n:]


def mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:  # a finished run's work dir goes away between the glob and the stat
        return None


def watch(state, r, now):
    """A live run's process, its last activity (journal or agent output) and its agent's latest calls."""
    m = board_proc.RUN_ID.fullmatch(r["id"])
    outs = sorted((t, p) for p in (Path(r["work"]).glob("reports/*.stdout") if r["work"] else ()) if (t := mtime(p)) is not None)
    mt = [t for t in (mtime(Path(state) / "journal" / f"{r['id']}.jsonl"), outs[-1][0] if outs else None) if t is not None]
    last = max(mt) if mt else r["start"]
    agent = next((s["role"] for s in r["steps"] if s["state"] == "live" and s["role"]), None)
    return {"id": r["id"], "feature": r["feature"], "n": r["n"], "pid": m[2] if m else None, "last": last,
            "quiet": last is not None and now - last > QUIET_S, "agent": agent, "out": outs[-1][1].name if outs else None,
            "tools": tool_calls(outs[-1][1]) if outs else []}


def model(state, now):
    """board.model plus what only the served page shows; organizer lanes need no watch: their task runs carry it."""
    b = board.model(state, now)
    return b, [watch(state, r, now) for r in b["live"]]


def version(state, snap, token):
    """Changes when a journal, a live agent's output, a run's process, STOP, the health snapshot, the minute (quiet, stale) or the
    server (its token: a tab left open across a restart swaps in the new form) changes. An idle poll costs stat and kill(pid, 0)."""
    state, h = Path(state), hashlib.sha256(f"{token}\0{int(time.time() // 60)}\n".encode())
    names = sorted((state / "journal").glob("*.jsonl"), reverse=True)[:board_model.MAX_FILES]
    for m in (board_proc.RUN_ID.fullmatch(j.stem) for j in names[:board_model.MAX_RUNS]):
        h.update(f"{m and board_proc.pid_alive(int(m[2]))}".encode())
    for p in names + [p for j in names[:board_model.MAX_RUNS] for p in (state / "work" / j.stem / "reports").glob("*.stdout")]:
        try:
            st = p.stat()
        except OSError:
            continue
        h.update(f"{p.name}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
    h.update(f"STOP={(state / 'STOP').exists()}\n".encode())
    h.update(json.dumps({k: v for k, v in snap.items() if k != "at"}, sort_keys=True).encode())
    return h.hexdigest()[:16]


def page(state, now, snap, token):
    v = version(state, snap, token)  # first: a line written during the render moves /v past this page, so it swaps again
    b, watches = model(state, now)
    serve = {"token": token, "v": v, "health": snap, "watch": watches, "stop": (Path(state) / "STOP").exists()}
    return board_view.render({**b, "serve": serve}), v


# --- the server (REQ-V370-04, REQ-V370-06) -----------------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "specter-control-room"
    sys_version = ""
    timeout = 10  # a half-sent request frees its thread

    def _foreign(self, post=False):
        """A rebound DNS name (Host), or another site's background request (Sec-Fetch-Site): it reads nothing and costs no render.
        A link the maintainer clicks elsewhere is a top-level navigation and loads the page; a POST must come from the page itself."""
        h = self.headers
        nav = not post and h.get("Sec-Fetch-Mode") == "navigate" and h.get("Sec-Fetch-Dest") == "document"
        return h.get("Host") not in self._origins() or not nav and h.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none")

    def log_message(self, fmt, *args):  # the log keeps STOP presses and errors only
        pass

    def _origins(self):
        port = self.server.server_address[1]
        return (f"127.0.0.1:{port}", f"localhost:{port}")

    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", headers=()):
        self.send_response(code)
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                     ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), *headers):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self._foreign():
            return self._send(403, b"forbidden\n")
        path, srv = self.path.split("?")[0], self.server
        if path == "/":
            html = page(srv.state, time.time(), srv.snap(), srv.token)[0]
            return self._send(200, html.encode(), "text/html; charset=utf-8", [("Content-Security-Policy", board_view.csp(True) + "; frame-ancestors 'none'")])
        if path == "/v":
            return self._send(200, version(srv.state, srv.snap(), srv.token).encode())
        return self._send(404, b"not found\n")

    def do_POST(self):
        path = self.path.split("?")[0]
        if path not in ("/stop", "/go"):
            return self._send(404, b"not found\n")
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= FORM_MAX:
            return self._send(413, b"too large\n")
        token = parse_qs(self.rfile.read(n).decode("ascii", "replace")).get("token", [""])[0]
        origin = self.headers.get("Origin")
        if (self._foreign(post=True) or (origin is not None and origin not in [f"http://{o}" for o in self._origins()])
                or not hmac.compare_digest(token.encode(), self.server.token.encode())):
            return self._send(403, b"forbidden\n")
        stop = Path(self.server.state) / "STOP"
        if path == "/stop":
            stop.write_text(f"set from the control room at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        else:
            stop.unlink(missing_ok=True)
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {path[1:]} from the page", file=sys.stderr, flush=True)
        return self._send(303, b"", headers=[("Location", "/")])


def make_server(state, port, snap):
    """Bound to the loopback address only; snap() returns the latest health snapshot."""
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    srv.state, srv.snap, srv.token = Path(state), snap, secrets.token_urlsafe(32)
    return srv


def serve(state, port):
    """Foreground: health in a thread, the pid file while serving. SIGTERM unwinds through the finally."""
    core._term_to_exit()
    state = Path(state)
    snap = {"value": {"docker": None, "error": "not checked yet", "containers": [], "at": None}}

    def loop():
        while True:
            try:
                snap["value"] = health()
            except Exception as e:  # noqa: BLE001 - a frozen snapshot would read as a healthy line; say what broke instead
                snap["value"] = {"docker": None, "error": clip(f"health check failed: {e}", 200), "containers": [], "at": time.time()}
            time.sleep(HEALTH_S)

    srv = make_server(state, port, lambda: snap["value"])
    threading.Thread(target=loop, daemon=True).start()
    pidfile = state / "serve.pid"
    board.write_file(pidfile, f"{os.getpid()} {srv.server_address[1]}\n")
    print(f"control room: http://127.0.0.1:{srv.server_address[1]}/ (pid {os.getpid()})", flush=True)
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
        if running(state, check_port=False) == (os.getpid(), srv.server_address[1]):
            pidfile.unlink(missing_ok=True)
    return 0


def ours(pid):
    """Whether pid runs `specter_run.py serve` (None when ps cannot say): a killed server's pid file may name a reused pid."""
    try:
        cmd = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, timeout=5, env=core.child_env()).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return "specter_run.py" in cmd and " serve" in cmd


def running(state, check_port=True):
    """(pid, port) of the server the pid file names, when that pid runs `serve` and (check_port) its port answers; else None."""
    try:
        pid, port = (int(x) for x in (Path(state) / "serve.pid").read_text().split()[:2])
    except (OSError, ValueError):
        return None
    if not board_proc.pid_alive(pid) or ours(pid) is False:
        return None
    if check_port:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=2).close()
        except OSError:
            return None
    return pid, port


def detach(state, port):
    """Start `serve` in its own session (it outlives the shell or app that started it), log to serve.log; once only."""
    state = Path(state)
    up = running(state)
    if up:
        print(f"control room: http://127.0.0.1:{up[1]}/ (pid {up[0]}, already serving)")
        return 0
    state.mkdir(parents=True, exist_ok=True)
    with open(state / "serve.log", "ab") as log:
        cmd = [sys.executable, str(Path(__file__).with_name("specter_run.py")), "serve", "--port", str(port)]
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)  # noqa: env - the user's own server
    for _ in range(100):
        up = running(state)
        if up and up[0] == p.pid:
            print(f"control room: http://127.0.0.1:{up[1]}/ (pid {up[0]}; log {state / 'serve.log'})")
            return 0
        if p.poll() is not None:
            break
        time.sleep(0.1)
    print(f"control room did not start; the end of {state / 'serve.log'}:", file=sys.stderr)
    print((state / "serve.log").read_text(errors="replace")[-1500:], file=sys.stderr)
    return 1


def stop(state):
    """SIGTERM to the server the pid file names, only when ps shows it is ours: never a stranger holding a reused pid."""
    up = running(state, check_port=False)
    if not up:
        print("control room: not running")
        return 0
    if ours(up[0]) is not True:
        print(f"control room: pid {up[0]} cannot be shown to be the server (no ps); stop it by hand", file=sys.stderr)
        return 1
    os.kill(up[0], signal.SIGTERM)
    for _ in range(50):
        if not board_proc.pid_alive(up[0]):
            break
        time.sleep(0.1)
    print(f"control room: stopped (pid {up[0]})")
    return 0
