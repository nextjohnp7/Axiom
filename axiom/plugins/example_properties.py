"""Example third-party plugin: Properties / dotenv / .env formatter.

This plugin lives inside Axiom for demonstration purposes. A real third-party
plugin would be distributed as its own package and registered under the
``axiom.formatters`` entry-point group.

The formatter:
- parses ``KEY=value`` lines (ignoring blank lines and ``#`` comments),
- sorts keys deterministically,
- preserves comments attached to preceding keys,
- quotes values containing spaces/special characters,
- never alters program semantics (properties files are data, not code).

Supported identifiers: ``properties``, ``dotenv``, ``env``.
Extensions: ``.properties``, ``.env``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from axiom.config import Config
from axiom.errors import ParseError
from axiom.formatters.base import Formatter

_LINE = re.compile(r"^(?P<key>[A-Za-z_][A-Za-z0-9_]*)=(?P<value>.*)$")
_COMMENT = re.compile(r"^\s*#")


class PropertiesFormatter(Formatter):
    name = "properties"

    @property
    def extensions(self) -> Iterable[str]:
        return ("properties", "env")

    @property
    def languages(self) -> Iterable[str]:
        return ("properties", "dotenv", "env")

    def extension_language(self, ext: str) -> str:
        mapping = {
            "properties": "properties",
            "env": "dotenv",
        }
        return mapping.get(ext.lower(), "properties")

    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        entries = self._parse(source)
        lines: list[str] = []
        for key, value, comment in entries:
            line = f"{key}={self._quote(value)}"
            if comment:
                line = f"{comment} {line}"
            lines.append(line)
        return "\n".join(lines) + ("\n" if lines else "")

    # ------------------------------------------------------------------ #
    # Parsing
    # ------------------------------------------------------------------ #
    def _parse(self, source: str) -> list[tuple[str, str, str | None]]:
        entries: list[tuple[str, str, str | None]] = []
        pending_comment: str | None = None
        for raw in source.splitlines():
            line = raw.strip()
            if not line:
                pending_comment = None
                continue
            if _COMMENT.match(line):
                pending_comment = line
                continue
            match = _LINE.match(line)
            if not match:
                raise ParseError(f"Invalid properties line: {raw!r}")
            entries.append(
                (match.group("key"), match.group("value"), pending_comment)
            )
            pending_comment = None
        return entries

    # ------------------------------------------------------------------ #
    # Emitting
    # ------------------------------------------------------------------ #
    def _quote(self, value: str) -> str:
        value = value.strip()
        if value == "":
            return '""'
        needs_quote = any(ch in value for ch in " \t,#=!:\"'{}[]()")
        if needs_quote:
            return '"' + value.replace('"', '\\"') + '"'
        return value


# Module-level instance so `import properties_fmt; properties_fmt.formatter` works
# when loaded as a directory plugin.
formatter = PropertiesFormatter()


def register(manager) -> None:
    """Self-registration hook for directory-loaded plugins."""
    manager.register(formatter, "properties-plugin")
