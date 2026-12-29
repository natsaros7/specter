"""specter_run.py serve: the control room (v370). The board rendered per request at http://127.0.0.1:<port>/, a version at /v
that the page polls to swap itself in place, a health snapshot (docker, containers, each live run's process and its agent's
latest calls), and STOP from the page. Stdlib only, loopback only; GET changes nothing; POST needs this start's token.
Journal, stream and docker text is untrusted: board_view escapes all of it."""
import hashlib
import hmac
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import board
import board_model
import board_proc
import board_prs
import board_story
import board_view
import core
from board_journey import clip

PORT = 8765
HEALTH_S = 10  # docker is asked this often, in one thread, so a slow daemon never holds a page
QUIET_S = 600  # a live run with no journal line and no agent output this long reads quiet (REQ-V370-05)
FORM_MAX = 4096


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


def mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:  # a finished run's work dir goes away between the glob and the stat
        return None


def watch(state, r, now):
    """A live run's process and its last activity (journal or agent output); its calls are board_journey's."""
    m = board_proc.RUN_ID.fullmatch(r["id"])
    outs = sorted((t, p) for p in (Path(r["work"]).glob("reports/*.stdout") if r["work"] else ()) if (t := mtime(p)) is not None)
    mt = [t for t in (mtime(Path(state) / "journal" / f"{r['id']}.jsonl"), outs[-1][0] if outs else None) if t is not None]
    last = max(mt) if mt else r["start"]
    return {"id": r["id"], "pid": m[2] if m else None, "last": last, "quiet": last is not None and now - last > QUIET_S}


def model(state, now, run=None, story=None, repo=None):
    """board.model plus what only the served page shows; organizer lanes need no watch: their task runs carry it."""
    b = board.model(state, now, run=run, story=story, served=True, repo=repo)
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


def page(state, now, snap, token, run=None, story=None, repo=None):
    """(the html, its version); None for the html when story names no lane."""
    v = version(state, snap, token)  # first: a line written during the render moves /v past this page, so it swaps again
    b, watches = model(state, now, run, story, repo)
    snap = {**snap, "containers": None} if repo else snap  # their names say whose they are only to someone who knows
    if story and not b["lane"]:
        return None, v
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

    def _known(self, run):
        """Whether a journal of that name exists, and on a page of one repository, is of it."""
        srv = self.server
        p = next((p for p in (srv.state / "journal").glob("*.jsonl") if p.stem == run), None)
        try:
            return p is not None and (srv.repo is None or board_story.of_repo(board_model.load_events(p), srv.repo))
        except Exception:  # noqa: BLE001 - journal text is untrusted: one that can't be read is of no repository
            return False

    def do_GET(self):
        if self._foreign():
            return self._send(403, b"forbidden\n")
        url, srv = urlsplit(self.path), self.server
        path = url.path
        if path == "/":
            query = parse_qs(url.query, keep_blank_values=True)
            run = query.get("run", [None])[0]  # REQ-V380-07: which run the page follows
            if run is not None and not board_proc.RUN_ID.fullmatch(run):
                return self._send(400, b"bad run id\n")
            if run is not None and not self._known(run):
                return self._send(404, b"no such run\n")
            story = None
            if run is None and "story" in query:  # REQ-V470-03: compared with the lanes the journals name, never a path
                n, repo = query["story"][0], query.get("repo", [""])[0]
                if not re.fullmatch(r"[0-9]{1,9}", n) or ("repo" in query and not board_prs.REPO.fullmatch(repo)):
                    return self._send(400, b"bad story\n")
                story = (int(n), repo)
            html = page(srv.state, time.time(), srv.snap(), srv.token, run, story, srv.repo)[0]
            if html is None:
                return self._send(404, b"no such story\n")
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


def make_server(state, port, snap, repo=None):
    """Bound to the loopback address only; snap() returns the latest health snapshot; repo: a page of that repository only."""
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    srv.state, srv.snap, srv.token, srv.repo = Path(state), snap, secrets.token_urlsafe(32), repo
    return srv


def files(state, repo=None):
    """(pid file, log) of the server for every repository, or of the one for repo: they run side by side."""
    name = "serve" + ("-" + repo.replace("/", "__") if repo else "")
    return Path(state) / f"{name}.pid", Path(state) / f"{name}.log"


def serve(state, port, repo=None):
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

    srv = make_server(state, port, lambda: snap["value"], repo)
    threading.Thread(target=loop, daemon=True).start()
    pidfile = files(state, repo)[0]
    board.write_file(pidfile, f"{os.getpid()} {srv.server_address[1]}\n")
    print(f"control room: http://127.0.0.1:{srv.server_address[1]}/ (pid {os.getpid()})", flush=True)
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
        if running(state, check_port=False, repo=repo) == (os.getpid(), srv.server_address[1]):
            pidfile.unlink(missing_ok=True)
    return 0


def ours(pid):
    """Whether pid runs `specter_run.py serve` (None when ps cannot say): a killed server's pid file may name a reused pid."""
    try:
        cmd = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, timeout=5, env=core.child_env()).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return "specter_run.py" in cmd and " serve" in cmd


def running(state, check_port=True, repo=None):
    """(pid, port) of the server the pid file names, when that pid runs `serve` and (check_port) its port answers; else None."""
    try:
        pid, port = (int(x) for x in files(state, repo)[0].read_text().split()[:2])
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


def detach(state, port, repo=None):
    """Start `serve` in its own session (it outlives the shell or app that started it), log to serve.log; once only."""
    state, log_file = Path(state), files(state, repo)[1]
    up = running(state, repo=repo)
    if up:
        print(f"control room: http://127.0.0.1:{up[1]}/ (pid {up[0]}, already serving)")
        return 0
    state.mkdir(parents=True, exist_ok=True)
    with open(log_file, "ab") as log:
        cmd = [sys.executable, str(Path(__file__).with_name("specter_run.py")), "serve", "--port", str(port), *(["--repo", repo] if repo else [])]
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)  # noqa: env - the user's own server
    for _ in range(100):
        up = running(state, repo=repo)
        if up and up[0] == p.pid:
            print(f"control room: http://127.0.0.1:{up[1]}/ (pid {up[0]}; log {log_file})")
            return 0
        if p.poll() is not None:
            break
        time.sleep(0.1)
    print(f"control room did not start; the end of {log_file}:", file=sys.stderr)
    print(log_file.read_text(errors="replace")[-1500:], file=sys.stderr)
    return 1


def stop(state, repo=None):
    """SIGTERM to the server the pid file names, only when ps shows it is ours: never a stranger holding a reused pid."""
    up = running(state, check_port=False, repo=repo)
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
