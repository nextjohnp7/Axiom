"""Command-line interface."""

from __future__ import annotations

import argparse
import difflib
import fnmatch
import hashlib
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
        "--diff",
        action="store_true",
        help="Show unified diff without writing files",
    )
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


def _load_ignore_patterns(root: Path) -> list[str]:
    """Load ignore patterns from ``.axiomignore`` in *root* (gitignore-style)."""
    ignore_file = root / ".axiomignore"
    if not ignore_file.is_file():
        return []
    patterns: list[str] = []
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    return patterns


def _is_ignored(path: Path, root: Path, patterns: list[str]) -> bool:
    """Return True if *path* should be skipped per ignore patterns."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    rel_str = str(rel)
    for pat in patterns:
        if fnmatch.fnmatch(rel_str, pat) or fnmatch.fnmatch(path.name, pat):
            return True
        # Match any subdirectory component.
        for part in rel.parts:
            if fnmatch.fnmatch(part, pat):
                return True
    return False


def _file_hash(path: str) -> str:
    """Return SHA-256 hex digest of file contents."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


_EXTENSION_LANGUAGE_MAP: dict[str, str] = {
    "js": "javascript",
    "jsx": "jsx",
    "ts": "typescript",
    "tsx": "tsx",
    "css": "css",
    "scss": "scss",
    "less": "less",
    "html": "html",
    "json": "json",
    "yaml": "yaml",
    "yml": "yml",
    "md": "markdown",
    "markdown": "markdown",
    "vue": "vue",
    "graphql": "graphql",
    "py": "python",
    "properties": "properties",
    "env": "dotenv",
}


def _language_for(path: str, registry: Registry) -> str:
    """Determine the language for a file path via its extension."""
    ext = Path(path).suffix.lstrip(".").lower()
    if not ext:
        raise UnsupportedLanguageError(f"No file extension for: {path}")
    # First check the registry for a direct extension match.
    try:
        lang = registry.language_for_extension(ext)
        if lang:
            return lang
    except UnsupportedLanguageError:
        pass
    # Fall back to the built-in map.
    lang = _EXTENSION_LANGUAGE_MAP.get(ext)
    if lang:
        return lang
    raise UnsupportedLanguageError(
        f"No formatter registered for extension .{ext} ({path})"
    )


def _has_known_extension(path: str) -> bool:
    """Return True if the file has an extension at all.

    Files with no extension (e.g. .axiomignore) are skipped silently.
    Files with an unknown extension still produce a normal error.
    """
    return bool(Path(path).suffix.lstrip("."))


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
    # Load .axiomignore from current working directory.
    ignore_patterns = _load_ignore_patterns(Path.cwd())
    # File hash cache: set of SHA-256 digests already formatted in this run.
    _seen_hashes: set[str] = set()
    for pattern in args.files:
        p = Path(pattern)
        if p.is_dir():
            for x in sorted(p.rglob("*")):
                if not x.is_file():
                    continue
                # Skip common VCS / dependency / build directories.
                if any(part in skip_dirs for part in x.parts):
                    continue
                # Skip .axiomignore patterns.
                if _is_ignored(x, Path.cwd(), ignore_patterns):
                    continue
                targets.append(str(x))
        else:
            # Skip .axiomignore patterns for explicit files too.
            if _is_ignored(p, Path.cwd(), ignore_patterns):
                continue
            targets.append(str(p))

    if not targets:
        parser.print_help(sys.stderr)
        return 2

    exit_code = 0
    for target in targets:
        # Skip files with no extension (e.g. .axiomignore).
        if not _has_known_extension(target):
            continue
        # Hash cache: skip if file content hasn't changed since last format.
        try:
            current_hash = _file_hash(target)
        except OSError:
            print(f"error: {target}: cannot read file.", file=sys.stderr)
            exit_code = 1
            continue
        if current_hash in _seen_hashes:
            print(f"unchanged: {target}")
            continue
        _seen_hashes.add(current_hash)

        try:
            if args.diff:
                # Show unified diff without writing to disk.
                source = Path(target).read_text(encoding="utf-8")
                try:
                    formatted = engine.format_source(
                        source, _language_for(target, registry)
                    )
                except FormatterError as exc:
                    print(
                        f"error: {target}: {_format_error(exc)}",
                        file=sys.stderr,
                    )
                    exit_code = 1
                    continue
                if source == formatted:
                    print(f"unchanged: {target}")
                else:
                    diff = difflib.unified_diff(
                        source.splitlines(keepends=True),
                        formatted.splitlines(keepends=True),
                        fromfile=f"{target} (original)",
                        tofile=f"{target} (formatted)",
                    )
                    sys.stdout.writelines(diff)
                    exit_code = 1
            elif args.check:
                if not engine.check_file(target):
                    print(f"unformatted: {target}")
                    exit_code = 1
            else:
                engine.write_file(target)
                print(f"formatted: {target}")
        except (  # noqa: PERF203 — intentional: continue processing other files
            FileNotFoundError
        ):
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
