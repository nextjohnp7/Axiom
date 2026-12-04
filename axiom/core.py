"""Core formatting engine.

Orchestrates parsing, formatting, and printing via the formatter registry.
"""

from __future__ import annotations

from pathlib import Path

from .config import Config
from .errors import (
    ParseError,
    FormattingError,
    UnsupportedLanguageError,
)
from .formatters.registry import Registry


class Engine:
    """Deterministic formatting engine.

    Never overwrites files unless explicitly asked via write_file.

    Error contract:
    - ``FileNotFoundError`` — the target file does not exist.
    - ``UnsupportedLanguageError`` — no formatter for the language/extension.
    - ``ParseError`` — source cannot be parsed (invalid syntax).
    - ``FormattingError`` / ``FormatterTimeoutError`` — formatting failed after
      parsing (e.g. external binary timed out).
    ``check_file`` never masks a ``ParseError`` as "unformatted": parse errors
    propagate so callers can distinguish them from a genuine formatting diff.
    """

    def __init__(
        self,
        registry: Registry | None = None,
        config: Config | None = None,
    ) -> None:
        self.registry = registry or Registry()
        self.config = config or Config.defaults()

    def format_source(self, source: str, language: str) -> str:
        """Format a source string for the given language.

        Raises ``UnsupportedLanguageError`` if no formatter is registered for
        *language*. Raises ``ParseError``/``FormattingError`` on invalid source
        or formatter failure. These are never swallowed.
        """
        formatter = self.registry.get_for_language(language)
        return formatter.format(source, self.config, language)

    def format_file(self, path: str) -> str:
        """Return formatted contents for a file without writing to disk.

        Raises ``FileNotFoundError`` if *path* does not exist, and
        ``UnsupportedLanguageError`` if the file extension has no formatter.
        Parse/formatter errors propagate to the caller.
        """
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        source = p.read_text(encoding="utf-8")
        formatter = self.registry.get_for_file(str(p))
        language = self.registry.language_for_extension(p.suffix.lstrip(".").lower())
        if language is None:
            raise UnsupportedLanguageError(
                f"No formatter registered for extension .{p.suffix.lstrip('.').lower()} ({path})"
            )
        return formatter.format(source, self.config, language)

    def check_file(self, path: str) -> bool:
        """Return True if file is already formatted (no changes needed).

        A ``ParseError`` (invalid syntax) is NOT treated as "unformatted"; it
        propagates so callers can report it distinctly. Only a real formatting
        difference returns ``False``.
        """
        formatted = self.format_file(path)
        return Path(path).read_text(encoding="utf-8") == formatted

    def write_file(self, path: str) -> str:
        """Format a file and write the result back to disk.

        Returns the formatted contents. Propagates errors from ``format_file``.
        """
        formatted = self.format_file(path)
        Path(path).write_text(formatted, encoding="utf-8")
        return formatted
