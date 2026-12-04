"""Plugin discovery and management.

Responsibilities:
- Validate that a plugin exposes a ``Formatter`` instance.
- Load built-in and third-party plugins from Python entry points
  (group ``axiom.formatters``).
- Load plugins from a local directory (``.axiom-plugins/`` or a path).
- Isolate failures: one broken plugin never breaks the formatter engine.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from ..errors import FormatterError
from ..formatters.base import Formatter
from ..formatters.registry import Registry


class PluginError(FormatterError):
    """Raised when a plugin cannot be loaded."""


class PluginManager:
    """Discovers, validates, and registers formatter plugins."""

    def __init__(self, registry: Registry | None = None) -> None:
        self.registry = registry or Registry()
        self.loaded: list[str] = []  # sources that loaded OK
        self.errors: list[tuple[str, str]] = []  # (source, error message)

    # ------------------------------------------------------------------ #
    # Manual registration
    # ------------------------------------------------------------------ #
    def register(self, formatter: Formatter, source: str = "manual") -> None:
        """Register a single formatter instance.

        Raises ``TypeError`` if the object is not a ``Formatter``.
        """
        if not isinstance(formatter, Formatter):
            raise TypeError(
                f"Plugin {source!r} did not expose a Formatter instance "
                f"(got {type(formatter).__name__})"
            )
        self.registry.register(formatter)
        self.loaded.append(source)

    # ------------------------------------------------------------------ #
    # Entry-point discovery (installed third-party packages)
    # ------------------------------------------------------------------ #
    def load_entry_points(self, group: str = "axiom.formatters") -> None:
        """Load all formatters exposed under the given entry-point group.

        A plugin package exposes formatters like::

            [project.entry-points."axiom.formatters"]
            my-toml = "my_toml_plugin:TOMLFormatter"

        Each entry point may resolve to a ``Formatter`` instance, a class,
        or a callable that returns one. Failures are isolated per plugin.
        """
        try:
            from importlib import metadata  # Python 3.8+
        except ImportError:  # pragma: no cover - fallback for very old envs
            import importlib_metadata as metadata  # type: ignore

        try:
            entry_points = metadata.entry_points(group=group)
        except TypeError:  # older importlib.metadata: .select() not available
            entry_points = [
                ep for ep in metadata.entry_points() if ep.group == group
            ]

        for ep in entry_points:
            source = f"entry-point:{ep.name}"
            try:
                obj = ep.load()
                formatter = self._resolve_formatter(obj, source)
                self.register(formatter, source)
            except Exception as exc:  # isolate per-plugin failures
                self.errors.append((source, str(exc)))

    # ------------------------------------------------------------------ #
    # Directory discovery (local .axiom-plugins/ or custom path)
    # ------------------------------------------------------------------ #
    def load_directory(self, path: str | Path) -> None:
        """Import every ``.py`` file in *path* and register any formatters.

        Each file may expose:
        - a module-level variable named ``formatter`` (Formatter instance),
        - a callable named ``register(manager)`` that registers itself, or
        - a module-level subclass/instance of ``Formatter``.
        """
        plugin_dir = Path(path)
        if not plugin_dir.is_dir():
            return
        for module_file in sorted(plugin_dir.glob("*.py")):
            source = f"directory:{module_file.name}"
            try:
                module = self._import_file(module_file)
                formatter = self._find_formatter_in_module(module)
                if formatter is None:
                    # Maybe the module self-registers via register(manager).
                    register_fn = getattr(module, "register", None)
                    if callable(register_fn):
                        register_fn(self)
                        self.loaded.append(source)
                        continue
                    self.errors.append(
                        (
                            source,
                            "no Formatter instance or register() callable found",
                        )
                    )
                    continue
                self.register(formatter, source)
            except Exception as exc:  # isolate per-file failures
                self.errors.append((source, str(exc)))

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _resolve_formatter(obj: object, source: str) -> Formatter:
        if isinstance(obj, Formatter):
            return obj
        if isinstance(obj, type) and issubclass(obj, Formatter):
            return obj()
        if callable(obj):
            result = obj()
            if isinstance(result, Formatter):
                return result
        raise PluginError(
            f"{source} did not resolve to a Formatter (got {type(obj).__name__})"
        )

    @staticmethod
    def _import_file(path: Path) -> ModuleType:
        spec = importlib.util.spec_from_file_location(
            f"axiom_plugin_{path.stem}", path
        )
        if spec is None or spec.loader is None:
            raise PluginError(f"cannot load spec for {path}")
        module = importlib.util.module_from_spec(spec)
        # Unique module name so re-imports don't collide.
        module_name = f"axiom_plugin_{path.stem}_{abs(hash(path))}"
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module

    @staticmethod
    def _find_formatter_in_module(module: ModuleType) -> Formatter | None:
        # 1. explicit ``formatter`` instance
        formatter = getattr(module, "formatter", None)
        if isinstance(formatter, Formatter):
            return formatter
        # 2. any module-level Formatter instance
        for name in dir(module):
            if name.startswith("_"):
                continue
            value = getattr(module, name)
            if isinstance(value, Formatter):
                return value
        # 3. any Formatter subclass
        for name in dir(module):
            if name.startswith("_"):
                continue
            value = getattr(module, name)
            if isinstance(value, type) and issubclass(value, Formatter):
                return value()
        return None

    # ------------------------------------------------------------------ #
    # Summary
    # ------------------------------------------------------------------ #
    def summary(self) -> dict:
        return {
            "loaded": list(self.loaded),
            "errors": list(self.errors),
            "languages": sorted(self.registry.languages()),
            "extensions": sorted(self.registry.extensions()),
        }


def default_registry() -> tuple[Registry, PluginManager]:
    """Build the default registry with built-in formatters + entry points.

    Returns ``(registry, manager)`` where ``registry`` contains all
    discoverable formatters (built-in JSON/YAML/Prettier plus any third-party
    plugins registered under the ``axiom.formatters`` entry-point group) and
    ``manager`` is the PluginManager used to build it (useful for inspecting
    load errors via ``manager.summary()``).

    Built-in formatters are registered first; entry-point plugins are loaded
    afterwards and their failures are isolated per-plugin.
    """
    from ..formatters.json_fmt import JsonFormatter
    from ..formatters.prettier_fmt import PrettierFormatter
    from ..formatters.python_fmt import BlackFormatter
    from ..formatters.yaml_fmt import YamlFormatter

    registry = Registry()
    manager = PluginManager(registry)

    # Built-in formatters (always available, no external runtime import
    # failures at module load time).
    manager.register(JsonFormatter(), source="builtin:json")
    manager.register(YamlFormatter(), source="builtin:yaml")
    manager.register(PrettierFormatter(), source="builtin:prettier")
    manager.register(BlackFormatter(), source="builtin:python")

    # Third-party plugins via entry points (e.g. properties/dotenv).
    manager.load_entry_points(group="axiom.formatters")

    return registry, manager
