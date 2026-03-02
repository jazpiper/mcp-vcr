# PRD — mcp-vcr (Proxy CLI)
Date: 2026-03-02

## 1) Goal
Make MCP server + agent tool workflows **regression-testable** by recording and replaying MCP (JSON-RPC) sessions.

Success looks like:
- The same workflow runs offline in CI with identical outputs
- No secrets are stored in cassettes (safe-by-default)

## 2) User
- MCP server authors (TypeScript/Python/etc)
- Agent tool workflow builders (CI-heavy)

## 3) Core use cases
1) Record a real session against live dependencies
2) Replay in CI without network access
3) Detect breaking changes in tool schemas/results

## 4) MVP scope
- Transport: **stdio proxy**
- Framing: **newline-delimited JSON-RPC** (one message per line)
- Modes: record / replay
- Cassette: JSONL v1 (schema versioned)
- Replay model: **tape-driven** global stream + strict verification
- Scrub: redact secrets on record + mask on replay output

### CLI (MVP)
- `mcp-vcr proxy --mode record --cassette <file> -- <server-cmd...>`
- `mcp-vcr proxy --mode replay --cassette <file> --strict`
- `mcp-vcr scrub <file> --rules .mcp-vcr.yml --check`

### Definition of Done (MVP)
- Can record + replay a minimal MCP server session that includes:
  - `initialize` request/response + `notifications/initialized`
  - at least one `tools/call` success response
  - one JSON-RPC error response (invalid params)
- Scrub runs by default on record and prevents obvious secrets being written.
- Golden fixtures pass on replay in strict mode.

## 5) Non-goals (MVP)
- HTTP/SSE/WS transports
- JSON-RPC batch arrays
- Cancellation semantics
- Semantic/fuzzy matching (JSONPath subset matching is v2)
- Timing/progress assertions

## 6) Risks / gotchas
- **Init sequence** must be preserved:
  - `initialize` is a request (has `id`), expects response
  - `notifications/initialized` is a notification (no `id`), no response
- Notifications have no `id` (must be treated as fire-and-forget)
- Server → client requests can exist (must not break replay)
- Secret leakage risk if scrub is optional or misconfigured

## 7) v2 roadmap (high-level)
- Transports: SSE / WebSocket / Streamable HTTP
- JSONPath subset matchers
- Batch + cancel support (JSON-RPC batch arrays + `notifications/cancelled`)
- Cassette migrations tooling
- Multi-session isolation
