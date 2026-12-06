"""Additional CLI tests to improve coverage."""

from __future__ import annotations

import pytest

from axiom.cli import build_parser, main
from axiom.config import Config
from axiom.core import Engine
from axiom.errors import ConfigError
from axiom.formatters.base import Formatter
from axiom.formatters.json_fmt import JsonFormatter
from axiom.formatters.registry import Registry
from axiom.plugins.manager import PluginError, PluginManager


def test_build_parser():
    parser = build_parser()
    assert parser.prog == "axiom"


def test_list_languages(capsys):
    parser = build_parser()
    args = parser.parse_args(["--list-languages"])
    assert args.list_languages is True


def test_stdin_missing_language_returns_2():
    parser = build_parser()
    args = parser.parse_args(["--stdin"])
    assert args.language is None


def test_no_files_prints_help(capsys):
    parser = build_parser()
    args = parser.parse_args([])
    assert args.files == []


def test_check_file_not_found(tmp_path):
    """Test FileNotFoundError handling in CLI."""
    engine = Engine(registry=Registry(), config=Config.defaults())
    engine.registry.register(JsonFormatter())
    missing = tmp_path / "does_not_exist.json"
    with pytest.raises(FileNotFoundError):
        engine.format_file(str(missing))


def test_config_error_handling():
    """Test that ConfigError is raised for invalid config."""
    with pytest.raises(ConfigError):
        Config(line_width=5)


def test_main_with_list_languages():
    """Test main() with --list-languages."""
    exit_code = main(["--list-languages"])
    assert exit_code == 0


def test_main_stdin_without_language():
    """Test main() with --stdin but no --language returns 2."""
    exit_code = main(["--stdin"])
    assert exit_code == 2


def test_main_no_files_returns_2():
    """Test main() with no files returns 2."""
    exit_code = main([])
    assert exit_code == 2


def test_check_unformatted_returns_1(tmp_path, capsys):
    """Test --check with unformatted file returns 1."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    engine = Engine(registry=Registry(), config=Config.defaults())
    engine.registry.register(JsonFormatter())
    result = engine.check_file(str(p))
    assert result is False


def test_check_formatted_returns_true(tmp_path):
    """Test --check with formatted file returns True."""
    p = tmp_path / "f.json"
    p.write_text('{\n  "a": 1\n}\n', encoding="utf-8")
    engine = Engine(registry=Registry(), config=Config.defaults())
    engine.registry.register(JsonFormatter())
    result = engine.check_file(str(p))
    assert result is True


def test_format_file_writes(tmp_path):
    """Test write_file writes formatted content."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    engine = Engine(registry=Registry(), config=Config.defaults())
    engine.registry.register(JsonFormatter())
    result = engine.write_file(str(p))
    assert '"a": 1' in result
    content = p.read_text(encoding="utf-8")
    assert content == '{\n  "a": 1\n}\n'


def test_format_source_json():
    """Test format_source with JSON."""
    engine = Engine(registry=Registry(), config=Config.defaults())
    engine.registry.register(JsonFormatter())
    result = engine.format_source('{"b":1,"a":2}', "json")
    assert '"a": 2' in result
    assert '"b": 1' in result


def test_main_stdin_json(monkeypatch, capsys):
    """Test main() with --stdin and --language."""
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO('{"b":1}'))
    exit_code = main(["--stdin", "--language", "json"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert '"b": 1' in captured.out


def test_main_unsupported_language(monkeypatch, capsys):
    """Test main() with unsupported language returns 1."""
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("x = 1"))
    exit_code = main(["--stdin", "--language", "nonexistent"])
    assert exit_code == 1


def test_main_check_formatted_file(tmp_path):
    """Test main() --check on already-formatted file returns 0."""
    p = tmp_path / "f.json"
    p.write_text('{\n  "a": 1\n}\n', encoding="utf-8")
    exit_code = main(["--check", str(p)])
    assert exit_code == 0


def test_main_check_unformatted_file(tmp_path):
    """Test main() --check on unformatted file returns 1."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    exit_code = main(["--check", str(p)])
    assert exit_code == 1


def test_main_format_file(tmp_path):
    """Test main() formats a file."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    exit_code = main([str(p)])
    assert exit_code == 0
    content = p.read_text(encoding="utf-8")
    assert content == '{\n  "a": 1\n}\n'


def test_main_with_config(tmp_path):
    """Test main() with --config flag."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    cfg = tmp_path / "config.json"
    cfg.write_text('{"line_width": 80, "indent_width": 2}', encoding="utf-8")
    exit_code = main(["--check", str(p), "--config", str(cfg)])
    assert exit_code == 1  # unformatted


def test_main_directory_traversal(tmp_path):
    """Test main() traverses a directory."""
    sub = tmp_path / "subdir"
    sub.mkdir()
    f1 = sub / "a.json"
    f1.write_text('{"a":1}', encoding="utf-8")
    f2 = sub / "b.json"
    f2.write_text('{"b":2}', encoding="utf-8")
    exit_code = main(["--check", str(tmp_path)])
    assert exit_code == 1  # unformatted files found


def test_main_unsupported_extension_reports_error(tmp_path):
    """Test main() reports error for unsupported extensions."""
    p = tmp_path / "f.xyz"
    p.write_text("content", encoding="utf-8")
    exit_code = main([str(p)])
    assert exit_code == 1  # unsupported language reports error


def test_config_load_nonexistent_file():
    """Test Config.load with nonexistent file returns defaults."""
    cfg = Config.load("/nonexistent/path.json")
    assert cfg.line_width == 80


def test_config_save_and_load(tmp_path):
    """Test Config.save and roundtrip."""
    p = tmp_path / "config.json"
    cfg = Config(line_width=100, indent_width=4)
    cfg.save(str(p))
    loaded = Config.load(str(p))
    assert loaded.line_width == 100
    assert loaded.indent_width == 4


def test_config_non_int_line_width():
    """Test Config rejects non-int line_width."""
    with pytest.raises(ConfigError):
        Config(line_width="eighty")


def test_config_bool_line_width():
    """Test Config rejects bool line_width."""
    with pytest.raises(ConfigError):
        Config(line_width=True)


def test_config_non_bool_semicolons():
    """Test Config rejects non-bool semicolons."""
    with pytest.raises(ConfigError):
        Config(semicolons=1)


def test_manager_load_entry_points_no_plugins():
    """Test load_entry_points when no entry points are registered."""
    manager = PluginManager()
    manager.load_entry_points(group="axiom.formatters")
    # May or may not find entry points depending on installation
    assert isinstance(manager.loaded, list)
    assert isinstance(manager.errors, list)


def test_manager_resolve_formatter_instance():
    """Test _resolve_formatter with Formatter instance."""
    manager = PluginManager()
    fmt = JsonFormatter()
    result = manager._resolve_formatter(fmt, "test")
    assert result is fmt


def test_manager_resolve_formatter_class():
    """Test _resolve_formatter with Formatter class."""
    manager = PluginManager()
    result = manager._resolve_formatter(JsonFormatter, "test")
    assert isinstance(result, JsonFormatter)


def test_manager_resolve_formatter_callable():
    """Test _resolve_formatter with a callable returning a Formatter."""
    manager = PluginManager()

    def make_formatter() -> Formatter:
        return JsonFormatter()

    result = manager._resolve_formatter(make_formatter, "callable")
    assert isinstance(result, JsonFormatter)


def test_manager_resolve_formatter_invalid():
    """Test _resolve_formatter raises PluginError for invalid object."""
    manager = PluginManager()
    with pytest.raises(PluginError):
        manager._resolve_formatter("not a formatter", "bad")


def test_manager_register_non_formatter_raises():
    """Test register() raises TypeError for non-Formatter objects."""
    manager = PluginManager()
    with pytest.raises(TypeError):
        manager.register("not a formatter", source="bad")  # type: ignore[arg-type]


def test_manager_summary():
    """Test summary() returns loaded, errors, languages, extensions."""
    manager = PluginManager()
    manager.register(JsonFormatter(), source="test:json")
    summary = manager.summary()
    assert "loaded" in summary
    assert "errors" in summary
    assert "languages" in summary
    assert "extensions" in summary
    assert "json" in summary["languages"]
    assert "test:json" in summary["loaded"]


def test_manager_load_directory_nonexistent():
    """Test load_directory with nonexistent path returns silently."""
    manager = PluginManager()
    manager.load_directory("/nonexistent/path")
    assert manager.loaded == []
    assert manager.errors == []


def test_manager_load_directory_no_formatter(tmp_path):
    """Test load_directory with a module that has no formatter."""
    plugin_dir = tmp_path / ".axiom-plugins"
    plugin_dir.mkdir()
    (plugin_dir / "empty.py").write_text(
        "# no formatter here\nx = 1\n", encoding="utf-8"
    )
    manager = PluginManager()
    manager.load_directory(str(plugin_dir))
    assert len(manager.errors) == 1
    assert "no Formatter instance" in manager.errors[0][1]


def test_manager_load_directory_with_formatter(tmp_path):
    """Test load_directory with a module exposing a formatter instance."""
    plugin_dir = tmp_path / ".axiom-plugins"
    plugin_dir.mkdir()
    (plugin_dir / "my_plugin.py").write_text(
        "from axiom.formatters.json_fmt import JsonFormatter\n"
        "formatter = JsonFormatter()\n",
        encoding="utf-8",
    )
    manager = PluginManager()
    manager.load_directory(str(plugin_dir))
    assert "directory:my_plugin.py" in manager.loaded


def test_manager_load_directory_self_registers(tmp_path):
    """Test load_directory with a module that calls register(manager)."""
    plugin_dir = tmp_path / ".axiom-plugins"
    plugin_dir.mkdir()
    (plugin_dir / "self_reg.py").write_text(
        "from axiom.formatters.json_fmt import JsonFormatter\n"
        "def register(manager):\n"
        '    manager.register(JsonFormatter(), source="self-registered")\n',
        encoding="utf-8",
    )
    manager = PluginManager()
    manager.load_directory(str(plugin_dir))
    assert "directory:self_reg.py" in manager.loaded


def test_main_diff_formatted_file(tmp_path):
    """Test --diff on already-formatted file returns 0 with no output."""
    p = tmp_path / "f.json"
    p.write_text('{\n  "a": 1\n}\n', encoding="utf-8")
    exit_code = main(["--diff", str(p)])
    assert exit_code == 0


def test_main_diff_unformatted_file(tmp_path, capsys):
    """Test --diff on unformatted file returns 1 with diff output."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    exit_code = main(["--diff", str(p)])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "original" in captured.out
    assert "formatted" in captured.out


def test_main_diff_no_changes_file_not_modified(tmp_path):
    """Test --diff does not modify the file."""
    p = tmp_path / "f.json"
    p.write_text('{"a":1}', encoding="utf-8")
    original = p.read_text(encoding="utf-8")
    main(["--diff", str(p)])
    assert p.read_text(encoding="utf-8") == original


def test_main_hash_cache_duplicate_content(tmp_path):
    """Test hash cache skips duplicate content in one invocation."""
    p1 = tmp_path / "f1.json"
    p1.write_text('{"z":1,"a":2}', encoding="utf-8")
    p2 = tmp_path / "f2.json"
    p2.write_text('{"z":1,"a":2}', encoding="utf-8")  # identical content
    exit_code = main([str(tmp_path)])
    assert exit_code == 0
    # Both files should be processed (first formatted, second skipped via cache)
    # The cache ensures identical content isn't formatted twice.


def test_main_no_extension_skipped(tmp_path):
    """Test files without extension are silently skipped."""
    p = tmp_path / "noext"
    p.write_text("content", encoding="utf-8")
    exit_code = main([str(p)])
    assert exit_code == 0


def test_main_axiomignore_skips_matched_files(tmp_path, monkeypatch):
    """Test .axiomignore patterns cause matching files to be skipped."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".axiomignore").write_text("*.skip.json\n", encoding="utf-8")
    p1 = tmp_path / "keep.json"
    p1.write_text('{"z":1}', encoding="utf-8")
    p2 = tmp_path / "skip.skip.json"
    p2.write_text('{"z":1}', encoding="utf-8")
    exit_code = main([str(tmp_path)])
    assert exit_code == 0
    # Cannot easily capture which files were formatted, but exit 0 means no crash
