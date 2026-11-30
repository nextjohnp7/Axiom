"""Tests for the core formatting engine."""

from axiom.config import Config
from axiom.core import Engine
from axiom.errors import ParseError, UnsupportedLanguageError
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry


def _engine() -> Engine:
    registry = Registry()
    registry.register(JsonFormatter())
    return Engine(registry=registry, config=Config.defaults())


def test_json_compact_becomes_pretty():
    engine = _engine()
    out = engine.format_source('{"a":1,"b":[1,2]}', "json")
    assert out == '{\n  "a": 1,\n  "b": [\n    1,\n    2\n  ]\n}\n'


def test_json_idempotent():
    engine = _engine()
    src = '{\n  "a": 1,\n  "b": [\n    1,\n    2\n  ]\n}\n'
    assert engine.format_source(src, "json") == src


def test_json_invalid_raises():
    engine = _engine()
    try:
        engine.format_source("{not valid json", "json")
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_unsupported_language_raises():
    engine = _engine()
    try:
        engine.format_source("x = 1", "python")
    except UnsupportedLanguageError:
        pass
    else:
        raise AssertionError("expected UnsupportedLanguageError")


def test_config_defaults():
    c = Config.defaults()
    assert c.line_width == 80
    assert c.indent_width == 2
