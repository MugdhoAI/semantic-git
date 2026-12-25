"""Command line entry point: ``semantic-git check <message>``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import DEFAULT_CONFIG_PATH, load_rules, write_default_config
from .parser import parse_message
from .validator import validate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="semantic-git",
        description="Validate commit messages against the semantic format.",
    )
    parser.add_argument(
        "--version", action="version", version=f"semantic-git {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    check = subparsers.add_parser(
        "check", help="validate one commit message"
    )
    check.add_argument(
        "message", nargs="?", default=None,
        help="the commit message to validate",
    )
    check.add_argument(
        "--file",
        type=Path,
        default=None,
        help="read the commit message from a file instead",
    )
    check.add_argument(
        "--stdin",
        action="store_true",
        help="read the commit message from standard input instead",
    )
    check.add_argument(
        "--quiet",
        action="store_true",
        help="print nothing, report only through the exit status",
    )
    check.add_argument(
        "--config",
        type=Path,
        default=None,
        help="path to a semantic-git.toml config file",
    )
    init = subparsers.add_parser(
        "init", help="write a starter semantic-git.toml config file"
    )
    init.add_argument(
        "--path",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="where to write the config file (default: semantic-git.toml)",
    )
    init.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing config file",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns 0 for a pass, 1 for a fail, 2 for a usage error."""
    args = build_parser().parse_args(argv)
    if args.command == "init":
        try:
            written = write_default_config(args.path, force=args.force)
        except FileExistsError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"Wrote {written}")
        return 0
    if args.command == "check":
        sources = sum(
            [args.message is not None, args.file is not None, args.stdin]
        )
        if sources != 1:
            build_parser().error(
                "check needs exactly one of a message, --file, or --stdin"
            )
        message = args.message
        if args.stdin:
            message = sys.stdin.read()
        if args.file is not None:
            try:
                message = args.file.read_text(encoding="utf-8")
            except OSError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
        try:
            rules = load_rules(args.config)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        result = validate(parse_message(message), rules)
        if args.quiet:
            return 0 if result.passed else 1
        header = next(
            (
                line.strip()
                for line in message.splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ),
            "",
        )
        if result.passed:
            print(f"PASS: {header}")
            return 0
        print(f"FAIL: {header}")
        for reason in result.reasons:
            print(f"  - {reason}")
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
