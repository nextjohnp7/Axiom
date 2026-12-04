"""JSON formatter using the standard library."""

from __future__ import annotations

import json
from collections.abc import Iterable

from ..config import Config
from ..errors import FormattingError, ParseError
from .base import Formatter


class JsonFormatter(Formatter):
    name = "json"

    @property
    def extensions(self) -> Iterable[str]:
        return ("json",)

    @property
    def languages(self) -> Iterable[str]:
        return ("json",)

    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        try:
            parsed = json.loads(source)
        except json.JSONDecodeError as exc:
            raise ParseError(f"Invalid JSON: {exc}") from exc
        try:
            return (
                json.dumps(
                    parsed,
                    indent=config.indent_width,
                    ensure_ascii=False,
                )
                + "\n"
            )
        except (TypeError, ValueError) as exc:
            raise FormattingError(f"Failed to format JSON: {exc}") from exc
