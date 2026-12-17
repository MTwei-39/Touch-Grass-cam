import json
import secrets
import time
from http.server import SimpleHTTPRequestHandler, HTTPServer
from functools import partial
from urllib.parse import urlsplit


MAX_FRAME = 131072
DEV_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")


class Handler(SimpleHTTPRequestHandler):
    timeout = 2

    def log_message(self, *args):
        pass

    def json_reply(self, code, value):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        origin = self.headers.get("Origin")
        # Only local development origins may read cross-origin state/preview.
        if self.command in ("GET", "OPTIONS") and origin in DEV_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)

    def authorized(self):
        role = "viewer" if self.command == "GET" else "sender"
        return role in self.server.tokens and secrets.compare_digest(
            self.headers.get("Authorization", "").encode(), self.server.tokens[role])

    def do_OPTIONS(self):
        if self.path != "/api/frame" or self.headers.get("Origin") not in DEV_ORIGINS:
            return self.json_reply(403, {"error": "Origin not allowed"})
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization")
        self.end_headers()

    def get_frame(self):
        if not self.authorized():
            return self.json_reply(403, {"error": "Session ended. Pair again."})
        # A successful authenticated preview request renews a short demand lease.
        self.server.preview_until = time.monotonic() + 3
        stamp, jpeg = self.server.frame
        if not jpeg or time.monotonic() - stamp >= 3:
            self.server.frame = (0, None)
            return self.json_reply(404, {"error": "No recent frame"})
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(jpeg)))
        self.end_headers()
        self.wfile.write(jpeg)

    def post_frame(self):
        if not self.authorized():
            return self.json_reply(403, {"error": "Session ended. Pair again."})
        if time.monotonic() >= self.server.preview_until:
            return self.json_reply(409, {"error": "Preview is not requested"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 4 <= n <= MAX_FRAME or self.headers.get_content_type() != "image/jpeg":
                raise ValueError
            jpeg = self.rfile.read(n)
            if len(jpeg) != n or not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9"):
                raise ValueError
        except (ValueError, OSError):
            return self.json_reply(400, {"error": "Invalid JPEG frame"})
        self.server.frame = (time.monotonic(), jpeg)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if urlsplit(self.path).path == "/api/frame":
            return self.get_frame()
        if urlsplit(self.path).path == "/api/state":
            return self.json_reply(200, self.server.game.state())
        super().do_GET()

    def pair(self, role):
        board = self.server
        if time.monotonic() >= board.deadline or board.failures >= 5:
            return self.json_reply(403, {
                "code": "pin_unavailable",
                "error": "PIN expired or locked. Restart the board app.",
            })
        supplied = self.headers.get("Authorization", "").encode()
        if not secrets.compare_digest(supplied, board.pin):
            board.failures += 1
            return self.json_reply(403, {
                "code": "incorrect_pin",
                "error": "Incorrect PIN. Check the App Lab log.",
            })
        token = secrets.token_urlsafe(32)
        board.tokens[role] = ("Bearer " + token).encode()
        return self.json_reply(200, {"token": token})

    def do_POST(self):
        if self.path in ("/api/pair/viewer", "/api/pair/sender"):
            return self.pair(self.path.rsplit("/", 1)[1])
        if self.path == "/api/frame":
            return self.post_frame()
        if self.path != "/api/presence":
            return self.json_reply(404, {"error":"Unknown endpoint"})
        if not self.authorized():
            return self.json_reply(403, {"error":"Session ended. Pair again."})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 512 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError
            self.server.game.sample(data)
        except (KeyError, ValueError, TypeError):
            return self.json_reply(400, {"error":"Invalid JSON sample"})
        except Exception as exc:
            print("Bridge:", exc, flush=True)
            return self.json_reply(503, {"error":"MCU unavailable"})
        self.json_reply(200, {**self.server.game.state(),
                              "preview": time.monotonic() < self.server.preview_until})


class Server(HTTPServer):
    def __init__(self, game, public, address=("0.0.0.0", 8791)):
        super().__init__(address, partial(Handler, directory=str(public)))
        self.game = game
        self.frame = (0, None)
        self.preview_until = 0
        pin = f"{secrets.randbelow(1000000):06d}"
        self.pin = ("Bearer " + pin).encode()
        self.deadline = time.monotonic() + 300
        self.tokens = {}
        self.failures = 0
        print("Pairing PIN (valid 5 minutes):", pin, flush=True)
        self.timeout = 0.1
        self.polled = 0

    def loop(self):
        if self.frame[1] is not None and (time.monotonic() >= self.preview_until
                                             or time.monotonic() - self.frame[0] >= 3):
            self.frame = (0, None)
        if time.monotonic() - self.polled >= 0.25:
            self.game.poll()
            self.polled = time.monotonic()
        self.handle_request()
