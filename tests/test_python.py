"""Tests for the Black Python formatter (skipped when Black is unavailable)."""

import shutil

import pytest

from axiom.config import Config
from axiom.core import Engine
from axiom.errors import ParseError, UnsupportedLanguageError
from axiom.formatters.python_fmt import BlackFormatter
from axiom.formatters.registry import Registry


def _available() -> bool:
    return bool(shutil.which("black"))


def _engine() -> Engine:
    registry = Registry()
    registry.register(BlackFormatter())
    return Engine(registry=registry, config=Config.defaults())


@pytest.mark.skipif(not _available(), reason="black binary not available")
def test_python_formats_code():
    engine = _engine()
    src = "x=1\ny=2\n"
    out = engine.format_source(src, "python")
    assert out.strip()
    assert engine.format_source(out, "python") == out


@pytest.mark.skipif(not _available(), reason="black binary not available")
def test_python_invalid_raises():
    engine = _engine()
    with pytest.raises(ParseError):
        engine.format_source("def foo(:\n", "python")


@pytest.mark.skipif(not _available(), reason="black binary not available")
def test_python_missing_binary_raises():
    # Temporarily hide black to simulate missing binary.
    from axiom.formatters import python_fmt

    original = python_fmt.BlackFormatter._resolve_binary
    python_fmt.BlackFormatter._resolve_binary = staticmethod(lambda: None)  # type: ignore[method-assign]
    try:
        with pytest.raises(UnsupportedLanguageError):
            engine = _engine()
            engine.format_source("x = 1\n", "python")
    finally:
        python_fmt.BlackFormatter._resolve_binary = original  # type: ignore[method-assign]
