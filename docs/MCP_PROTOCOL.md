# MCP Protocol Notes (Quick Reference)

This document is intentionally lightweight: enough to implement mcp-vcr MVP correctly.

## JSON-RPC basics
- MCP uses JSON-RPC 2.0 messages:
  - **request**: has `id` and expects a response
  - **response**: has same `id` and either `result` or `error`
  - **notification**: has no `id` and expects no response

## Init handshake (critical)
1) Client → Server: `initialize` (request, has `id`)
2) Server → Client: response to `initialize`
3) Client → Server: `notifications/initialized` (notification, no `id`)

Replay must preserve this ordering.

## Bidirectional requests
Servers may send requests to clients (e.g. `sampling/createMessage`).
- These are requests (have `id`) and must be answered by the client.
- mcp-vcr must record and replay these as part of the global stream.

## Progress notifications
Some operations may emit `notifications/progress` linked to a `progressToken`.
MVP: record/replay as-is (no timing assertions).

## Errors
JSON-RPC error shape:
```json
{"jsonrpc":"2.0","id":"2","error":{"code":-32602,"message":"Invalid params","data":{}}}
```

## Stdio framing (reference SDK)
Reference Python SDK uses newline-delimited JSON (one JSON-RPC message per line).
