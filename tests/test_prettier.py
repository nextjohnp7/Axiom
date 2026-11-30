"""Tests for the Prettier formatter (skipped when Prettier is unavailable)."""

import shutil

import pytest

from axiom.config import Config
from axiom.core import Engine
from axiom.errors import ParseError
from axiom.formatters.prettier_fmt import PrettierFormatter
from axiom.formatters.registry import Registry


def _available() -> bool:
    return bool(shutil.which("prettier")) or bool(shutil.which("npx"))


def _engine() -> Engine:
    registry = Registry()
    registry.register(PrettierFormatter())
    return Engine(registry=registry, config=Config.defaults())


@pytest.mark.skipif(not _available(), reason="prettier binary not available")
def test_prettier_formats_js():
    engine = _engine()
    src = "const a={b:1,c:2};\n"
    out = engine.format_source(src, "javascript")
    assert out.strip()
    assert engine.format_source(out, "javascript") == out


@pytest.mark.skipif(not _available(), reason="prettier binary not available")
def test_prettier_invalid_raises():
    engine = _engine()
    with pytest.raises(ParseError):
        engine.format_source("function foo( { ", "javascript")
