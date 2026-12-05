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
        self._overrides: list[str] = []
        self._shadows: list[str] = []

    @property
    def conflicts(self) -> list[str]:
        """Human-readable descriptions of extension/language conflicts."""
        return list(self._conflicts)

    @property
    def overrides(self) -> list[str]:
        """Human-readable descriptions of intentional formatter overrides."""
        return list(self._overrides)

    @property
    def shadows(self) -> list[str]:
        """Formatters registered but unavailable (missing external binary)."""
        return list(self._shadows)

    def register(self, formatter: Formatter, override: bool = False) -> None:
        for ext in formatter.extensions:
            key = ext.lower()
            existing = self._by_extension.get(key)
            if existing is not None and existing is not formatter:
                if override:
                    self._overrides.append(
                        f"extension .{ext}: {existing.name!r} overridden by "
                        f"{formatter.name!r}"
                    )
                else:
                    self._conflicts.append(
                        f"extension .{ext}: {existing.name!r} and "
                        f"{formatter.name!r} both claim it "
                        f"(last registration wins)"
                    )
            self._by_extension[key] = formatter
            # Record the correct language for each extension.
            self._ext_to_language[key] = formatter.extension_language(ext)
        for lang in formatter.languages:
            key = lang.lower()
            existing = self._by_language.get(key)
            if existing is not None and existing is not formatter:
                if override:
                    self._overrides.append(
                        f"language {lang}: {existing.name!r} overridden by "
                        f"{formatter.name!r}"
                    )
                else:
                    self._conflicts.append(
                        f"language {lang}: {existing.name!r} and "
                        f"{formatter.name!r} both claim it "
                        f"(last registration wins)"
                    )
            self._by_language[key] = formatter

        # Detect shadows: formatter registered but external binary unavailable.
        if not formatter.is_available():
            claimed = ", ".join(sorted(set(formatter.extensions)))
            self._shadows.append(
                f"{formatter.name!r} ({claimed}): external binary not available"
            )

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

    def summary(self) -> dict:
        """Return a full registry health summary.

        Keys:
        - loaded: languages that have an available formatter.
        - shadows: formatters registered but unavailable (missing binary).
        - conflicts: extension/language claims between formatters.
        - overrides: intentional formatter replacements.
        """
        loaded = [
            lang
            for lang in self.languages()
            if self._by_language[lang.lower()].is_available()
        ]
        return {
            "loaded": sorted(loaded),
            "shadows": self.shadows,
            "conflicts": self.conflicts,
            "overrides": self.overrides,
        }
