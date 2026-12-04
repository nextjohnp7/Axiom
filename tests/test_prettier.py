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


@pytest.mark.skipif(not _available(), reason="prettier binary not available")
def test_prettier_formats_markdown():
    engine = _engine()
    src = (
        "# Heading\n\nSome text **bold** and *italic*.\n\n- item 1\n- item 2\n"
    )
    out = engine.format_source(src, "markdown")
    assert out.strip()
    assert engine.format_source(out, "markdown") == out


@pytest.mark.skipif(not _available(), reason="prettier binary not available")
def test_prettier_markdown_extension_mapping():
    formatter = PrettierFormatter()
    assert "md" in formatter.extensions
    assert "markdown" in formatter.languages
