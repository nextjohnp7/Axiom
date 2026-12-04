"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Config
from .core import Engine
from .errors import (
    ConfigError,
    ExecutableNotFoundError,
    FormatterError,
    FormatterTimeoutError,
    ParseError,
    UnsupportedLanguageError,
)
from .formatters.registry import Registry
from .plugins.manager import PluginManager, default_registry

#: Recovery hints keyed by formatter name / language.
_RECOVERY_HINTS: dict[str, str] = {
    "prettier": (
        "Prettier is not installed. Install it with "
        "`npm install --save-dev prettier` or set PRETTIER_BIN to the "
        "prettier executable."
    ),
    "python": (
        "Black is not installed. Install it with "
        "`pip install axiom[python]` or set BLACK_BIN to the black executable."
    ),
    "yaml": (
        "ruamel.yaml is not installed. Install it with `pip install axiom[yaml]`."
    ),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="axiom",
        description="Opinionated code formatter",
    )
    parser.add_argument(
        "files", nargs="*", help="Files or directories to format"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check formatting without modifying files",
    )
    parser.add_argument(
        "--stdin", action="store_true", help="Read source from standard input"
    )
    parser.add_argument(
        "--language", help="Language identifier (required with --stdin)"
    )
    parser.add_argument("--config", help="Path to JSON config file")
    parser.add_argument(
        "--list-languages",
        action="store_true",
        help="List supported languages and exit",
    )
    return parser


def _format_error(exc: Exception, target: str | None = None) -> str:
    """Build a user-facing error message with a recovery hint when available."""
    prefix = f"{target}: " if target else ""
    if isinstance(exc, FileNotFoundError):
        return f"{prefix}file not found."
    if isinstance(exc, ConfigError):
        return f"{prefix}invalid configuration: {exc.message}"
    if isinstance(exc, ExecutableNotFoundError):
        return f"{prefix}{exc.message}"
    if isinstance(exc, UnsupportedLanguageError):
        hint = _recovery_for(exc)
        return f"{prefix}{exc.message}" + (f" {hint}" if hint else "")
    if isinstance(exc, ParseError):
        return f"{prefix}invalid syntax: {exc.message}"
    if isinstance(exc, FormatterTimeoutError):
        return f"{prefix}formatter timed out: {exc.message}"
    if isinstance(exc, FormatterError):
        return f"{prefix}{exc.message}"
    return f"{prefix}{exc}"


def _recovery_for(exc: UnsupportedLanguageError) -> str | None:
    """Best-effort recovery hint for a missing/unsupported formatter."""
    message = str(exc).lower()
    for key, hint in _RECOVERY_HINTS.items():
        if key in message:
            return hint
    if "pip install axiom" in message:
        return "Install the matching extra, e.g. `pip install axiom[yaml]`."
    return None


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Config load can raise ConfigError for an invalid JSON config file.
    try:
        config = Config.load(args.config)
    except ConfigError as exc:
        print(
            f"error: invalid config {args.config}: {exc.message}",
            file=sys.stderr,
        )
        return 1
    except (OSError, ValueError) as exc:
        print(
            f"error: cannot read config {args.config}: {exc}", file=sys.stderr
        )
        return 1

    registry: Registry
    manager: PluginManager
    registry, manager = default_registry()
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
            print(f"error: {_format_error(exc)}", file=sys.stderr)
            return 1
        return 0

    targets: list[str] = []
    skip_dirs = {
        ".git",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".venv",
        "venv",
        "env",
        "build",
        "dist",
        ".eggs",
        "*.egg-info",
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
        except (
            FileNotFoundError
        ):  # noqa: PERF203 — intentional: continue processing other files
            print(f"error: {target}: file not found.", file=sys.stderr)
            exit_code = 1
        except ConfigError as exc:
            print(
                f"error: {target}: invalid configuration: {exc.message}",
                file=sys.stderr,
            )
            exit_code = 1
        except ExecutableNotFoundError as exc:
            print(f"error: {target}: {exc.message}", file=sys.stderr)
            exit_code = 1
        except UnsupportedLanguageError as exc:
            hint = _recovery_for(exc)
            print(
                f"error: {target}: {exc.message}"
                + (f" {hint}" if hint else ""),
                file=sys.stderr,
            )
            exit_code = 1
        except ParseError as exc:
            print(
                f"error: {target}: invalid syntax: {exc.message}",
                file=sys.stderr,
            )
            exit_code = 1
        except FormatterTimeoutError as exc:
            print(
                f"error: {target}: formatter timed out: {exc.message}",
                file=sys.stderr,
            )
            exit_code = 1
        except FormatterError as exc:
            print(f"error: {target}: {exc.message}", file=sys.stderr)
            exit_code = 1
        except OSError as exc:
            print(f"error: {target}: {exc}", file=sys.stderr)
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
