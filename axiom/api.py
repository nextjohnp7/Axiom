"""Public programmatic API."""

from __future__ import annotations

from .config import Config
from .core import Engine
from .errors import FormatterError
from .formatters.json_fmt import JsonFormatter
from .formatters.yaml_fmt import YamlFormatter
from .formatters.prettier_fmt import PrettierFormatter
from .formatters.registry import Registry


class Axiom:
    """Stable public API surface.

    Example:
        >>> axiom = Axiom()
        >>> axiom.format_string('{"a":1}', "json")
        '{\\n  "a": 1\\n}'
    """

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.defaults()
        self._registry = Registry()
        self._registry.register(JsonFormatter())
        self._registry.register(YamlFormatter())
        self._registry.register(PrettierFormatter())
        self._engine = Engine(registry=self._registry, config=self.config)

    def format_string(self, source: str, language: str) -> str:
        return self._engine.format_source(source, language)

    def format_file(self, path: str) -> str:
        return self._engine.format_file(path)

    def check_file(self, path: str) -> bool:
        return self._engine.check_file(path)

    def write_file(self, path: str) -> str:
        return self._engine.write_file(path)

    @property
    def languages(self) -> list[str]:
        return sorted(self._registry.languages())
