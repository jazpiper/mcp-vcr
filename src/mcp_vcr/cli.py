from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .errors import ExitCodes
from .proxy import ProxyOptions, run_record, run_replay
from .scrub import scrub_check, scrub_rewrite


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mcp-vcr")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_proxy = sub.add_parser("proxy", help="Run as an MCP stdio proxy")
    p_proxy.add_argument("--mode", choices=["record", "replay"], required=True)
    p_proxy.add_argument("--cassette", required=True)
    p_proxy.add_argument("--strict", action="store_true", help="Fail on any mismatch (replay)")
    p_proxy.add_argument("--on-miss", choices=["error", "passthrough"], default="error")
    p_proxy.add_argument("--rules", help="Path to .mcp-vcr.yml")
    p_proxy.add_argument("--normalize", action="store_true", default=True, help="Canonical JSON normalization (MVP: always on)")
    p_proxy.add_argument("--no-normalize", action="store_false", dest="normalize", help="Disable normalization (not recommended)")
    p_proxy.add_argument("--verbose", action="store_true")
    p_proxy.add_argument("server_cmd", nargs=argparse.REMAINDER, help="Server command after --")

    p_scrub = sub.add_parser("scrub", help="Check/rewrite a cassette with redaction rules")
    p_scrub.add_argument("file")
    p_scrub.add_argument("--rules", help="Path to .mcp-vcr.yml")
    p_scrub.add_argument("--check", action="store_true", help="Exit non-zero if suspected secrets remain")
    p_scrub.add_argument("--out", help="Write rewritten cassette to this path")

    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.cmd == "proxy":
        try:
            cfg = load_config(args.rules)
        except FileNotFoundError as exc:
            print(f"rules file not found: {exc}", file=sys.stderr)
            return ExitCodes.RULES_ERROR
        except Exception as exc:
            print(f"rules/config error: {exc}", file=sys.stderr)
            return ExitCodes.RULES_ERROR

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
            server_cmd = args.server_cmd
            if server_cmd and server_cmd[0] == "--":
                server_cmd = server_cmd[1:]
            return run_record(opts, server_cmd, rules=cfg.redaction)

        if args.mode == "replay":
            if args.on_miss == "passthrough":
                print("replay mode does not support --on-miss passthrough", file=sys.stderr)
                return ExitCodes.RULES_ERROR
            return run_replay(opts)

    if args.cmd == "scrub":
        try:
            cfg = load_config(args.rules)
        except FileNotFoundError as exc:
            print(f"rules file not found: {exc}", file=sys.stderr)
            return ExitCodes.RULES_ERROR
        except Exception as exc:
            print(f"rules/config error: {exc}", file=sys.stderr)
            return ExitCodes.RULES_ERROR

        in_path = Path(args.file)

        if args.out:
            scrub_rewrite(in_path, Path(args.out), cfg.redaction)

        report = scrub_check(in_path, cfg.redaction)
        if report["count"]:
            print(f"suspicious entries: {report['count']}")
            for item in report["suspicious"][:20]:
                print(f"- line {item['line']} method={item['method']} paths={item['paths']}")
            return ExitCodes.SECRETS_FOUND if args.check else ExitCodes.OK

        print("ok")
        return ExitCodes.OK

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
