# Test Plan — mcp-vcr

## Golden cassettes (fixtures)
Keep under `tests/fixtures/`:
- `init_sequence.mcp.jsonl` — initialize request/response + initialized notification
- `tool_call.mcp.jsonl` — tools/list + tools/call success
- `resource_subscribe.mcp.jsonl` — subscribe + update notification (if supported)
- `error_case.mcp.jsonl` — invalid params error

## Unit tests
- JSON normalization is stable
- Redaction:
  - regex-based scrub
  - path-based scrub
  - placeholder shape preservation
- ID correlation correctness (request↔response)
- Notification matching by method + stream order

## Edge fixtures (add)
- `duplicate_ids.mcp.jsonl` — ensure strict stream matching catches reuse
- `server_to_client_request.mcp.jsonl` — server→client request + client response
- `bad_frame.mcp.jsonl` — malformed JSON line triggers parse error exit code
- `schema_mismatch.mcp.jsonl` — unsupported `v` triggers schema error exit code

## Integration tests
- Record against a tiny demo MCP server (stdio)
- Replay from cassette and compare outputs

## CI
- Run unit + integration tests
- Ensure replay works with network disabled (where possible)
