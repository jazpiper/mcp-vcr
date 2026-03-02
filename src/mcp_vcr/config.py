from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ExitCodes
from .redact import DEFAULT_REGEXES, RedactionRules


@dataclass(frozen=True)
class Config:
    redaction: RedactionRules


def load_config(path: str | Path | None) -> Config:
    """Load .mcp-vcr.yml rules.

    MVP supports:
      redact:
        regex: ["(?i)token", ...]
        paths: ["params.headers.Authorization", ...]

    If path is None, returns default rules.
    """
    if path is None:
        return Config(redaction=RedactionRules(regexes=DEFAULT_REGEXES, paths=[]))

    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(str(p))

    try:
        import yaml  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("PyYAML is required for --rules") from exc

    data: Any = yaml.safe_load(p.read_text(encoding="utf-8"))
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("rules file must be a mapping")

    redact_cfg = data.get("redact", {})
    if redact_cfg is None:
        redact_cfg = {}
    if not isinstance(redact_cfg, dict):
        raise ValueError("redact must be a mapping")

    regex_list = redact_cfg.get("regex", [])
    paths_list = redact_cfg.get("paths", [])

    if regex_list is None:
        regex_list = []
    if paths_list is None:
        paths_list = []

    if not isinstance(regex_list, list) or not all(isinstance(x, str) for x in regex_list):
        raise ValueError("redact.regex must be a list of strings")
    if not isinstance(paths_list, list) or not all(isinstance(x, str) for x in paths_list):
        raise ValueError("redact.paths must be a list of strings")

    rules = RedactionRules.from_strings(regex_list, paths_list)
    return Config(redaction=rules)
