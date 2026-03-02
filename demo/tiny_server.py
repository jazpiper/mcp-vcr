#!/usr/bin/env python3
from __future__ import annotations

import json
import sys


def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except Exception:
            # invalid json
            continue

        if msg.get("jsonrpc") != "2.0":
            continue

        # notification
        if "method" in msg and "id" not in msg:
            # ignore
            continue

        # request
        if "method" in msg and "id" in msg:
            mid = msg.get("method")
            rid = msg.get("id")

            if mid == "initialize":
                send({
                    "jsonrpc": "2.0",
                    "id": rid,
                    "result": {
                        "protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                        "capabilities": {"tools": {}},
                    },
                })
                continue

            if mid == "tools/list":
                send({
                    "jsonrpc": "2.0",
                    "id": rid,
                    "result": {
                        "tools": [
                            {
                                "name": "echo",
                                "description": "Echo back input",
                                "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                            }
                        ]
                    },
                })
                continue

            if mid == "tools/call":
                params = msg.get("params", {})
                name = params.get("name")
                args = params.get("arguments", {})
                if name != "echo" or "text" not in args:
                    send({
                        "jsonrpc": "2.0",
                        "id": rid,
                        "error": {"code": -32602, "message": "Invalid params", "data": {"expected": "echo(text)"}},
                    })
                else:
                    send({
                        "jsonrpc": "2.0",
                        "id": rid,
                        "result": {"content": [{"type": "text", "text": args["text"]}]},
                    })
                continue

            # fallback method
            send({
                "jsonrpc": "2.0",
                "id": rid,
                "error": {"code": -32601, "message": "Method not found", "data": {"method": mid}},
            })
            continue

        # response: ignore


if __name__ == "__main__":
    main()
