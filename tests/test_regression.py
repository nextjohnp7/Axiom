"""Regression tests for Axiom formatting guarantees.

Covers:
- Idempotency: formatting an already-formatted file produces identical output.
- Semantic preservation: round-trip parse of JSON/YAML yields equal data.
- Determinism: repeated formatting of the same input yields identical output.
- Non-destructive operation: format_file/check_file never write to disk.
- Invalid input: meaningful errors, no crash.
"""

from __future__ import annotations

import json
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from axiom import Axiom
from axiom.config import Config
from axiom.core import Engine
from axiom.errors import FormatterError, ParseError
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.prettier_fmt import PrettierFormatter
from axiom.formatters.registry import Registry
from axiom.formatters.yaml_fmt import YamlFormatter


def _engine_with(*formatters) -> Engine:
    registry = Registry()
    for f in formatters:
        registry.register(f)
    return Engine(registry=registry, config=Config.defaults())


# ---------------------------------------------------------------- idempotency


def test_json_idempotency_regression():
    engine = _engine_with(JsonFormatter())
    src = '{"z":1,"a":[3,2,1],"b":{"c":3,"a":1}}'
    formatted = engine.format_source(src, "json")
    assert engine.format_source(formatted, "json") == formatted


def test_yaml_idempotency_regression():
    engine = _engine_with(YamlFormatter())
    src = "b: 2\na: 1\nc:\n  - 3\n  - 2\n  - 1\n"
    formatted = engine.format_source(src, "yaml")
    assert engine.format_source(formatted, "yaml") == formatted


def test_js_idempotency_regression():
    engine = _engine_with(PrettierFormatter())
    src = "const a={b:1,c:2};\nfunction foo(){return a.b;}\n"
    formatted = engine.format_source(src, "javascript")
    assert engine.format_source(formatted, "javascript") == formatted


# ------------------------------------------------------------- semantic preservation


def test_json_semantic_preservation_regression():
    engine = _engine_with(JsonFormatter())
    original = '{"z":1,"a":[3,2,1],"b":{"c":3,"a":1}}'
    formatted = engine.format_source(original, "json")
    assert json.loads(formatted) == json.loads(original)


def test_yaml_semantic_preservation_regression():
    engine = _engine_with(YamlFormatter())
    original = "b: 2\na: 1\nc:\n  - 3\n  - 2\n  - 1\n"
    formatted = engine.format_source(original, "yaml")
    assert YAML(typ="safe").load(formatted) == YAML(typ="safe").load(original)


# ---------------------------------------------------------------- determinism


def test_determinism_regression():
    engine = _engine_with(JsonFormatter())
    src = '{"z":1,"a":[3,2,1]}'
    out1 = engine.format_source(src, "json")
    out2 = engine.format_source(src, "json")
    assert out1 == out2


# ------------------------------------------------------------- non-destructive


def test_format_file_does_not_write(tmp_path):
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    engine = _engine_with(JsonFormatter())
    engine.format_file(str(p))  # must not modify the file
    assert p.read_text(encoding="utf-8") == '{"a":1}'
    assert engine.check_file(str(p)) is False  # not yet formatted


def test_write_file_only_when_explicit(tmp_path):
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    engine = _engine_with(JsonFormatter())
    engine.write_file(str(p))
    assert p.read_text(encoding="utf-8") == '{\n  "a": 1\n}\n'
    assert engine.check_file(str(p)) is True


# ---------------------------------------------------------------- invalid input


def test_invalid_json_raises_meaningful_error():
    engine = _engine_with(JsonFormatter())
    try:
        engine.format_source("{not valid json", "json")
    except ParseError as exc:
        assert "JSON" in str(exc)
    except FormatterError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_invalid_yaml_raises_meaningful_error():
    engine = _engine_with(YamlFormatter())
    try:
        engine.format_source(":\n: bad\n", "yaml")
    except ParseError:
        pass
    else:
        raise AssertionError("expected ParseError")


def test_unsupported_language_raises_meaningful_error():
    engine = _engine_with(JsonFormatter())
    try:
        engine.format_source("x = 1", "python")
    except Exception as exc:
        assert isinstance(exc, FormatterError)
    else:
        raise AssertionError("expected FormatterError")


# ---------------------------------------------------------------- API surface


def test_api_check_file_roundtrip(tmp_path):
    axiom = Axiom()
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    assert axiom.check_file(str(p)) is False
    axiom.write_file(str(p))
    assert axiom.check_file(str(p)) is True
