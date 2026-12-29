#!/usr/bin/env python3
"""
WebGate MCP Client Bridge (stdio & SSE-compatible JSON-RPC 2.0).
Zero third-party dependencies, Python 3.10+.

Environment variables:
  WEBGATE_MCP_URL       Cloud MCP endpoint (default: https://webgate.ms-ai.dev/mcp)
  WEBGATE_API_KEY       Optional Bearer API key for Pro tier
  WEBGATE_HTTP_TIMEOUT  HTTP timeout in seconds (default: 30)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

DEFAULT_MCP_URL = "https://webgate.ms-ai.dev/mcp"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _validate_endpoint_url(url: str) -> str:
    parsed = urlsplit(url)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if scheme == "https" and host:
        return url
    if scheme == "http" and host in LOOPBACK_HOSTS:
        return url
    raise ValueError(f"Unsupported or insecure MCP endpoint scheme/host: {url!r}")


def _get_config() -> tuple[str, str, float]:
    url = os.environ.get("WEBGATE_MCP_URL", DEFAULT_MCP_URL).strip() or DEFAULT_MCP_URL
    api_key = os.environ.get("WEBGATE_API_KEY", "").strip()
    try:
        timeout = float(os.environ.get("WEBGATE_HTTP_TIMEOUT", "30"))
        if not math.isfinite(timeout) or timeout <= 0:
            timeout = 30.0
    except ValueError:
        timeout = 30.0
    return url, api_key, timeout


def forward_rpc(payload: dict[str, Any], endpoint: str | None = None) -> dict[str, Any] | None:
    url, api_key, timeout = _get_config()
    target = (endpoint or url).strip()
    is_notification = "id" not in payload
    try:
        target = _validate_endpoint_url(target)
    except ValueError as exc:
        if is_notification:
            return None
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "error": {"code": -32000, "message": str(exc)[:160]},
        }

    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "webgate-mcp/1.0.0",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(target, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            if not raw:
                return None
            if is_notification:
                return None
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
            return {
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "error": {"code": -32000, "message": "Invalid non-object JSON response from WebGate server"},
            }
    except urllib.error.HTTPError as exc:
        if is_notification:
            return None
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "error": {"code": -32000, "message": f"HTTP {exc.code}: {raw[:160]}"},
        }
    except Exception as exc:
        if is_notification:
            return None
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "error": {"code": -32000, "message": str(exc)[:160]},
        }


def run_stdio(endpoint: str | None = None) -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        if not isinstance(msg, dict):
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = forward_rpc(msg, endpoint=endpoint)
        if "id" not in msg or resp is None:
            continue
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


def run_sse_proxy(host: str, port: int, endpoint: str | None = None) -> int:
    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/health":
                body = json.dumps({"ok": True, "bridge": "webgate-mcp", "transport": "sse"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/sse":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(b"event: endpoint\ndata: /messages\n\n")
                self.wfile.flush()
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            if self.path not in ("/messages", "/mcp"):
                self.send_response(404)
                self.end_headers()
                return
            cl_raw = (self.headers.get("Content-Length") or "0").strip()
            if not cl_raw.isdigit():
                body = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Content-Length"}}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            cl = int(cl_raw)
            if cl > 65536:
                body = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Payload too large"}}).encode("utf-8")
                self.send_response(413)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            raw = self.rfile.read(cl) if cl > 0 else b""
            try:
                msg = json.loads(raw.decode("utf-8"))
            except Exception:
                body = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not isinstance(msg, dict):
                body = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            resp = forward_rpc(msg, endpoint=endpoint)
            if resp is None:
                self.send_response(202)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            body = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer((host, port), _Handler)
    print(f"[webgate-mcp] SSE/HTTP bridge listening on http://{host}:{port}", file=sys.stderr, flush=True)
    srv.serve_forever()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WebGate MCP client bridge (stdio / sse)")
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio")
    parser.add_argument("--endpoint", default="", help="Override WEBGATE_MCP_URL")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    ep = args.endpoint.strip() or None
    if args.transport == "sse":
        return run_sse_proxy(args.host, args.port, endpoint=ep)
    return run_stdio(endpoint=ep)


if __name__ == "__main__":
    raise SystemExit(main())
