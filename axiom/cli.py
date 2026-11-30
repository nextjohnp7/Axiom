"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Config
from .core import Engine
from .errors import FormatterError, UnsupportedLanguageError
from .formatters.json_fmt import JsonFormatter
from .formatters.yaml_fmt import YamlFormatter
from .formatters.prettier_fmt import PrettierFormatter
from .formatters.registry import Registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="axiom",
        description="Opinionated code formatter",
    )
    parser.add_argument("files", nargs="*", help="Files or directories to format")
    parser.add_argument(
        "--check", action="store_true", help="Check formatting without modifying files"
    )
    parser.add_argument(
        "--stdin", action="store_true", help="Read source from standard input"
    )
    parser.add_argument(
        "--language", help="Language identifier (required with --stdin)"
    )
    parser.add_argument("--config", help="Path to JSON config file")
    parser.add_argument(
        "--list-languages", action="store_true", help="List supported languages and exit"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = Config.load(args.config)
    registry = Registry()
    registry.register(JsonFormatter())
    registry.register(YamlFormatter())
    registry.register(PrettierFormatter())
    engine = Engine(registry=registry, config=config)

    if args.list_languages:
        for lang in registry.languages():
            print(lang)
        return 0

    if args.stdin:
        if not args.language:
            print("--language is required with --stdin", file=sys.stderr)
            return 2
        source = sys.stdin.read()
        try:
            print(engine.format_source(source, args.language), end="")
        except FormatterError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0

    targets: list[str] = []
    skip_dirs = {
        ".git", "node_modules", "__pycache__", ".pytest_cache",
        ".venv", "venv", "env", "build", "dist", ".eggs", "*.egg-info",
    }
    for pattern in args.files:
        p = Path(pattern)
        if p.is_dir():
            for x in sorted(p.rglob("*")):
                if not x.is_file():
                    continue
                # Skip common VCS / dependency / build directories.
                if any(part in skip_dirs for part in x.parts):
                    continue
                targets.append(str(x))
        else:
            targets.append(str(p))

    if not targets:
        parser.print_help(sys.stderr)
        return 2

    exit_code = 0
    for target in targets:
        try:
            if args.check:
                if not engine.check_file(target):
                    print(f"unformatted: {target}")
                    exit_code = 1
            else:
                engine.write_file(target)
                print(f"formatted: {target}")
        except UnsupportedLanguageError:
            continue
        except FormatterError as exc:
            print(f"error: {target}: {exc}", file=sys.stderr)
            exit_code = 1
        except OSError as exc:
            print(f"error: {target}: {exc}", file=sys.stderr)
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
