from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .cassette import CassetteReader
from .redact import DEFAULT_REGEXES, RedactionRules, REDACTED, redact


def scrub_file(path: Path) -> dict[str, Any]:
    """Basic scrub check: reports any obvious secrets still present by key heuristics.

    MVP scaffold: we treat presence of key names matching default patterns with non-[REDACTED] values as suspicious.
    """
    reader = CassetteReader(path)
    suspicious: list[dict[str, Any]] = []

    rules = RedactionRules(regexes=DEFAULT_REGEXES, paths=[])

    for i, ev in enumerate(reader.iter_events(), start=1):
        scrubbed, redacted_paths = redact(ev.payload, rules)
        # If redaction would change something but it's not already redacted, flag.
        if redacted_paths:
            # Look for any of those paths that are not already REDACTED.
            # (This is a lightweight heuristic for scaffold.)
            suspicious.append({"line": i, "paths": redacted_paths, "method": ev.method})

    return {"file": str(path), "suspicious": suspicious, "count": len(suspicious)}
