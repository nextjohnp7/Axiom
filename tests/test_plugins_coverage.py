"""Additional plugin tests to improve coverage."""

from __future__ import annotations

import pytest

from axiom.config import Config
from axiom.errors import ParseError
from axiom.formatters.base import Formatter
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry
from axiom.plugins.example_properties import PropertiesFormatter
from axiom.plugins.manager import PluginManager, default_registry


def test_plugin_manager_empty():
    manager = PluginManager()
    assert manager.loaded == []
    assert manager.errors == []


def test_plugin_manager_register_valid():
    manager = PluginManager()
    manager.register(JsonFormatter(), source="json")
    assert "json" in manager.registry.languages()


def test_plugin_manager_register_invalid_type():
    manager = PluginManager()
    with pytest.raises(TypeError):
        manager.register("not a formatter", source="bad")


def test_plugin_manager_register_invalid_subclass():
    class NotFormatter:
        name = "bad"

    manager = PluginManager()
    with pytest.raises(TypeError):
        manager.register(NotFormatter(), source="bad")


def test_plugin_manager_summary():
    manager = PluginManager()
    manager.register(JsonFormatter(), source="json")
    summary = manager.summary()
    assert "json" in summary["languages"]
    assert summary["errors"] == []


def test_plugin_manager_load_directory_empty(tmp_path):
    manager = PluginManager()
    manager.load_directory(tmp_path)
    assert manager.loaded == []
    assert manager.errors == []


def test_plugin_manager_load_directory_good_and_bad(tmp_path):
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


def test_default_registry_returns_tuple():
    registry, manager = default_registry()
    assert isinstance(registry, Registry)
    assert isinstance(manager, PluginManager)
    assert "json" in registry.languages()
    assert "yaml" in registry.languages()
    assert "javascript" in registry.languages()


def test_properties_formatter_basic():
    fmt = PropertiesFormatter()
    assert fmt.name == "properties"
    assert "properties" in fmt.extensions
    assert "env" in fmt.extensions
    assert "properties" in fmt.languages
    assert "dotenv" in fmt.languages


def test_properties_formatter_format():
    fmt = PropertiesFormatter()
    source = "b=2\na=1\n# comment\nc=3\n"
    result = fmt.format(source, Config.defaults(), "properties")
    assert "a=1" in result
    assert "b=2" in result
    assert "c=3" in result


def test_properties_formatter_invalid_line():
    fmt = PropertiesFormatter()
    with pytest.raises(ParseError):
        fmt.format(
            "invalid line without equals\n", Config.defaults(), "properties"
        )


def test_example_properties_module_level_formatter():
    import axiom.plugins.example_properties as ep

    assert isinstance(ep.formatter, Formatter)


def test_properties_register_function():
    import axiom.plugins.example_properties as ep

    manager = PluginManager()
    ep.register(manager)
    assert "properties" in manager.registry.languages()
