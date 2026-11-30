"""Formatter registry and plugin management."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from ..errors import UnsupportedLanguageError
from .base import Formatter


class Registry:
    """Maps languages/extensions to formatters.

    Plugins register a Formatter instance; the core engine never imports
    language-specific formatters directly.
    """

    def __init__(self) -> None:
        self._by_extension: dict[str, Formatter] = {}
        self._by_language: dict[str, Formatter] = {}
        self._ext_to_language: dict[str, str] = {}

    def register(self, formatter: Formatter) -> None:
        for ext in formatter.extensions:
            key = ext.lower()
            self._by_extension[key] = formatter
            # Record the correct language for each extension.
            self._ext_to_language[key] = formatter.extension_language(ext)
        for lang in formatter.languages:
            self._by_language[lang.lower()] = formatter

    def language_for_extension(self, ext: str) -> str | None:
        """Return the primary language registered for an extension."""
        return self._ext_to_language.get(ext.lower())

    def get_for_language(self, language: str) -> Formatter:
        key = language.lower()
        if key in self._by_language:
            return self._by_language[key]
        raise UnsupportedLanguageError(
            f"No formatter registered for language: {language}"
        )

    def get_for_file(self, path: str) -> Formatter:
        ext = Path(path).suffix.lstrip(".").lower()
        if not ext:
            raise UnsupportedLanguageError(f"No file extension for: {path}")
        if ext in self._by_extension:
            return self._by_extension[ext]
        raise UnsupportedLanguageError(
            f"No formatter registered for extension .{ext} ({path})"
        )

    def languages(self) -> Iterable[str]:
        return sorted(self._by_language.keys())

    def extensions(self) -> Iterable[str]:
        return sorted(self._by_extension.keys())
