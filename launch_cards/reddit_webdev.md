# Reddit Post Draft (r/webdev · r/cursor · r/ClaudeAI)

**Title:** Made a zero-dependency MCP tool that gives AI coding agents a 2-second PASS/FAIL web QA gate (overflow, 404 assets, TTFB, JSON-LD)

**Body:**
If you use Cursor, Claude Code, Windsurf, or Cline for frontend work, you've probably seen the agent declare "done!" while the preview page still has a broken image, missing viewport meta, or invalid JSON-LD.

I packaged a lightweight MCP client (`webgate-mcp`, zero dependencies in both Node and Python) that connects to a deterministic cloud QA gate:
- Single tool: `webgate_audit_url(url)`
- Checks HTTP status, TTFB, mobile viewport & overflow heuristics, linked asset 404s, meta tags, and JSON-LD parsing
- Outputs a clean `PASS/FAIL` verdict + a shareable `/r/<id>` report link you can drop into a PR

Config is 6 lines in `.cursor/mcp.json` / `.mcp.json`. Happy to hear what checks you'd want added next!
