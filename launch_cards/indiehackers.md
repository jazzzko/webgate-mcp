# IndieHackers Launch Post — WebGate MCP

**Title:** I built a 2-second MCP QA gate so Cursor & Claude Code stop shipping broken mobile layouts

**Body:**
Every time I let Cursor or Claude Code refactor a Next.js or Tailwind landing page, unit tests passed—yet production still had horizontal mobile overflow, a 404 hero image, or broken JSON-LD.

Spinning up Playwright in CI for every quick landing page edit took 90+ seconds and broke constantly. So I built **WebGate**—a lightweight JSON-RPC 2.0 MCP server and REST API that acts as a deterministic pre-deploy gate:
- Checks HTTP status, TTFB, mobile viewport & fixed-width overflow patterns, broken assets, SEO tags, and JSON-LD in 1–3 seconds
- Returns `PASS / FAIL` + `0-100` score right inside your AI coding agent
- Generates a permanent shareable report URL (`/r/<id>`) with zero PII

Free tier is live via `npx -y webgate-mcp` (or `POST /api/audit`). Pro tier is $19/mo for 5,000 automated agent checks. Would love feedback from fellow builders using MCP in production!
