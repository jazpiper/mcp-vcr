# CLI — mcp-vcr

## proxy
### Record (spawns server)
```bash
mcp-vcr proxy --mode record --cassette <file.jsonl> -- <server-cmd...>
```

### Replay (offline; does NOT spawn server)
```bash
mcp-vcr proxy --mode replay --cassette <file.jsonl> --strict
```

#### Syntax note (`--`)
The `--` separator ends flag parsing; everything after it is treated as the server command.
Example:
```bash
mcp-vcr proxy --mode record --cassette flow.jsonl -- python -m my_mcp_server --port 9999
```

### Options (MVP)
- `--strict` (replay only): fail on any mismatch/miss
- `--on-miss error|passthrough`:
  - replay default: `error` (**note:** replay mode does **not** support `passthrough`)
  - record default: `passthrough` (optional; recommended to keep `error` in CI workflows)
- `--rules .mcp-vcr.yml` (scrub rules; if omitted, defaults apply)
- `--normalize` (default on)
- `--verbose`

### Exit codes (MVP)

### Deterministic fixtures
For reproducible test fixtures, you can set:
- `MCP_VCR_FIXED_TS=2000-01-01T00:00:00.000Z`
This forces cassette event timestamps to a fixed value during recording.

- `0`: success
- `2`: parse error (bad JSON frame / invalid JSON-RPC)
- `3`: cassette/schema error (version mismatch, missing required fields)
- `4`: replay mismatch/miss (strict)
- `5`: rules/config error (invalid YAML, invalid path syntax) / unsupported flag combinations
- `6`: secrets found by `scrub --check`

## scrub
Validate (and optionally rewrite) a cassette with redaction rules.

```bash
mcp-vcr scrub <in.jsonl> --rules .mcp-vcr.yml --check
mcp-vcr scrub <in.jsonl> --rules .mcp-vcr.yml --out <out.jsonl>
```

- `--check`: non-zero exit if suspected secrets remain
- `--out`: write rewritten cassette to new file (never modify in-place by default)

## inspect (v2)
- Show method counts, hit/miss stats, and cassette metadata

## diff (v2)
- Compare two cassettes to see behavioral drift
