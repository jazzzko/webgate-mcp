#!/usr/bin/env node
/**
 * WebGate MCP zero-dependency Node.js stdio bridge (Node 18+).
 * Forwards newline-delimited JSON-RPC 2.0 messages to WEBGATE_MCP_URL.
 */
const readline = require("readline");

const ENDPOINT = (process.env.WEBGATE_MCP_URL || "").trim() || "https://webgate.ms-ai.dev/mcp";
const API_KEY = (process.env.WEBGATE_API_KEY || "").trim();
const _rawTimeout = Number(process.env.WEBGATE_HTTP_TIMEOUT || "30");
const TIMEOUT_MS = (Number.isFinite(_rawTimeout) && _rawTimeout > 0 ? _rawTimeout : 30) * 1000;
const LOOPBACK_HOSTS = new Set(["127.0.0.1", "localhost", "::1", "[::1]"]);

function validateEndpoint(rawUrl) {
  let u;
  try {
    u = new URL(rawUrl);
  } catch {
    throw new Error("Invalid WEBGATE_MCP_URL");
  }
  if (u.protocol === "https:" && u.hostname) return u.toString();
  if (u.protocol === "http:" && LOOPBACK_HOSTS.has(u.hostname.toLowerCase())) return u.toString();
  throw new Error("WEBGATE_MCP_URL must use https:// (or http:// for loopback only)");
}

async function forward(payload) {
  const isNotification = !Object.prototype.hasOwnProperty.call(payload, "id");
  let targetUrl;
  try {
    targetUrl = validateEndpoint(ENDPOINT);
  } catch (err) {
    return isNotification ? null : { jsonrpc: "2.0", id: payload.id, error: { code: -32000, message: err.message } };
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const headers = {
      "Content-Type": "application/json",
      "Accept": "application/json",
      "User-Agent": "webgate-mcp-node/1.0.0"
    };
    if (API_KEY) headers["Authorization"] = `Bearer ${API_KEY}`;
    const res = await fetch(targetUrl, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
      signal: controller.signal
    });
    const text = (await res.text()).trim();
    if (!text) return isNotification ? null : { jsonrpc: "2.0", id: payload.id, error: { code: -32000, message: "Empty response from WebGate server" } };
    const parsed = JSON.parse(text);
    if (typeof parsed === "object" && parsed !== null && !Array.isArray(parsed)) return parsed;
    return isNotification ? null : { jsonrpc: "2.0", id: payload.id, error: { code: -32000, message: "Invalid non-object JSON response" } };
  } catch (err) {
    if (isNotification) return null;
    return {
      jsonrpc: "2.0",
      id: payload.id,
      error: { code: -32000, message: String(err && err.message ? err.message : err).slice(0, 160) }
    };
  } finally {
    clearTimeout(timer);
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on("line", async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let msg;
  try {
    msg = JSON.parse(trimmed);
  } catch {
    process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }) + "\n");
    return;
  }
  if (!msg || typeof msg !== "object" || Array.isArray(msg)) {
    process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request" } }) + "\n");
    return;
  }
  const resp = await forward(msg);
  if (Object.prototype.hasOwnProperty.call(msg, "id") && resp) {
    process.stdout.write(JSON.stringify(resp) + "\n");
  }
});
