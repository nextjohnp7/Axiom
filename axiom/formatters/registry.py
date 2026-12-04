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

    Conflicts (two different formatters claiming the same extension or
    language) are recorded in ``conflicts`` so callers can detect unexpected
    fallback behaviour rather than silently letting the last registration win.
    """

    def __init__(self) -> None:
        self._by_extension: dict[str, Formatter] = {}
        self._by_language: dict[str, Formatter] = {}
        self._ext_to_language: dict[str, str] = {}
        self._conflicts: list[str] = []

    @property
    def conflicts(self) -> list[str]:
        """Human-readable descriptions of extension/language conflicts."""
        return list(self._conflicts)

    def register(self, formatter: Formatter) -> None:
        for ext in formatter.extensions:
            key = ext.lower()
            existing = self._by_extension.get(key)
            if existing is not None and existing is not formatter:
                self._conflicts.append(
                    f"extension .{ext}: {existing.name!r} and {formatter.name!r} "
                    f"both claim it (last registration wins)"
                )
            self._by_extension[key] = formatter
            # Record the correct language for each extension.
            self._ext_to_language[key] = formatter.extension_language(ext)
        for lang in formatter.languages:
            key = lang.lower()
            existing = self._by_language.get(key)
            if existing is not None and existing is not formatter:
                self._conflicts.append(
                    f"language {lang}: {existing.name!r} and {formatter.name!r} "
                    f"both claim it (last registration wins)"
                )
            self._by_language[key] = formatter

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
