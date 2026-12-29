"""A stand-in for github.com on the test web server: whoever /tmp/who names signs in, without a question."""
import json
import urllib.parse as u
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = u.urlsplit(self.path)
        q = dict(u.parse_qsl(path.query))
        with open("/tmp/who") as f:
            who = f.read().strip()
        if path.path == "/login/oauth/authorize":
            self.send_response(302)
            self.send_header("Location", q["redirect_uri"] + "?" + u.urlencode({"code": "c", "state": q["state"]}))
            self.end_headers()
        elif path.path == "/user":
            self.answer({"login": who, "email": None})
        elif path.path == "/user/emails":
            self.answer([{"email": who + "@example.com", "primary": True, "verified": True}])
        else:
            self.answer([])

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.answer({"access_token": "made-up", "token_type": "bearer", "scope": "user:email"})


ThreadingHTTPServer(("0.0.0.0", 7001), Fake).serve_forever()
