# Product Hunt Launch Card — WebGate MCP

**Tagline (<=60 chars):** Deterministic Web QA gate for Cursor & Claude Code via MCP

**Short Description:**
AI coding agents write UI fast—and silently break mobile viewports, assets, and JSON-LD just as fast. WebGate gives Cursor, Claude Code, Windsurf, and CI pipelines a 2-second MCP tool (`webgate_audit_url`) that returns a deterministic PASS/FAIL verdict and a shareable report link before you deploy.

**First Comment (Maker Note):**
Hey PH! We built WebGate because spinning up heavy Playwright containers just to check if an AI agent broke mobile overflow, left a 404 image, or broke JSON-LD on a landing page felt like overkill.

With WebGate MCP:
1. Drop 6 lines into `.cursor/mcp.json` or `.mcp.json`
2. Your agent calls `webgate_audit_url` on any staging/preview URL
3. It gets a deterministic PASS/FAIL JSON + a shareable `/r/<id>` QA report link you can paste into PRs

Free tier works out of the box—no signup required. Feedback welcome!

**Topics:** Developer Tools, Artificial Intelligence, QA, Productivity
