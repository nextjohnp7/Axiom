"""Tests for the YAML formatter."""

from axiom.config import Config
from axiom.core import Engine
from axiom.errors import ParseError
from axiom.formatters.registry import Registry
from axiom.formatters.yaml_fmt import YamlFormatter


def _engine() -> Engine:
    registry = Registry()
    registry.register(YamlFormatter())
    return Engine(registry=registry, config=Config.defaults())


def test_yaml_basic_formatting():
    engine = _engine()
    out = engine.format_source("a: 1\nb:\n  - 2\n  - 3\n", "yaml")
    assert "a: 1" in out
    assert "- 2" in out


def test_yaml_idempotent():
    engine = _engine()
    src = "a: 1\nb:\n  - 2\n  - 3\n"
    assert engine.format_source(src, "yaml") == src


def test_yaml_invalid_raises():
    engine = _engine()
    try:
        engine.format_source(":\n: bad\n", "yaml")
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")
