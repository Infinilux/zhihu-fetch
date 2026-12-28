#!/usr/bin/env python3
"""HTTP API for zhihu-fetch, so other AIs / programs can call it.

Zero dependencies (Python standard library only). Run anywhere:

    python3 server.py --port 8765
    API_KEY=your-secret python3 server.py --port 8765   # require Bearer key

Endpoints:
    GET  /health
    GET  /fetch?url=<link>&format=md|txt|html|json|docx|pdf|png
    POST /fetch   {"url": "...", "format": "md", "backend": "auto"}

format=json returns the structured result as JSON; other formats return
the exported file bytes with a download filename. Fetching itself is done
by zhihu.py next to this file (self-written, no third-party service).
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import zhihu

FORMATS = ["md", "txt", "html", "json", "docx", "pdf", "png"]
MIME = {
    "md": "text/markdown; charset=utf-8",
    "txt": "text/plain; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pdf": "application/pdf",
    "png": "image/png",
}
API_KEY = os.environ.get("API_KEY", "")


def do_fetch(url: str, fmt: str, backend: str) -> tuple[bytes, str, str]:
    if fmt not in FORMATS:
        raise ValueError(f"format must be one of {FORMATS}")
    result = zhihu.fetch_one(
        url, backend=backend, cookie=os.environ.get("ZHIHU_COOKIE") or None,
        limit_answers=20, timeout=120,
    )
    if fmt == "json":
        return (json.dumps(result, ensure_ascii=False, indent=2).encode(),
                MIME["json"], "result.json")
    with tempfile.TemporaryDirectory() as tmp:
        out = zhihu.export_result(result, fmt, Path(tmp) / f"out.{fmt}",
                                  timeout=120)
        filename = f"{zhihu.safe_filename(result.get('title', ''))}.{fmt}"
        return out.read_bytes(), MIME[fmt], filename


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str, filename: str = ""):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        if filename:
            quoted = urllib.parse.quote(filename)
            self.send_header(
                "Content-Disposition",
                f"attachment; filename*=UTF-8''{quoted}")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(),
                   MIME["json"])

    def _authorized(self) -> bool:
        if not API_KEY:
            return True
        return self.headers.get("Authorization", "") == f"Bearer {API_KEY}"

    def _handle_fetch(self, url: str, fmt: str, backend: str):
        if not self._authorized():
            return self._json(401, {"error": "missing or wrong Bearer API key"})
        if not url:
            return self._json(400, {"error": "url is required"})
        try:
            body, ctype, filename = do_fetch(url, fmt, backend)
        except Exception as exc:  # report plainly, never fake success
            return self._json(502, {"error": str(exc)})
        self._send(200, body, ctype, filename)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            return self._json(200, {"ok": True, "formats": FORMATS})
        if parsed.path == "/fetch":
            q = urllib.parse.parse_qs(parsed.query)
            return self._handle_fetch(
                q.get("url", [""])[0], q.get("format", ["md"])[0],
                q.get("backend", ["auto"])[0])
        self._json(404, {"error": "use GET /health or /fetch?url=...&format=md"})

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/fetch":
            return self._json(404, {"error": "use POST /fetch"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._json(400, {"error": "body must be JSON"})
        self._handle_fetch(data.get("url", ""), data.get("format", "md"),
                           data.get("backend", "auto"))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, Authorization")
        self.end_headers()

    def log_message(self, fmt, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"zhihu-fetch API on http://{args.host}:{args.port} "
          f"(auth {'on' if API_KEY else 'off'})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
