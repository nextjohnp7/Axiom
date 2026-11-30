"""Custom exceptions for the Axiom formatter."""


class FormatterError(Exception):
    """Base exception for all formatter errors."""


class UnsupportedLanguageError(FormatterError):
    """Raised when no formatter is registered for a language or file."""


class ParseError(FormatterError):
    """Raised when source code cannot be parsed."""


class FormattingError(FormatterError):
    """Raised when formatting fails after parsing."""
