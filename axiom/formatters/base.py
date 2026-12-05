"""Abstract base class for language formatters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from ..config import Config


class Formatter(ABC):
    """A language-specific formatter.

    Implementations must be deterministic and must not alter program semantics.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable formatter name."""

    @property
    @abstractmethod
    def extensions(self) -> Iterable[str]:
        """File extensions handled (without leading dot)."""

    @property
    @abstractmethod
    def languages(self) -> Iterable[str]:
        """Language identifiers handled."""

    def supports(self, identifier: str) -> bool:
        """Return True if this formatter handles a language or extension."""
        ident = identifier.lower().lstrip(".")
        return ident in {e.lower() for e in self.extensions} or ident in {
            lang.lower() for lang in self.languages
        }

    def extension_language(self, ext: str) -> str:
        """Primary language for a given extension (default: first language)."""
        return self.languages[0] if self.languages else ext

    @abstractmethod
    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        """Return formatted source. Raises ParseError/FormattingError on failure.

        ``language`` is optional and helps multi-language formatters (e.g.
        Prettier) pick the right parser.
        """

    def is_available(self) -> bool:
        """Return True if this formatter can format source right now.

        Built-in formatters (stdlib-based) always return True. Formatters that
        wrap external binaries (Prettier, Black) should override this to check
        binary availability. Used by Registry to detect shadowed plugins.
        """
        return True
