from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
import os
from pathlib import Path
from typing import Any, Literal, Iterator

from .jsonrpc import parse_jsonrpc

Dir = Literal["in", "out"]
EventType = Literal["request", "response", "notification"]


class CassetteSchemaError(ValueError):
    pass


@dataclass(frozen=True)
class CassetteEvent:
    v: int
    ts: str
    dir: Dir
    type: EventType
    id: str | int | None
    method: str
    payload: dict[str, Any]
    redacted: list[str]


def now_iso_utc() -> str:
    fixed = os.environ.get("MCP_VCR_FIXED_TS")
    if fixed:
        return fixed
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def event_from_payload(*, direction: Dir, payload: dict[str, Any], redacted_paths: list[str]) -> CassetteEvent:
    pm = parse_jsonrpc(payload)
    method = pm.method or payload.get("method") or ""
    return CassetteEvent(
        v=1,
        ts=now_iso_utc(),
        dir=direction,
        type=pm.type,
        id=pm.id,
        method=str(method),
        payload=payload,
        redacted=sorted(set(redacted_paths)),
    )


def _require(obj: dict[str, Any], key: str) -> Any:
    if key not in obj:
        raise CassetteSchemaError(f"missing field: {key}")
    return obj[key]


def validate_event_obj(obj: Any) -> CassetteEvent:
    if not isinstance(obj, dict):
        raise CassetteSchemaError("event must be an object")

    v = int(_require(obj, "v"))
    if v != 1:
        raise CassetteSchemaError(f"unsupported cassette version: {v}")

    ts = str(_require(obj, "ts"))
    dirv = _require(obj, "dir")
    if dirv not in ("in", "out"):
        raise CassetteSchemaError("dir must be 'in' or 'out'")

    typ = _require(obj, "type")
    if typ not in ("request", "response", "notification"):
        raise CassetteSchemaError("type must be request|response|notification")

    payload = _require(obj, "payload")
    if not isinstance(payload, dict):
        raise CassetteSchemaError("payload must be an object")

    # Validate it's JSON-RPC (shape)
    parse_jsonrpc(payload)

    method = str(obj.get("method", payload.get("method", "")) or "")

    redacted = obj.get("redacted", [])
    if not isinstance(redacted, list) or not all(isinstance(x, str) for x in redacted):
        raise CassetteSchemaError("redacted must be list[str]")

    return CassetteEvent(
        v=v,
        ts=ts,
        dir=dirv,
        type=typ,
        id=obj.get("id"),
        method=method,
        payload=payload,
        redacted=list(redacted),
    )


class CassetteWriter:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("a", encoding="utf-8")

    def write(self, ev: CassetteEvent) -> None:
        self._fh.write(json.dumps(ev.__dict__, ensure_ascii=False, separators=(",", ":")) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()


class CassetteReader:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def iter_events(self) -> Iterator[CassetteEvent]:
        with self.path.open("r", encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception as exc:
                    raise CassetteSchemaError(f"invalid JSON on line {line_no}") from exc
                try:
                    yield validate_event_obj(obj)
                except CassetteSchemaError as exc:
                    raise CassetteSchemaError(f"schema error on line {line_no}: {exc}") from exc
