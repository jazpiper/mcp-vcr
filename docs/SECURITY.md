# Security — mcp-vcr

## Threat model
- Cassettes may be committed to a repo or uploaded as CI artifacts.
- Therefore: **safe-by-default** is mandatory.

## Guarantees (MVP)
- Raw, unredacted payloads should never be written to disk (including temp files).
- Scrub happens **before** any cassette write.
- Replay output stays masked.

## Redaction behavior (MVP)
- Placeholder value: `[REDACTED]`
- Default mode: mask values (do not delete keys)
- Redaction is recursive for objects/arrays

### Default patterns (case-insensitive)
Redact keys/paths containing or equal to:
- `token`, `password`, `apikey`, `secret`, `authorization`, `bearer`, `credential`

Also:
- Warn on base64-like blobs (v2: decode + scan)
- Warn on env values unless allowlisted

### Example
Before:
```json
{"params":{"arguments":{"token":"sk-abc123","q":"hello"}}}
```
After:
```json
{"params":{"arguments":{"token":"[REDACTED]","q":"hello"}}}
```

## Config file
- `.mcp-vcr.yml`
  - `redact.regex`: list of regexes
  - `redact.paths`: list of explicit dot-paths
  - `env.allowlist`: allowed env var names

## Operational guidance
- Prefer committing **fixtures** only (small, scrubbed, deterministic)
- Never commit raw recordings from production environments
