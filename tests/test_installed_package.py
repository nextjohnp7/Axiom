"""Contract tests for the installed Axiom package.

These tests verify the package works correctly when installed from a wheel
(site-packages), not from the source checkout. They cover:

- Import axiom without optional extras.
- CLI: axiom --list-languages.
- CLI: axiom file.json (format a JSON file).
- Format Python with Black (if black is installed).
- Format Markdown/JavaScript with Prettier (if prettier is installed).
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from axiom import Axiom
from axiom.config import Config


def test_import_without_optional_extras():
    """axiom imports cleanly without ruamel.yaml, black, or flask."""
    import axiom  # noqa: F401

    assert axiom.__version__ == "0.1.0"
    axi = Axiom()
    assert "json" in axi.languages
    assert "properties" in axi.languages


def test_cli_list_languages(tmp_path, monkeypatch):
    """axiom --list-languages returns 0 and lists languages."""
    # Run the console script via python -m to avoid PATH issues in CI.
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", "--list-languages"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert "json" in res.stdout
    assert "python" in res.stdout
    assert "markdown" in res.stdout


def test_cli_format_json_file(tmp_path):
    """axiom file.json formats a JSON file in place."""
    p = tmp_path / "f.json"
    p.write_text('{"z":1,"a":2}', encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert "formatted:" in res.stdout
    content = p.read_text(encoding="utf-8")
    assert content == '{\n  "z": 1,\n  "a": 2\n}\n'


def test_cli_check_unformatted(tmp_path):
    """axiom --check returns exit code 1 for unformatted files."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", "--check", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 1
    assert "unformatted:" in res.stdout


def test_api_format_string_json():
    """Axiom.format_string formats JSON correctly."""
    axi = Axiom()
    out = axi.format_string('{"z":1,"a":2}', "json")
    assert out == '{\n  "z": 1,\n  "a": 2\n}\n'


def test_api_config_defaults():
    """Axiom.config defaults are sane."""
    axi = Axiom()
    cfg = axi.config
    assert cfg.line_width == 80
    assert cfg.indent_width == 2


def test_config_load_from_dict():
    """Config.from_dict filters unknown keys and validates."""
    cfg = Config.from_dict({"line_width": 100, "unknown_key": "ignore"})
    assert cfg.line_width == 100
    assert cfg.indent_width == 2


def test_config_invalid_value_raises():
    """Invalid config values raise ConfigError."""
    from axiom.errors import ConfigError

    with pytest.raises(ConfigError):
        Config.from_dict({"line_width": 5})  # below minimum 10


def test_diff_mode_shows_changes(tmp_path):
    """--diff shows unified diff without writing to disk."""
    p = tmp_path / "f.json"
    p.write_text('{"z":1,"a":2}', encoding="utf-8")
    original = p.read_text(encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", "--diff", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 1  # diff found
    assert "original" in res.stdout
    assert "formatted" in res.stdout
    # File must not be modified.
    assert p.read_text(encoding="utf-8") == original


def test_diff_mode_no_changes(tmp_path):
    """--diff on already-formatted file produces no output and exit 0."""
    p = tmp_path / "f.json"
    p.write_text('{\n  "a": 1\n}\n', encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", "--diff", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0


def test_hash_cache_skips_unchanged(tmp_path):
    """Within one invocation, duplicate content is formatted only once."""
    p1 = tmp_path / "f1.json"
    p1.write_text('{"z":1,"a":2}', encoding="utf-8")
    p2 = tmp_path / "f2.json"
    p2.write_text('{"z":1,"a":2}', encoding="utf-8")  # identical content
    # Single invocation processing both files: second should hit cache.
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    assert "formatted:" in res.stdout
    assert "unchanged:" in res.stdout


def test_axiomignore_skips_matched_files(tmp_path):
    """.axiomignore patterns cause matching files to be skipped."""
    (tmp_path / ".axiomignore").write_text("*.skip.json\n", encoding="utf-8")
    p1 = tmp_path / "keep.json"
    p1.write_text('{"z":1}', encoding="utf-8")
    p2 = tmp_path / "skip.skip.json"
    p2.write_text('{"z":1}', encoding="utf-8")
    # Run from tmp_path so .axiomignore is discovered.
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", str(tmp_path)],
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
    )
    assert res.returncode == 0
    # keep.json should be formatted; skip.skip.json should be ignored.
    assert "keep.json" in res.stdout
    assert "skip.skip.json" not in res.stdout


@pytest.mark.skipif(
    subprocess.run(
        [sys.executable, "-c", "import black"], capture_output=True
    ).returncode
    != 0,
    reason="black not installed",
)
def test_format_python_with_black(tmp_path):
    """Python files are formatted with Black when installed."""
    p = tmp_path / "f.py"
    p.write_text("x=1\ny=2\n", encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
    content = p.read_text(encoding="utf-8")
    assert content == "x = 1\ny = 2\n"


@pytest.mark.skipif(
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import shutil; exit(0 if shutil.which('prettier') else 1)",
        ],
        capture_output=True,
    ).returncode
    != 0,
    reason="prettier not installed",
)
def test_format_markdown_with_prettier(tmp_path):
    """Markdown files are formatted with Prettier when installed."""
    p = tmp_path / "f.md"
    p.write_text(
        "# Heading\n\nSome text **bold** and *italic*.\n", encoding="utf-8"
    )
    res = subprocess.run(
        [sys.executable, "-m", "axiom.cli", str(p)],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
