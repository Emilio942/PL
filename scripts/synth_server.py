#!/usr/bin/env python3
from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fabgen_stub import synthesize, capabilities  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    server_version = "fabgen-stub/0.1"

    def _send_json(self, code: int, body: Dict[str, Any]) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            import time

            self._send_json(HTTPStatus.OK, {"status": "ok", "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "uptime_s": 0})
            return
        if self.path == "/version":
            self._send_json(HTTPStatus.OK, {"name": "fabgen-stub", "version": "0.1.0", "git_sha": "stub"})
            return
        if self.path == "/capabilities":
            self._send_json(HTTPStatus.OK, capabilities())
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/synth":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length)
                req = json.loads(body.decode("utf-8"))
            except Exception as e:
                self._send_json(HTTPStatus.BAD_REQUEST, {"code": "bad_request", "message": str(e)})
                return
            try:
                resp = synthesize(req)
            except Exception as e:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"code": "validation_error", "message": str(e)})
                return
            self._send_json(HTTPStatus.OK, resp)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")


def main() -> int:
    import argparse

    p = argparse.ArgumentParser(description="Run stub synth HTTP server")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    args = p.parse_args()

    httpd = HTTPServer((args.host, args.port), Handler)
    print(f"[fabgen-stub] Serving on http://{args.host}:{args.port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
