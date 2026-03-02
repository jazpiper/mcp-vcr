from __future__ import annotations

import json
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Optional

from .cassette import CassetteReader, CassetteWriter, event_from_payload
from .errors import ExitCodes
from .normalize import dumps_canonical
from .redact import DEFAULT_REGEXES, RedactionRules, redact


@dataclass
class ProxyOptions:
    mode: str  # record|replay
    cassette: Path
    strict: bool = False
    on_miss: str = "error"  # error|passthrough (record only)


def _read_json_lines(stream: IO[bytes], *, stop_event: threading.Event, on_line) -> None:
    for raw in iter(stream.readline, b""):
        if stop_event.is_set():
            break
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        on_line(line)


def run_record(opts: ProxyOptions, server_cmd: list[str]) -> int:
    # Spawn server
    proc = subprocess.Popen(server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr)
    assert proc.stdin and proc.stdout

    rules = RedactionRules(regexes=DEFAULT_REGEXES, paths=[])
    writer = CassetteWriter(opts.cassette)
    lock = threading.Lock()
    stop = threading.Event()

    def handle_in(line: str) -> None:
        try:
            payload = json.loads(line)
        except Exception:
            stop.set();
            return
        scrubbed, redacted_paths = redact(payload, rules)
        ev = event_from_payload(direction="in", payload=scrubbed, redacted_paths=redacted_paths)
        with lock:
            writer.write(ev)
        proc.stdin.write((json.dumps(scrubbed, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
        proc.stdin.flush()

    def handle_out(line: str) -> None:
        try:
            payload = json.loads(line)
        except Exception:
            stop.set();
            return
        scrubbed, redacted_paths = redact(payload, rules)
        ev = event_from_payload(direction="out", payload=scrubbed, redacted_paths=redacted_paths)
        with lock:
            writer.write(ev)
        sys.stdout.write(json.dumps(scrubbed, ensure_ascii=False, separators=(",", ":")) + "\n")
        sys.stdout.flush()

    t_in = threading.Thread(target=_read_json_lines, args=(sys.stdin.buffer,), kwargs={"stop_event": stop, "on_line": handle_in}, daemon=True)
    t_out = threading.Thread(target=_read_json_lines, args=(proc.stdout,), kwargs={"stop_event": stop, "on_line": handle_out}, daemon=True)

    t_in.start(); t_out.start()
    try:
        while t_in.is_alive() and t_out.is_alive() and not stop.is_set():
            if proc.poll() is not None:
                break
            stop.wait(0.05)
    finally:
        stop.set()
        try:
            proc.terminate()
        except Exception:
            pass
        writer.close()

    return 0 if proc.returncode in (None, 0) and not stop.is_set() else ExitCodes.PARSE_ERROR


def run_replay(opts: ProxyOptions) -> int:
    reader = CassetteReader(opts.cassette)
    events = list(reader.iter_events())
    idx = 0

    def emit(ev):
        sys.stdout.write(json.dumps(ev.payload, ensure_ascii=False, separators=(",", ":")) + "\n")
        sys.stdout.flush()

    # Emit any initial out events
    while idx < len(events) and events[idx].dir == "out":
        emit(events[idx]); idx += 1

    for raw in iter(sys.stdin.buffer.readline, b""):
        if idx >= len(events):
            return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue

        ev = events[idx]
        if ev.dir != "in":
            # expected to emit; do it now
            while idx < len(events) and events[idx].dir == "out":
                emit(events[idx]); idx += 1
            if idx >= len(events):
                return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK
            ev = events[idx]

        try:
            got = json.loads(line)
        except Exception:
            return ExitCodes.PARSE_ERROR

        if dumps_canonical(got) != dumps_canonical(ev.payload):
            return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK

        idx += 1
        # emit any following outs
        while idx < len(events) and events[idx].dir == "out":
            emit(events[idx]); idx += 1

    return ExitCodes.OK if idx == len(events) else (ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK)
