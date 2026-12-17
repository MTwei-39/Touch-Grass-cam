"""PC only. Print JSON changes and serve the latest state for a local UI."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from threading import Thread
import time
from urllib.parse import urlsplit

from comp.webcam import Webcam


def local_origin(value):
    url = urlsplit(value)
    if (url.hostname not in ("localhost", "127.0.0.1") or url.scheme not in ("http", "https")
            or url.username or url.password or url.path or url.query or url.fragment):
        raise argparse.ArgumentTypeError("Expected a local origin like http://localhost:3000")
    return value


class StateHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        hosts = {f"{host}:{self.server.server_port}" for host in ("localhost", "127.0.0.1")}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in hosts or (origin and origin != self.server.origin
                and origin not in {"http://"+host for host in hosts}):
            return self.send_error(403)
        if self.path != "/state":
            return self.send_error(404)
        stamp, state = self.server.latest
        stale = time.monotonic()-stamp > 2
        if stale:
            state = dict(posture="unknown", moving=None, source="none", missing_s=0, grow=False)
        body = json.dumps({**state, "stale": stale}).encode()
        self.send_response(200)
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--calibrate", action="store_true", help="Sit normally before starting")
    parser.add_argument("--origin", type=local_origin, default="http://localhost:3000")
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    camera = Webcam(args.camera)
    with ThreadingHTTPServer(("127.0.0.1", args.port), StateHandler) as server:
        server.origin = args.origin
        server.latest = (float("-inf"), {})
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            if args.calibrate:
                camera.calibrate()
            print(f"http://127.0.0.1:{server.server_port}/state  |  Ctrl+C to stop", file=sys.stderr)
            previous = None
            while True:
                state = camera.sample()
                server.latest = time.monotonic(), state
                key = state["posture"], state["moving"], state["source"]
                if key != previous:
                    print(json.dumps(state), flush=True)
                    previous = key
                time.sleep(0.10)
        except KeyboardInterrupt:
            pass
        finally:
            camera.close()
            server.shutdown()


if __name__ == "__main__":
    main()
