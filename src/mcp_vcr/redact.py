from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

REDACTED = "[REDACTED]"


@dataclass
class RedactionRules:
    regexes: list[re.Pattern]
    paths: list[str]

    @staticmethod
    def from_strings(regexes: list[str], paths: list[str]) -> "RedactionRules":
        compiled: list[re.Pattern] = []
        for s in regexes:
            compiled.append(re.compile(s))
        return RedactionRules(regexes=compiled, paths=paths)


DEFAULT_REGEX_STRINGS = [
    r"(?i)token",
    r"(?i)password",
    r"(?i)apikey",
    r"(?i)secret",
    r"(?i)authorization",
    r"(?i)bearer",
    r"(?i)credential",
]
DEFAULT_REGEXES = [re.compile(s) for s in DEFAULT_REGEX_STRINGS]


def _should_redact_key(key: str, regexes: Iterable[re.Pattern]) -> bool:
    return any(r.search(key) for r in regexes)


def redact(
    obj: Any,
    rules: RedactionRules,
    redacted_paths: list[str] | None = None,
    base_path: str = "",
    *,
    record_existing: bool = True,
) -> tuple[Any, list[str]]:
    """Mask values (do not delete keys). Returns (new_obj, redacted_paths).

    - If record_existing=False, paths are only recorded when a value is actually replaced
      (useful for scrub checks).
    """
    if redacted_paths is None:
        redacted_paths = []

    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            path = f"{base_path}.{k}" if base_path else k
            match = _should_redact_key(k, rules.regexes) or path in rules.paths
            if match:
                # If already redacted and caller doesn't want to record existing, keep as-is.
                if v == REDACTED:
                    out[k] = v
                    if record_existing:
                        redacted_paths.append(path)
                else:
                    out[k] = REDACTED
                    redacted_paths.append(path)
            else:
                out[k], redacted_paths = redact(v, rules, redacted_paths, path, record_existing=record_existing)
        return out, redacted_paths

    if isinstance(obj, list):
        out_list = []
        for i, v in enumerate(obj):
            path = f"{base_path}[{i}]" if base_path else f"[{i}]"
            out_v, redacted_paths = redact(v, rules, redacted_paths, path, record_existing=record_existing)
            out_list.append(out_v)
        return out_list, redacted_paths

    return obj, redacted_paths
