"""Tests for the plugin system."""

from pathlib import Path
import tempfile

from axiom.formatters.base import Formatter
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry
from axiom.plugins.manager import PluginManager, PluginError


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
