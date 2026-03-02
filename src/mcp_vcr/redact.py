from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

REDACTED = "[REDACTED]"


@dataclass
class RedactionRules:
    regexes: list[re.Pattern]
    paths: list[str]


DEFAULT_REGEXES = [
    re.compile(r"(?i)token"),
    re.compile(r"(?i)password"),
    re.compile(r"(?i)apikey"),
    re.compile(r"(?i)secret"),
    re.compile(r"(?i)authorization"),
    re.compile(r"(?i)bearer"),
    re.compile(r"(?i)credential"),
]


def _should_redact_key(key: str, regexes: Iterable[re.Pattern]) -> bool:
    return any(r.search(key) for r in regexes)


def redact(obj: Any, rules: RedactionRules, redacted_paths: list[str] | None = None, base_path: str = "") -> tuple[Any, list[str]]:
    """Mask values (do not delete keys). Returns (new_obj, redacted_paths)."""
    if redacted_paths is None:
        redacted_paths = []

    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            path = f"{base_path}.{k}" if base_path else k
            if _should_redact_key(k, rules.regexes) or path in rules.paths:
                out[k] = REDACTED
                redacted_paths.append(path)
            else:
                out[k], redacted_paths = redact(v, rules, redacted_paths, path)
        return out, redacted_paths

    if isinstance(obj, list):
        out_list = []
        for i, v in enumerate(obj):
            path = f"{base_path}[{i}]" if base_path else f"[{i}]"
            out_v, redacted_paths = redact(v, rules, redacted_paths, path)
            out_list.append(out_v)
        return out_list, redacted_paths

    return obj, redacted_paths
