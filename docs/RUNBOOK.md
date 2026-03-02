# Runbook — mcp-vcr

## Local development
1) Pick a tiny MCP server (stdio)
2) Record a cassette
3) Replay in strict mode

## Debug checklist
- Replay mismatches usually mean:
  - init sequence differs (initialize/initialized ordering)
  - non-deterministic fields not normalized/scrubbed
  - notifications order differs

## Triage by exit code
- `2` parse error: framing issue / non-JSON line / invalid JSON-RPC
- `3` cassette/schema error: missing required fields, version mismatch
- `4` replay mismatch: different order/payload than cassette expected
- `5` rules/config error: invalid YAML or invalid redact path

## Safe cassette refresh workflow
1) Re-record
2) `mcp-vcr scrub --check` (must pass)
3) (v2) `inspect`/`diff` to see changes
4) Commit only small fixtures

## Safety checklist before committing cassettes
- Run `mcp-vcr scrub --check` and verify no secrets
- Keep fixtures minimal and stable
