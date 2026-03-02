# mcp-vcr

A “VCR for MCP”: record and replay MCP (JSON-RPC) sessions so agent/tool workflows can be tested offline and deterministically.

## What this is
`mcp-vcr` runs as a **proxy** between an MCP client and an MCP server.

- **Record mode**: forwards traffic to the real server and writes a cassette (JSONL).
- **Replay mode**: serves responses from the cassette (no real server), enabling deterministic tests.

## Status
- Planning + docs scaffolded (2026-03-02)
- MVP target: **stdio transport proxy**, cassette v1, scrub/redaction, golden cassettes

## Links
- PRD: `docs/PRD.md`
- Architecture: `docs/ARCHITECTURE.md`
- CLI: `docs/CLI.md`
- Cassette format: `docs/CASSETTE_FORMAT.md`
- MCP protocol notes: `docs/MCP_PROTOCOL.md`
- Security: `docs/SECURITY.md`
- Test plan: `docs/TEST_PLAN.md`

## Non-goals (MVP)
- Deterministic LLM outputs (we only make the *tool/session layer* deterministic)
- Full transport coverage (HTTP/SSE/WS is v2)

## Quick example (intended UX)
```bash
mcp-vcr proxy --mode record --cassette tests/fixtures/flow.mcp.jsonl -- <mcp-server-cmd...>
mcp-vcr proxy --mode replay --cassette tests/fixtures/flow.mcp.jsonl --strict
```
