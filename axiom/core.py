"""Core formatting engine.

Orchestrates parsing, formatting, and printing via the formatter registry.
"""

from __future__ import annotations

from pathlib import Path

from .config import Config
from .errors import (
    FormatterError,
    UnsupportedLanguageError,
    ParseError,
)
from .formatters.registry import Registry


class Engine:
    """Deterministic formatting engine.

    Never overwrites files unless explicitly asked via write_file.
    """

    def __init__(
        self,
        registry: Registry | None = None,
        config: Config | None = None,
    ) -> None:
        self.registry = registry or Registry()
        self.config = config or Config.defaults()

    def format_source(self, source: str, language: str) -> str:
        """Format a source string for the given language."""
        formatter = self.registry.get_for_language(language)
        return formatter.format(source, self.config, language)

    def format_file(self, path: str) -> str:
        """Return formatted contents for a file without writing to disk."""
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        source = p.read_text(encoding="utf-8")
        formatter = self.registry.get_for_file(str(p))
        language = self.registry.language_for_extension(
            p.suffix.lstrip(".").lower()
        )
        return formatter.format(source, self.config, language)

    def check_file(self, path: str) -> bool:
        """Return True if file is already formatted (no changes needed)."""
        try:
            formatted = self.format_file(path)
        except (UnsupportedLanguageError, ParseError):
            return False
        return Path(path).read_text(encoding="utf-8") == formatted

    def write_file(self, path: str) -> str:
        """Format a file and write the result back to disk.

        Returns the formatted contents.
        """
        formatted = self.format_file(path)
        Path(path).write_text(formatted, encoding="utf-8")
        return formatted
