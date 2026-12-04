"""Custom exceptions for the Axiom formatter.

Every exception carries a human-readable message and, when useful, a
``recovery`` hint that CLI/playground surfaces can show to the user so they
know exactly what to install or configure.
"""


class FormatterError(Exception):
    """Base exception for all formatter errors.

    Attributes:
        message: Human-readable description of what went wrong.
        recovery: Optional suggested recovery step for the user.
    """

    def __init__(self, message: str, recovery: str | None = None) -> None:
        self.message = message
        self.recovery = recovery
        super().__init__(message)

    def __str__(self) -> str:
        base = self.message
        if self.recovery:
            base = f"{base} ({self.recovery})"
        return base


class UnsupportedLanguageError(FormatterError):
    """Raised when no formatter is registered for a language or file."""


class ParseError(FormatterError):
    """Raised when source code cannot be parsed."""


class FormattingError(FormatterError):
    """Raised when formatting fails after parsing (e.g. timeout)."""


class ConfigError(FormatterError):
    """Raised when configuration fails type/range validation."""


class ExecutableNotFoundError(UnsupportedLanguageError):
    """Raised when an external formatter binary (Prettier/Black) is missing."""


class FormatterTimeoutError(FormattingError):
    """Raised when an external formatter exceeds its maximum timeout."""
