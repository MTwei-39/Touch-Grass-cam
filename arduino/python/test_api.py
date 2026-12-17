import io
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import json
from comp.api import Server, Handler


class PairingTest(unittest.TestCase):
    def setUp(self):
        public = Path(__file__).parent / "public"
        with patch("comp.api.secrets.randbelow", return_value=42):
            self.server = Server(Mock(), public, ("127.0.0.1", 0))
        self.addCleanup(self.server.server_close)

    def request(self, path, code=200, token="", method="GET", body=b""):
        sock = Mock()
        headers = (f"{method} {path} HTTP/1.0\r\nAuthorization: Bearer {token}\r\n"
                   f"Content-Length: {len(body)}\r\nContent-Type: image/jpeg\r\n\r\n")
        sock.makefile.return_value = io.BytesIO(headers.encode() + body)
        self.server.finish_request(sock, ("127.0.0.1", 1))
        raw = b"".join(call.args[0] for call in sock.sendall.call_args_list)
        head, data = raw.split(b"\r\n\r\n", 1)
        self.assertEqual(int(head.split()[1]), code)
        return data

    def test_assets(self):
        for path in ["", "tailwind.css", "ui/style.css", "ui/app.js", "ui/camera.js",
                     "ui/tree.js", "ui/progress.js", "ui/nav.js", "ui/reminders.js"]:
            self.assertTrue(self.request("/" + path))

    def test_lockout(self):
        for _ in range(5):
            response = self.request("/api/pair/viewer", 403, "42", "POST")
            self.assertEqual(json.loads(response)["code"], "incorrect_pin")
        response = self.request("/api/pair/viewer", 403, "000042", "POST")
        self.assertEqual(json.loads(response)["code"], "pin_unavailable")

    def test_preview(self):
        self.request("/api/frame", 403, "000042")
        viewer, sender = [json.loads(self.request("/api/pair/" + role, 200, "000042", "POST"))["token"]
                          for role in ("viewer", "sender")]
        self.server.deadline -= 301
        self.request("/api/pair/viewer", 403, "000042", "POST")
        self.request("/api/frame", 403, sender)
        self.request("/api/frame", 404, viewer)
        jpeg = bytes.fromhex("ffd8ffd9")
        self.request("/api/frame", 204, sender, "POST", jpeg)
        self.assertEqual(self.request("/api/frame", 200, viewer), jpeg)


if __name__ == "__main__":
    unittest.main()
