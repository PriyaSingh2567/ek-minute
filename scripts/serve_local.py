"""Run the web page and the check on this computer, with no AWS account.

Usage: python scripts/serve_local.py
Then open http://localhost:8000

Uses keyword rules only. Set USE_MODEL=1 (with AWS sign-in) to add the model.
"""
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

os.environ.setdefault("USE_MODEL", "0")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ekminute.handler import handler  # noqa: E402


class Local(BaseHTTPRequestHandler):
    def _run(self, method: str) -> None:
        length = int(self.headers.get("content-length") or 0)
        event = {
            "requestContext": {"http": {"method": method}},
            "rawPath": self.path.split("?")[0],
            "body": self.rfile.read(length).decode("utf-8") if length else "",
        }
        result = handler(event, None)
        body = result["body"].encode("utf-8")
        self.send_response(result["statusCode"])
        for name, value in result["headers"].items():
            self.send_header(name, value)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._run("GET")

    def do_POST(self):
        self._run("POST")


if __name__ == "__main__":
    print("Ek Minute is running at http://localhost:8000")
    HTTPServer(("127.0.0.1", 8000), Local).serve_forever()
