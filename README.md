# WebGate MCP (`webgate-mcp`)

**Deterministic Web QA & Mobile Overflow Gate for AI Coding Agents.**

Stop shipping broken mobile viewports, 404 assets, slow TTFB, and invalid JSON-LD from AI-generated frontend commits. `webgate-mcp` exposes a fast, zero-flakiness MCP tool (`webgate_audit_url`) that returns a machine-readable **PASS / FAIL** verdict, a `0–100` score, and a permanent shareable QA report URL (`/r/<id>`) in 1–3 seconds.

## 1-Line Installation

### Cursor (`.cursor/mcp.json`) / Claude Code (`.mcp.json`) / Windsurf / Antigravity / Cline

```json
{
  "mcpServers": {
    "webgate": {
      "command": "npx",
      "args": ["-y", "webgate-mcp"],
      "env": {
        "WEBGATE_MCP_URL": "https://webgate.ms-ai.dev/mcp"
      }
    }
  }
}
```

### Python (`pip` / `uvx`)

```bash
pip install webgate-mcp
webgate-mcp --transport stdio
```

Need a local SSE/HTTP bridge?

```bash
webgate-mcp --transport sse --port 8765
```

## What `webgate_audit_url` Checks

| Check | What it verifies | Gate impact |
|---|---|---|
| **HTTP & Redirects** | Final HTTP 200 status, clean redirect chain | Critical |
| **TTFB Latency** | Server response speed benchmark | Warning / Score |
| **Mobile Viewport & Overflow** | `<meta name="viewport">` + fixed-px overflow patterns | Critical |
| **Broken Assets** | Live probing of linked images, scripts, and CSS | Critical |
| **SEO & Meta Integrity** | Title, description, single `<h1>` | Score |
| **JSON-LD Schema** | Strict JSON parsing of structured data blocks | Warning / Score |
| **Shareable Report** | Permanent `/r/<report_id>` link (zero PII stored) | Included |

## Example Tool Response

```json
{
  "ok": true,
  "verdict": "PASS",
  "score": 94,
  "url": "https://example.com/",
  "report_id": "a1b2c3d4e5",
  "report_url": "/r/a1b2c3d4e5",
  "report_path": "/r/a1b2c3d4e5",
  "metrics": { "http_status": 200, "ttfb_ms": 184 }
}
```

## Security

- Strict SSRF guard on the cloud endpoint (blocks private networks, localhost, link-local, metadata endpoints, and DNS rebinding).
- Zero PII stored in public `/r/<report_id>` reports.
- Zero third-party runtime dependencies in both Python and Node.js clients.

## License

MIT
