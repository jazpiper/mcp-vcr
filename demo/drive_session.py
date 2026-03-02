#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys


def send(proc, obj):
    proc.stdin.write((json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
    proc.stdin.flush()


def recv(proc):
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("EOF")
    return json.loads(line.decode("utf-8"))


def main(cmd):
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr)
    assert proc.stdin and proc.stdout

    # initialize
    send(proc, {"jsonrpc": "2.0", "id": "1", "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}}})
    r1 = recv(proc)
    assert r1.get("id") == "1" and "result" in r1

    # initialized notification
    send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

    # tools/list
    send(proc, {"jsonrpc": "2.0", "id": "2", "method": "tools/list", "params": {}})
    r2 = recv(proc)
    assert r2.get("id") == "2" and "result" in r2

    # tools/call success
    send(proc, {"jsonrpc": "2.0", "id": "3", "method": "tools/call", "params": {"name": "echo", "arguments": {"text": "hello"}}})
    r3 = recv(proc)
    assert r3.get("id") == "3" and "result" in r3

    # tools/call error
    send(proc, {"jsonrpc": "2.0", "id": "4", "method": "tools/call", "params": {"name": "echo", "arguments": {}}})
    r4 = recv(proc)
    assert r4.get("id") == "4" and "error" in r4

    proc.terminate()
    proc.wait(timeout=2)


if __name__ == "__main__":
    # usage: drive_session.py -- <cmd...>
    if "--" in sys.argv:
        i = sys.argv.index("--")
        cmd = sys.argv[i + 1 :]
    else:
        cmd = sys.argv[1:]
    if not cmd:
        raise SystemExit("usage: drive_session.py -- <cmd...>")
    main(cmd)
