from __future__ import annotations

import json
from typing import Any


def normalize_json(obj: Any) -> Any:
    """Recursively sort dict keys for stable comparisons."""
    if isinstance(obj, dict):
        return {k: normalize_json(obj[k]) for k in sorted(obj.keys())}
    if isinstance(obj, list):
        return [normalize_json(x) for x in obj]
    return obj


def dumps_canonical(obj: Any) -> str:
    """Stable JSON dump: sorted keys, no whitespace."""
    return json.dumps(normalize_json(obj), ensure_ascii=False, separators=(",", ":"))
