# Changelog

All notable changes to Axiom are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `ruff` linting (`dev` extra) with `[tool.ruff]` config in `pyproject.toml`
- `.pre-commit-config.yaml` (ruff, pre-commit-hooks, codespell)
- Python formatter via Black CLI (`axiom.formatters.python_fmt.BlackFormatter`)
- Web playground security: 1 MB source limit, restricted CORS, `debug=False` by default
- Web playground tests for invalid payloads, 400/500 responses, CORS headers, oversource rejection
- VS Code extension: validate `--stdin`/`--language` args, clear `ENOENT` error, Python language support
- Benchmark >1 MB files (optional `--large` flag)

### Changed
- `yaml_fmt.py`: `ruamel.yaml` imported lazily inside `format()` — optional dependency is truly optional
- `api.py`, `cli.py`: use `PluginManager.default_registry()` instead of manual formatter registration
- `prettier_fmt.py`: distinguish timeout (FormattingError), missing executable (UnsupportedLanguageError), invalid syntax (ParseError); `npx` only as last resort with warning
- `README.md`: full language table, optional dependencies, configuration, integrations, test status, benchmark
- `ci.yml`: scope `format-check` to `axiom/`, `tests/`, `scripts/`, `web/app.py` (exclude `.github/workflows/` and `web/static/playground.html`)

### Fixed
- GitHub Actions workflow YAML no longer reformatted by Prettier into invalid single-line `run:` blocks
- `playground.html` excluded from format check (Prettier HTML cannot parse inline JS entities)

## [0.1.0] — 2026-11-30

### Added
- Core formatting engine with non-destructive, idempotent, semantically-preserving guarantees
- JSON formatter (stdlib `json`)
- YAML formatter (ruamel.yaml, comment-preserving)
- Prettier 3 wrapper for JavaScript/TypeScript/CSS/HTML/Vue/GraphQL
- CLI: format/check/stdin/list-languages
- Public API: `Axiom` class with `format_string`/`format_file`/`check_file`/`write_file`
- Plugin architecture: `Registry`, `PluginManager`, entry points (`axiom.formatters`), example Properties plugin
- VS Code extension (`vscode-extension/`)
- GitHub Actions CI (`test`, `lint`, `format-check` jobs)
- Web playground (Flask backend + Prism.js frontend)
- 45 tests, 1 skipped
