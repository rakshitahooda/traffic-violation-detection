"""Stdlib web server for the traffic prototype. No extra dependencies."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .pipeline import ViolationPipeline

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
_pipeline = ViolationPipeline()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, path: Path, content_type: str):
        if not path.exists():
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(STATIC / "index.html", "text/html; charset=utf-8")
        elif self.path == "/style.css":
            self._send(STATIC / "style.css", "text/css")
        elif self.path == "/app.js":
            self._send(STATIC / "app.js", "application/javascript")
        elif self.path == "/api/health":
            body = json.dumps({"status": "ok", "mode": "synthetic_prototype"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/evidence":
            body = json.dumps(_pipeline.sample_evidence(), indent=2).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/assets/"):
            name = Path(self.path).name
            asset = ROOT / "assets" / name
            ct = "video/mp4" if name.endswith(".mp4") else "image/png"
            self._send(asset, ct)
        else:
            self.send_response(404)
            self.end_headers()


def run(host: str = "127.0.0.1", port: int = 8000):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Traffic prototype running at http://{host}:{port}/")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    run()
