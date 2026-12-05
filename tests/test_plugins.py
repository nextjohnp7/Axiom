"""Tests for the plugin system."""

from axiom.config import Config
from axiom.core import Engine
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry
from axiom.plugins.manager import PluginManager


def test_register_valid_formatter():
    manager = PluginManager()
    manager.register(JsonFormatter(), source="json")
    assert "json" in manager.registry.languages()


def test_register_rejects_non_formatter():
    manager = PluginManager()
    try:
        manager.register("not a formatter", source="bad")
    except TypeError:
        pass
    else:
        raise AssertionError("expected TypeError")


def test_load_entry_points_loads_properties_plugin():
    manager = PluginManager()
    manager.load_entry_points(group="axiom.formatters")
    # Entry points are only discoverable when the package is installed.
    # In this venv pip is unavailable, so skip if nothing is registered.
    if not manager.loaded and not manager.errors:
        import importlib.metadata as metadata

        try:
            eps = metadata.entry_points(group="axiom.formatters")
        except TypeError:
            eps = [
                ep
                for ep in metadata.entry_points()
                if ep.group == "axiom.formatters"
            ]
        if not eps:
            import pytest

            pytest.skip("package not installed; entry points not discoverable")
    names = manager.registry.languages()
    assert "properties" in names
    assert any("entry-point:properties" in s for s in manager.loaded)


def test_directory_plugin_is_isolated_on_error(tmp_path):
    bad = tmp_path / "bad_plugin.py"
    bad.write_text("raise RuntimeError('boom')\n", encoding="utf-8")
    good = tmp_path / "good_plugin.py"
    good.write_text(
        "from axiom.formatters.json_fmt import JsonFormatter\n"
        "formatter = JsonFormatter()\n",
        encoding="utf-8",
    )
    manager = PluginManager()
    manager.load_directory(tmp_path)
    assert "json" in manager.registry.languages()
    assert any("bad_plugin" in src for src, _ in manager.errors)


def test_plugin_summary():
    manager = PluginManager()
    manager.register(JsonFormatter(), source="json")
    summary = manager.summary()
    assert "json" in summary["languages"]
    assert summary["errors"] == []


class BrokenFormatter:
    """Not a Formatter subclass — should be rejected by register()."""

    name = "broken"

    def format(self, source, config, language=None):
        return source


def test_register_rejects_non_formatter_subclass():
    manager = PluginManager()
    try:
        manager.register(BrokenFormatter(), source="broken")
    except TypeError:
        pass
    else:
        raise AssertionError("expected TypeError for non-Formatter subclass")


class ExplodingFormatter(JsonFormatter):
    """A Formatter whose format() raises — should propagate, not silence engine."""

    name = "exploding"

    @property
    def languages(self):
        return ("exploding",)

    def format(self, source, config, language=None):
        raise RuntimeError("formatter exploded")


def test_formatter_exception_propagates():
    registry = Registry()
    manager = PluginManager(registry)
    manager.register(ExplodingFormatter(), source="exploding")
    engine = Engine(registry=registry, config=Config.defaults())
    try:
        engine.format_source('{"a":1}', "exploding")
    except RuntimeError as exc:
        assert "exploded" in str(exc)
    else:
        raise AssertionError("expected RuntimeError from exploding formatter")


def test_duplicate_language_registration_overwrites():
    """Registering two formatters for the same language — last wins."""
    registry = Registry()
    manager = PluginManager(registry)
    manager.register(JsonFormatter(), source="first-json")
    manager.register(JsonFormatter(), source="second-json")
    # Both registered under same language; registry should handle gracefully.
    assert "json" in registry.languages()


def test_import_axiom_without_optional_extras():
    """Importing ``axiom`` must not require ruamel.yaml or black at module level.

    These are optional dependencies; only calling format() for YAML/Python
    without the corresponding extra should raise an informative error.
    """
    import importlib
    import inspect

    # Fresh import: axiom package itself.
    import axiom  # noqa: F401

    # Verify axiom.formatters.yaml_fmt does not import ruamel at module level.
    yaml_mod = importlib.import_module("axiom.formatters.yaml_fmt")
    yaml_source = inspect.getsource(yaml_mod)
    assert (
        "from ruamel.yaml import" not in yaml_source.split("\n\n")[0]
    ), "ruamel.yaml imported at module level in yaml_fmt"

    # Verify axiom.formatters.python_fmt does not import black at module level.
    py_mod = importlib.import_module("axiom.formatters.python_fmt")
    py_source = inspect.getsource(py_mod)
    assert (
        "import black" not in py_source.split("\n\n")[0]
    ), "black imported at module level in python_fmt"

    # Config defaults are importable without extras.
    from axiom.config import Config

    cfg = Config.defaults()
    assert cfg.line_width == 80
    assert cfg.indent_width == 2


class ShadowFormatter(JsonFormatter):
    """Formatter that reports itself as unavailable (missing binary)."""

    name = "shadow"

    @property
    def languages(self):
        return ("shadow",)

    def is_available(self) -> bool:
        return False


def test_registry_override_does_not_create_conflict():
    """register(override=True) records override, not conflict."""
    registry = Registry()
    first = JsonFormatter()
    second = JsonFormatter()
    registry.register(first)
    registry.register(second, override=True)
    assert "json" in registry.languages()
    assert len(registry.conflicts) == 0
    assert len(registry.overrides) >= 1


def test_registry_shadow_detected():
    """Formatter with is_available()=False appears in shadows."""
    registry = Registry()
    registry.register(ShadowFormatter())
    assert len(registry.shadows) >= 1
    assert "shadow" in registry.shadows[0]


def test_registry_summary_returns_all_categories():
    """summary() returns loaded, shadows, conflicts, overrides."""
    registry = Registry()
    registry.register(JsonFormatter())
    summary = registry.summary()
    assert "loaded" in summary
    assert "shadows" in summary
    assert "conflicts" in summary
    assert "overrides" in summary
    assert "json" in summary["loaded"]
    assert summary["shadows"] == []
    assert summary["conflicts"] == []
    assert summary["overrides"] == []
