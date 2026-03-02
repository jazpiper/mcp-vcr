from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from .jsonrpc import parse_jsonrpc

Dir = Literal["in", "out"]
EventType = Literal["request", "response", "notification"]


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

    def iter_events(self):
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                yield CassetteEvent(
                    v=int(obj["v"]),
                    ts=str(obj["ts"]),
                    dir=obj["dir"],
                    type=obj["type"],
                    id=obj.get("id"),
                    method=str(obj.get("method", "")),
                    payload=obj["payload"],
                    redacted=list(obj.get("redacted", [])),
                )
