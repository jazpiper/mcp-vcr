# Architecture — mcp-vcr

## Overview
`mcp-vcr` is a **transparent proxy** that sits between an MCP client and an MCP server.

MVP focuses on **stdio transport** (spawn/wrap a server process; proxy intercepts stdin/stdout at the JSON-RPC message level).

## Framing (MVP: stdio)
MCP stdio in the reference Python SDK uses **newline-delimited JSON**:
- Each JSON-RPC message is serialized to one line of JSON + `\n`
- Receiver splits on `\n` and validates each line as a JSON-RPC message

Non-conforming frames (invalid JSON / invalid JSON-RPC shape) are treated as parse errors.

## Process model (stdio)
```
[MCP Client]
   stdin/stdout
      |
      v
[mcp-vcr proxy]  --spawn-->  [MCP Server process]
      ^                          |
      |                          v
   stdin/stdout               stdin/stdout
```

- **Record mode**: proxy spawns server; forwards messages both ways; writes cassette events.
- **Replay mode**: proxy does **not** spawn server; it replays from cassette.

Signals:
- On SIGINT/SIGTERM, proxy forwards termination to the spawned server (record mode) and exits non-zero if the server exits abnormally.

## Data flow (stdio)
```
Client stdin  ->  mcp-vcr proxy  ->  Server stdin
Server stdout ->  mcp-vcr proxy  ->  Client stdout
                     |
                     +--> CassetteStore (JSONL)
```

## MCP protocol invariants (must preserve)
1. **Init handshake**
   - Client sends `initialize` **request** (has `id`) → server responds
   - Client then sends `notifications/initialized` **notification** (no `id`)
2. **Notifications**
   - No `id`, no response expected
3. **Bidirectional requests**
   - Server can send requests to client (e.g. `sampling/createMessage`, `roots/list`)
   - Client must reply with a response carrying the same `id`

## Components
- Transport
  - `StdioTransport` (MVP)
  - future: `HttpSseTransport`, `WebSocketTransport`, `StreamableHttpTransport`
- ProxyRunner
  - Orchestrates forwarding + record/replay behavior
- CassetteStore (JSONL)
  - Append events during record
  - Sequential read during replay
- Normalizer
  - Canonical JSON normalization (sorted keys; stable serialization)
- Matcher
  - MVP uses **tape-driven sequential replay** with verification:
    - When cassette expects an incoming message: validate the next message matches
    - When cassette expects an outgoing message: emit it
- Scrubber
  - Safe-by-default redaction **before write**

## Replay semantics (MVP)
- Cassette is treated as the **authoritative global stream** for a single session.
- Strict replay:
  - Any mismatch (unexpected message, wrong order, payload mismatch) fails.
- Optional: `--on-miss passthrough` (record mode only) forwards unknown messages to live server.

## Failure modes (MVP)
- Server crash during record: proxy exits with non-zero and writes what it has recorded so far.
- Parse error (bad JSON frame): proxy exits with `E_PARSE`.
