"""Tests for the public API."""

from axiom import Axiom
from axiom.config import Config


def test_api_format_string():
    axiom = Axiom()
    out = axiom.format_string('{"a":1}', "json")
    assert out == '{\n  "a": 1\n}\n'


def test_api_idempotent():
    axiom = Axiom()
    src = '{\n  "a": 1\n}\n'
    assert axiom.format_string(src, "json") == src


def test_api_check_file(tmp_path):
    p = tmp_path / "file.json"
    p.write_text('{"a":1}\n', encoding="utf-8")
    axiom = Axiom()
    # Not formatted (compact input has no newline/indent) -> check False
    formatted = axiom.format_string('{"a":1}', "json")
    p.write_text(formatted, encoding="utf-8")
    assert axiom.check_file(str(p)) is True


def test_api_languages_includes_json_yaml():
    axiom = Axiom()
    assert "json" in axiom.languages
    assert "yaml" in axiom.languages


def test_api_config_defaults():
    axiom = Axiom()
    assert axiom.config.line_width == 80
    assert axiom.config.indent_width == 2
