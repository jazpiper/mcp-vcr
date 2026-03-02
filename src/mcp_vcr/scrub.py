from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .cassette import CassetteReader, CassetteWriter, CassetteEvent
from .redact import RedactionRules, REDACTED, redact


def scrub_check(path: Path, rules: RedactionRules) -> dict[str, Any]:
    """Return suspicious entries where redaction rules would replace a non-[REDACTED] value."""
    reader = CassetteReader(path)
    suspicious: list[dict[str, Any]] = []

    for i, ev in enumerate(reader.iter_events(), start=1):
        _, changed_paths = redact(ev.payload, rules, record_existing=False)
        if changed_paths:
            suspicious.append({"line": i, "paths": sorted(set(changed_paths)), "method": ev.method})

    return {"file": str(path), "suspicious": suspicious, "count": len(suspicious)}


def scrub_rewrite(in_path: Path, out_path: Path, rules: RedactionRules) -> None:
    reader = CassetteReader(in_path)
    writer = CassetteWriter(out_path)
    try:
        for ev in reader.iter_events():
            scrubbed, redacted_paths = redact(ev.payload, rules, record_existing=True)
            new_ev = CassetteEvent(
                v=ev.v,
                ts=ev.ts,
                dir=ev.dir,
                type=ev.type,
                id=ev.id,
                method=ev.method,
                payload=scrubbed,
                redacted=sorted(set(ev.redacted + redacted_paths)),
            )
            writer.write(new_ev)
    finally:
        writer.close()
