# Cassette Format (JSONL) — v1

## Why JSONL
- Append-friendly during record
- Easy diffs + line-based tooling

## Direction semantics (`dir`)
`dir` is defined **relative to the proxy**:
- `in`: client → proxy → server
- `out`: server → proxy → client

So a server→client request is `dir="out"`, `type="request"`.

## Event schema (per line)
Each line is one JSON object.

### Request (client → server)
```json
{"v":1,"ts":"2026-03-02T00:00:00.000Z","dir":"in","type":"request","id":"1","method":"initialize","payload":{"jsonrpc":"2.0","id":"1","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{}}},"redacted":[]}
```

### Response (server → client)
```json
{"v":1,"ts":"2026-03-02T00:00:00.120Z","dir":"out","type":"response","id":"1","method":"initialize","payload":{"jsonrpc":"2.0","id":"1","result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}}}},"redacted":[]}
```

### Notification (no id)
```json
{"v":1,"ts":"2026-03-02T00:00:00.150Z","dir":"in","type":"notification","id":null,"method":"notifications/initialized","payload":{"jsonrpc":"2.0","method":"notifications/initialized"},"redacted":[]}
```

### Error response
```json
{"v":1,"ts":"2026-03-02T00:00:02.000Z","dir":"out","type":"response","id":"2","method":"tools/call","payload":{"jsonrpc":"2.0","id":"2","error":{"code":-32602,"message":"Invalid params","data":{}}},"redacted":[]}
```

## Field requirements (MVP)
| field | required | type | notes |
|---|---:|---|---|
| `v` | yes | int | schema version (`1`) |
| `ts` | yes | string | ISO-8601 timestamp (UTC recommended) |
| `dir` | yes | `"in" \| "out"` | proxy-relative direction |
| `type` | yes | `"request" \| "response" \| "notification"` | JSON-RPC category |
| `id` | yes | string/int/null | null for notifications |
| `method` | yes | string | mirror of `payload.method` when present |
| `payload` | yes | object | full JSON-RPC message (authoritative) |
| `redacted` | yes | array[string] | redacted paths applied during record |

Validation rules (MVP):
- Unknown top-level fields are allowed (forward-compat), but required fields must exist.
- `payload.jsonrpc` must be `"2.0"`.

## Redaction path syntax (MVP)
Use simple dot-notation paths:
- `params.arguments.token`
- `params.headers.Authorization`
- arrays: `params.items[0].secret`

(Wildcards and advanced JSONPath are v2.)

## Normalization (MVP)
Normalization is used for stable comparisons:
- sort object keys recursively
- serialize with `exclude_none=true`-style behavior (no `null` fields unless explicit)

## Replay matching semantics (MVP)
MVP replay is **tape-driven** (global stream):
- The cassette defines the exact expected interleaving of messages.
- During replay:
  - If the next cassette event is `dir=in`, the proxy expects the client to send that message next.
  - If the next cassette event is `dir=out`, the proxy emits that message to the client.
- Notifications (`id=null`) are matched by **method + stream order**.

## Versioning
- `v=1` is frozen once shipped.
- Future changes must bump `v` and provide `mcp-vcr migrate` (v2).

## Deterministic timestamps (fixtures)
When recording fixtures for tests, you may set `MCP_VCR_FIXED_TS` to force a fixed `ts` value
(e.g. `2000-01-01T00:00:00.000Z`) so recorded cassettes are diff-friendly.
