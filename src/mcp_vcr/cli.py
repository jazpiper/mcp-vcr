from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .errors import ExitCodes
from .proxy import ProxyOptions, run_record, run_replay
from .scrub import scrub_file


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mcp-vcr")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_proxy = sub.add_parser("proxy", help="Run as an MCP stdio proxy")
    p_proxy.add_argument("--mode", choices=["record", "replay"], required=True)
    p_proxy.add_argument("--cassette", required=True)
    p_proxy.add_argument("--strict", action="store_true", help="Fail on any mismatch (replay)")
    p_proxy.add_argument("--on-miss", choices=["error", "passthrough"], default="error")
    p_proxy.add_argument("--", dest="dashdash", action="store_true", help=argparse.SUPPRESS)
    p_proxy.add_argument("server_cmd", nargs=argparse.REMAINDER, help="Server command after --")

    p_scrub = sub.add_parser("scrub", help="Check a cassette for secrets (heuristic)")
    p_scrub.add_argument("file")
    p_scrub.add_argument("--check", action="store_true", help="Exit non-zero if suspicious")

    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.cmd == "proxy":
        opts = ProxyOptions(
            mode=args.mode,
            cassette=Path(args.cassette),
            strict=bool(args.strict),
            on_miss=str(args.on_miss),
        )

        if args.mode == "record":
            if not args.server_cmd:
                print("record mode requires a server command after --", file=sys.stderr)
                return ExitCodes.CASSETTE_SCHEMA_ERROR
            # strip leading '--' if present
            server_cmd = args.server_cmd
            if server_cmd and server_cmd[0] == "--":
                server_cmd = server_cmd[1:]
            return run_record(opts, server_cmd)

        if args.mode == "replay":
            return run_replay(opts)

    if args.cmd == "scrub":
        report = scrub_file(Path(args.file))
        if report["count"]:
            print(f"suspicious entries: {report['count']}")
            for item in report["suspicious"][:20]:
                print(f"- line {item['line']} method={item['method']} paths={item['paths']}")
            return 1 if args.check else 0
        print("ok")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
