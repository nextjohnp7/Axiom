"""Tests for the CLI (invoked as a subprocess)."""

import subprocess
import sys
import tempfile
from pathlib import Path


def _run(args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "axiom.cli", *args],
        input=stdin,
        capture_output=True,
        text=True,
    )


def test_cli_list_languages():
    res = _run(["--list-languages"])
    assert res.returncode == 0
    assert "json" in res.stdout
    assert "yaml" in res.stdout


def test_cli_format_and_check(tmp_path):
    p = tmp_path / "f.json"
    p.write_text('{"a":1,"b":[1,2]}', encoding="utf-8")
    res = _run([str(p)])
    assert res.returncode == 0
    assert "formatted:" in res.stdout
    content = p.read_text(encoding="utf-8")
    assert content == '{\n  "a": 1,\n  "b": [\n    1,\n    2\n  ]\n}\n'
    res = _run(["--check", str(p)])
    assert res.returncode == 0


def test_cli_stdin():
    res = _run(["--stdin", "--language", "json"], stdin='{"a":1}')
    assert res.returncode == 0
    assert res.stdout == '{\n  "a": 1\n}\n'


def test_cli_stdin_missing_language_errors():
    res = _run(["--stdin"], stdin='{"a":1}')
    assert res.returncode == 2
    assert "--language" in res.stderr


def test_cli_check_unformatted_returns_nonzero(tmp_path):
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    res = _run(["--check", str(p)])
    assert res.returncode == 1
    assert "unformatted:" in res.stdout
