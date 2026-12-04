"""End-to-end integration tests for the Axiom formatter package.

These tests exercise the installed package surface: config validation,
plugin loading conflicts, error contracts, the console script, formatting
across available languages, and large-source / timeout behaviour.

Tests that require external binaries (Black, Prettier) or optional packages
(ruamel.yaml) are skipped when those are not available.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

from axiom import ConfigError
from axiom.config import Config
from axiom.core import Engine
from axiom.errors import (
    ExecutableNotFoundError,
    FormatterTimeoutError,
    FormattingError,
    ParseError,
    UnsupportedLanguageError,
)
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry
from axiom.formatters.yaml_fmt import YamlFormatter

# ------------------------------------------------------------------ #
# Helpers                                                            #
# ------------------------------------------------------------------ #


def _binary_available(name: str) -> bool:
    return bool(shutil.which(name))


_PRETTIER = _binary_available("prettier") or _binary_available("npx")
_BLACK = _binary_available("black")


def _engine(*formatters) -> Engine:
    registry = Registry()
    for f in formatters:
        registry.register(f)
    return Engine(registry=registry, config=Config.defaults())


# ------------------------------------------------------------------ #
# Configuration validation                                           #
# ------------------------------------------------------------------ #


def test_config_rejects_invalid_line_width():
    with pytest.raises(ConfigError) as exc:
        Config(line_width=5)
    assert "line_width" in str(exc.value)
    with pytest.raises(ConfigError):
        Config(line_width=999)


def test_config_rejects_invalid_indent_width():
    with pytest.raises(ConfigError):
        Config(indent_width=0)
    with pytest.raises(ConfigError):
        Config(indent_width=99)


def test_config_rejects_invalid_indent_char():
    with pytest.raises(ConfigError):
        Config(indent_char="x")


def test_config_rejects_invalid_quote_style():
    with pytest.raises(ConfigError):
        Config(quote_style="triple")


def test_config_rejects_invalid_trailing_commas():
    with pytest.raises(ConfigError):
        Config(trailing_commas="many")


def test_config_rejects_non_bool():
    with pytest.raises(ConfigError):
        Config(semicolons="yes")


def test_config_from_dict_rejects_invalid():
    with pytest.raises(ConfigError):
        Config.from_dict({"line_width": -1})


def test_config_defaults_are_valid():
    cfg = Config.defaults()
    assert cfg.line_width == 80
    assert cfg.indent_width == 2


def test_config_supported_options_per_formatter():
    assert "line_width" in Config.supported_options("prettier")
    assert "indent_width" in Config.supported_options("json")
    assert "quote_style" in Config.supported_options("prettier")
    assert "quote_style" not in Config.supported_options("json")
    assert Config.supported_options("unknown") == frozenset()


# ------------------------------------------------------------------ #
# Plugin conflict detection                                          #
# ------------------------------------------------------------------ #


def test_registry_records_extension_conflict():
    class DupJson(JsonFormatter):
        name = "dup-json"

        @property
        def languages(self):
            return ("dup-json",)

    registry = Registry()
    registry.register(JsonFormatter())
    registry.register(DupJson())
    assert any(".json" in c for c in registry.conflicts)


# ------------------------------------------------------------------ #
# Error contracts                                                    #
# ------------------------------------------------------------------ #


def test_format_file_missing_file_raises():
    engine = _engine(JsonFormatter())
    with pytest.raises(FileNotFoundError):
        engine.format_file("does_not_exist.json")


def test_check_file_raises_parse_error_not_false(tmp_path):
    """check_file must not mask a parse error as "unformatted"."""
    p = tmp_path / "bad.json"
    p.write_text("{not valid json", encoding="utf-8")
    engine = _engine(JsonFormatter())
    with pytest.raises(ParseError):
        engine.check_file(str(p))


def test_unsupported_language_raises():
    engine = _engine(JsonFormatter())
    with pytest.raises(UnsupportedLanguageError):
        engine.format_source("x = 1", "python")


def test_executable_not_found_is_unsupported_language():
    assert issubclass(ExecutableNotFoundError, UnsupportedLanguageError)


def test_formatter_timeout_is_formatting_error():
    assert issubclass(FormatterTimeoutError, FormattingError)


# ------------------------------------------------------------------ #
# Console script smoke test                                          #
# ------------------------------------------------------------------ #


def test_console_script_smoke_if_installed():
    """Run the `axiom` console script if the package is installed."""
    result = subprocess.run(
        ["axiom", "--list-languages"],
        capture_output=True,
        text=True,
    )
    if (
        result.returncode != 0
        and "not found" in (result.stderr + result.stdout).lower()
    ):
        pytest.skip("axiom console script not installed in this environment")
    assert result.returncode == 0
    assert "json" in result.stdout


def test_module_cli_smoke():
    """`python -m axiom.cli` works without installation."""
    result = subprocess.run(
        [sys.executable, "-m", "axiom.cli", "--list-languages"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "json" in result.stdout
    assert "yaml" in result.stdout


# ------------------------------------------------------------------ #
# Formatting across available languages                              #
# ------------------------------------------------------------------ #


def test_json_format_and_stdin(tmp_path):
    engine = _engine(JsonFormatter())
    src = '{"b":1,"a":2}'
    out = engine.format_source(src, "json")
    # json.dumps preserves insertion order (deterministic); don't assume sorting.
    assert out == '{\n  "b": 1,\n  "a": 2\n}\n'
    assert engine.format_source(out, "json") == out  # idempotent

    p = tmp_path / "f.json"
    p.write_text(src, encoding="utf-8")
    assert engine.check_file(str(p)) is False
    engine.write_file(str(p))
    assert engine.check_file(str(p)) is True


@pytest.mark.skipif(
    not _binary_available("prettier"), reason="prettier not available"
)
def test_prettier_format_real_environment():
    engine = _engine()
    from axiom.formatters.prettier_fmt import PrettierFormatter

    engine.registry.register(PrettierFormatter())
    src = "const a={b:1,c:2};\n"
    out = engine.format_source(src, "javascript")
    assert out.strip()
    assert engine.format_source(out, "javascript") == out  # idempotent


@pytest.mark.skipif(not _BLACK, reason="black not available")
def test_black_format_real_environment():
    engine = _engine()
    from axiom.formatters.python_fmt import BlackFormatter

    engine.registry.register(BlackFormatter())
    src = "x=1\ny=2\n"
    out = engine.format_source(src, "python")
    assert out.strip()
    assert engine.format_source(out, "python") == out  # idempotent


def test_yaml_format_real_environment():
    engine = _engine(YamlFormatter())
    src = "b: 2\na: 1\n"
    out = engine.format_source(src, "yaml")
    assert "a: 1" in out
    assert engine.format_source(out, "yaml") == out  # idempotent


# ------------------------------------------------------------------ #
# Large source / timeout                                             #
# ------------------------------------------------------------------ #


def test_large_json_source():
    """A >1 MB JSON source formats without corruption (cold start OK)."""
    engine = _engine(JsonFormatter())
    big = (
        "["
        + ",".join('{"k' + str(i) + '": ' + str(i) + "}" for i in range(60000))
        + "]"
    )
    assert len(big.encode("utf-8")) > 1_000_000
    out = engine.format_source(big, "json")
    assert out.strip().startswith("[")
    assert out.strip().endswith("]")
    import json

    json.loads(out)  # must remain valid JSON


def test_timeout_surfaces_as_formatter_timeout_error(monkeypatch):
    """A formatter that hangs is reported as FormatterTimeoutError, not a crash."""
    import subprocess

    import axiom.formatters.prettier_fmt as pf

    def hang(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 1)

    monkeypatch.setattr(pf.subprocess, "run", hang)
    engine = _engine()
    from axiom.formatters.prettier_fmt import PrettierFormatter

    engine.registry.register(PrettierFormatter())
    with pytest.raises(FormatterTimeoutError):
        engine.format_source("const a=1;", "javascript")
