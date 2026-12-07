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
- `axiom.errors.ConfigError`, `ExecutableNotFoundError`, `FormatterTimeoutError` —
  typed errors with optional recovery hints
- `Config.supported_options()` / `FORMATTER_OPTIONS` — per-formatter supported
  config options, documented in README
- `Registry.conflicts` — detects extension/language claims between formatters

### Changed
- `yaml_fmt.py`: `ruamel.yaml` imported lazily inside `format()` — optional dependency is truly optional
- `api.py`, `cli.py`: use `PluginManager.default_registry()` instead of manual formatter registration
- `prettier_fmt.py`: distinguish timeout (FormatterTimeoutError), missing executable
  (ExecutableNotFoundError), invalid syntax (ParseError); `npx` only as last resort with warning
- `python_fmt.py`: missing executable (ExecutableNotFoundError), timeout
  (FormatterTimeoutError), invalid syntax (ParseError)
- `core.py`: `check_file` no longer masks `ParseError` as "unformatted";
  `FileNotFoundError` / `UnsupportedLanguageError` / `ParseError` /
  `FormattingError` propagate with clear contracts
- `cli.py`: distinct CLI messages and recovery hints for missing file,
  unsupported language, missing binary (install extra / set PRETTIER_BIN /
  BLACK_BIN), timeout, invalid syntax, and invalid config
- `web/app.py`: playground catches `ConfigError` and returns 400 instead of 500
- `README.md`, `RELEASE.md`: test status (129 passing), supported extras,
  per-formatter config options, validation rules, error recovery, release
  process (tag → build → publish → verify installation)

### Fixed
- GitHub Actions workflow YAML no longer reformatted by Prettier into invalid single-line `run:` blocks
- `playground.html` excluded from format check (Prettier HTML cannot parse inline JS entities)
- Playground config validation now rejects out-of-range `line_width` /
  `indent_width` with 400 instead of raising a raw 500

## [0.1.0] — 2026-11-30

### Added
- Core formatting engine with non-destructive, idempotent, semantically-preserving guarantees
- JSON formatter (stdlib `json`)
- YAML formatter (ruamel.yaml, comment-preserving)
- Prettier 3 wrapper for JavaScript/TypeScript/CSS/HTML/Vue/GraphQL/Markdown
- CLI: format/check/stdin/list-languages
- Public API: `Axiom` class with `format_string`/`format_file`/`check_file`/`write_file`
- Plugin architecture: `Registry`, `PluginManager`, entry points (`axiom.formatters`), example Properties plugin
- VS Code extension (`vscode-extension/`)
- GitHub Actions CI (`test`, `lint`, `format-check` jobs)
- Web playground (Flask backend + Prism.js frontend)
- 169 tests, 2 skipped
