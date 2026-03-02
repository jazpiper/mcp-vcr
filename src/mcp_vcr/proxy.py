from __future__ import annotations

import json
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Optional, Iterable

from .cassette import CassetteReader, CassetteWriter, CassetteSchemaError, event_from_payload
from .errors import ExitCodes
from .normalize import dumps_canonical
from .redact import RedactionRules, redact


@dataclass
class ProxyOptions:
    mode: str  # record|replay
    cassette: Path
    strict: bool = False
    on_miss: str = "error"  # error|passthrough (record only)


def _read_lines_bytes(stream: IO[bytes], *, stop_event: threading.Event, on_line) -> None:
    for raw in iter(stream.readline, b""):
        if stop_event.is_set():
            break
        if not raw:
            continue
        on_line(raw)


def run_record(opts: ProxyOptions, server_cmd: list[str], *, rules: RedactionRules) -> int:
    """Record mode: spawn server, forward raw traffic, write SCRUBBED cassette."""
    proc = subprocess.Popen(server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr)
    assert proc.stdin and proc.stdout

    writer = CassetteWriter(opts.cassette)
    lock = threading.Lock()
    stop = threading.Event()

    def handle_in(raw: bytes) -> None:
        # Forward raw bytes unchanged
        try:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                return
            payload = json.loads(line)
        except Exception:
            stop.set()
            return

        scrubbed, redacted_paths = redact(payload, rules, record_existing=True)
        ev = event_from_payload(direction="in", payload=scrubbed, redacted_paths=redacted_paths)
        with lock:
            writer.write(ev)

        proc.stdin.write(raw if raw.endswith(b"\n") else raw + b"\n")
        proc.stdin.flush()

    def handle_out(raw: bytes) -> None:
        try:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                return
            payload = json.loads(line)
        except Exception:
            stop.set()
            return

        scrubbed, redacted_paths = redact(payload, rules, record_existing=True)
        ev = event_from_payload(direction="out", payload=scrubbed, redacted_paths=redacted_paths)
        with lock:
            writer.write(ev)

        # Send raw bytes unchanged to client
        sys.stdout.buffer.write(raw if raw.endswith(b"\n") else raw + b"\n")
        sys.stdout.buffer.flush()

    t_in = threading.Thread(
        target=_read_lines_bytes,
        args=(sys.stdin.buffer,),
        kwargs={"stop_event": stop, "on_line": handle_in},
        daemon=True,
    )
    t_out = threading.Thread(
        target=_read_lines_bytes,
        args=(proc.stdout,),
        kwargs={"stop_event": stop, "on_line": handle_out},
        daemon=True,
    )

    t_in.start()
    t_out.start()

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

    return ExitCodes.OK if proc.returncode in (None, 0) and not stop.is_set() else ExitCodes.PARSE_ERROR


def run_replay(opts: ProxyOptions) -> int:
    """Replay mode: tape-driven strict replay from cassette (no server process)."""
    try:
        it = CassetteReader(opts.cassette).iter_events()
        current = next(it, None)
    except CassetteSchemaError:
        return ExitCodes.CASSETTE_SCHEMA_ERROR

    def emit(ev) -> None:
        sys.stdout.write(json.dumps(ev.payload, ensure_ascii=False, separators=(",", ":")) + "\n")
        sys.stdout.flush()

    def advance_out() -> None:
        nonlocal current
        while current is not None and current.dir == "out":
            emit(current)
            current = next(it, None)

    # Emit initial server->client messages if any
    advance_out()

    for raw in iter(sys.stdin.buffer.readline, b""):
        if current is None:
            return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK

        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue

        # Ensure we are expecting an incoming message
        if current.dir != "in":
            advance_out()
            if current is None:
                return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK
            if current.dir != "in":
                return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK

        try:
            got = json.loads(line)
        except Exception:
            return ExitCodes.PARSE_ERROR

        if dumps_canonical(got) != dumps_canonical(current.payload):
            return ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK

        current = next(it, None)
        advance_out()

    # EOF from client
    return ExitCodes.OK if current is None else (ExitCodes.REPLAY_MISMATCH if opts.strict else ExitCodes.OK)
