"""YAML formatter using ruamel.yaml (comment-preserving)."""

from __future__ import annotations

import io
from collections.abc import Iterable

from ..config import Config
from ..errors import FormatterError, FormattingError, ParseError
from .base import Formatter


class YamlFormatter(Formatter):
    name = "yaml"

    @property
    def extensions(self) -> Iterable[str]:
        return ("yaml", "yml")

    @property
    def languages(self) -> Iterable[str]:
        return ("yaml", "yml")

    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        # Lazy import: ruamel.yaml is an optional dependency.
        try:
            from ruamel.yaml import YAML
            from ruamel.yaml.error import YAMLError
        except ImportError as exc:
            raise FormatterError(
                "YAML formatting requires ruamel.yaml. Install it with "
                "`pip install axiom[yaml]`"
            ) from exc
        try:
            parsed = YAML(typ="safe").load(source)
        except YAMLError as exc:
            raise ParseError(f"Invalid YAML: {exc}") from exc
        if parsed is None:
            return ""
        try:
            yaml = YAML()
            yaml.default_flow_style = False
            yaml.indent(
                mapping=config.indent_width,
                sequence=config.indent_width,
                offset=config.indent_width,
            )
            stream = io.StringIO()
            yaml.dump(parsed, stream)
            out = stream.getvalue()
            if not out.endswith("\n"):
                out += "\n"
            return out
        except (YAMLError, TypeError, ValueError) as exc:
            raise FormattingError(f"Failed to format YAML: {exc}") from exc
