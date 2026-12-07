# Axiom

Opinionated, production-ready code formatter. Eliminates style debates by
providing a consistent formatting standard with minimal configuration.

## Status

Stable core (v0.1.0): deterministic engine, formatter plugin system, CLI,
public API, VS Code extension, CI integration, and web playground.

## Supported languages

| Language | Extensions | Backend | Install extra |
|----------|-----------|---------|---------------|
| JSON | `.json` | stdlib `json` | — |
| YAML | `.yaml`, `.yml` | ruamel.yaml (comment-preserving) | `axiom[yaml]` |
| JavaScript | `.js` | Prettier 3 (binary) | `prettier` binary |
| TypeScript | `.ts` | Prettier 3 | `prettier` binary |
| JSX | `.jsx` | Prettier 3 | `prettier` binary |
| TSX | `.tsx` | Prettier 3 | `prettier` binary |
| Flow | `.js` | Prettier 3 | `prettier` binary |
| CSS | `.css` | Prettier 3 | `prettier` binary |
| SCSS | `.scss` | Prettier 3 | `prettier` binary |
| Less | `.less` | Prettier 3 | `prettier` binary |
| HTML | `.html` | Prettier 3 | `prettier` binary |
| GraphQL | `.graphql` | Prettier 3 | `prettier` binary |
| Vue | `.vue` | Prettier 3 | `prettier` binary |
| Markdown | `.md`, `.markdown` | Prettier 3 | `prettier` binary |
| Properties | `.properties` | stdlib only | — |
| Dotenv / Env | `.env` | stdlib only | — |
| Python | `.py` | Black 24.x (binary) | `axiom[python]` |

## Quick start

```bash
# Install Axiom (core only)
pip install -e .

# Install with optional dependencies
pip install -e ".[yaml,python,dev,playground]"

# Format a file
python -m axiom.cli file.json
# or use the console script (after pip install -e .)
axiom file.json

# Check without modifying
python -m axiom.cli --check file.json

# Format from stdin
echo '{"a":1}' | python -m axiom.cli --stdin --language json

# List supported languages
python -m axiom.cli --list-languages

# Format all supported files in a directory
python -m axiom.cli .
```

## Public API

```python
from axiom import Axiom

axiom = Axiom()
out = axiom.format_string('{"a":1}', "json")
assert axiom.check_file("file.json")
axiom.write_file("file.json")   # writes formatted output back to disk
```

The `Axiom` class exposes `format_string`, `format_file`, `check_file`,
`write_file`, and the `languages` property. It automatically discovers
built-in formatters and third-party plugins registered under the
`axiom.formatters` entry-point group.

## Optional dependencies

| Extra | Purpose |
|-------|---------|
| `axiom[yaml]` | YAML formatting (requires `ruamel.yaml`) |
| `axiom[python]` | Python formatting (requires `black>=24.0`) |
| `axiom[playground]` | Web playground (requires `flask>=3.0`) |
| `axiom[dev]` | Testing (requires `pytest>=8.0`) |

Web languages (JavaScript, TypeScript, CSS, HTML, etc.) require the
`prettier` binary: `npm install --save-dev prettier` or set
`PRETTIER_BIN` to the prettier executable.

## Configuration

Axiom uses a JSON config file. Pass it with `--config`:

```json
{
  "line_width": 80,
  "indent_width": 2,
  "indent_char": " ",
  "quote_style": "double",
  "semicolons": true,
  "trailing_commas": "all",
  "preserve_comments": true
}
```

### Supported options

Not every option applies to every formatter. Invalid values are rejected with
a clear error (never silently coerced).

| Option | Values | JSON | YAML | Prettier | Black/Python | Properties |
|--------|--------|------|------|----------|--------------|------------|
| `line_width` | int 10–500 | — | — | ✅ | ✅ (line-length) | — |
| `indent_width` | int 1–16 | ✅ | ✅ | ✅ | ✅ | — |
| `indent_char` | `" "` or `"\t"` | — | — | ✅ | — (spaces only) | — |
| `quote_style` | `"double"` or `"single"` | — | — | ✅ | — | — |
| `semicolons` | boolean | — | — | ✅ | — | — |
| `trailing_commas` | `"none"`, `"es5"`, `"all"` | — | — | ✅ | — | — |
| `preserve_comments` | boolean | ✅ | ✅ | ✅ | — | ✅ |

Black ignores `quote_style` and `trailing_commas` by design (Black decides
those). Black also does not support tabs (`indent_char`).

### Validation

`line_width` must be an integer in `[10, 500]`, `indent_width` in `[1, 16]`,
`indent_char` must be `" "` or `"\t"`, `quote_style` must be `"double"` or
`"single"`, `trailing_commas` must be `"none"`, `"es5"` or `"all"`, and
`semicolons`/`preserve_comments` must be booleans. Passing an invalid value
raises `axiom.ConfigError` with a recovery hint.

### Error handling & recovery

Axiom distinguishes missing files, unsupported languages, missing external
binaries, timeouts, and invalid syntax. The CLI prints actionable recovery
steps, for example:

- `error: file.js: Prettier is not installed. ... Install it with
  \`npm install --save-dev prettier\` or set PRETTIER_BIN.`
- `error: file.py: Black is not installed. ... Install it with
  \`pip install axiom[python]\` or set BLACK_BIN.`
- `error: file.yaml: Invalid YAML: ...`
- `error: file.json: invalid syntax: ...`

`check_file` returns `False` only for a real formatting difference; parse
errors are raised as `axiom.ParseError` and are never masked as "unformatted".

## Plugin architecture

Axiom uses a formatter plugin system. Languages are registered through a
`Registry`; the core engine never imports language-specific formatters.

- Programmatic registration: `registry.register(MyFormatter())`
- Entry points (installed packages): `[project.entry-points."axiom.formatters"]`
- Local directory: `PluginManager().load_directory(".axiom-plugins")`

See `PLUGINS.md` for the plugin development guide, and
`axiom/plugins/example_properties.py` for a complete example plugin
(Properties / dotenv / .env).

## Integrations

- **VS Code**: `vscode-extension/` — press `F5` to develop; `vsce package`
  to bundle. Configurable via `axiomFormat.command` and `axiomFormat.args`.
- **GitHub Actions CI**: `.github/workflows/ci.yml` — runs tests on Python
  3.10/3.11/3.12, security scan, package build, and format check.
- **Web playground**: `web/app.py` (Flask) + `web/static/playground.html`
  — run `python -m web.app` and open `http://127.0.0.1:5000`.

## Test status

169 tests passing in the core suite (2 skipped when the package is not installed).
Run with:

```bash
pip install -e ".[dev]"
python -m pytest tests/
```

## Benchmark

See `BENCHMARK.md` for measured formatting throughput (JSON ~5 MB/s, YAML
~89 KB/s, JavaScript via Prettier ~56 KB/s).

## Version compatibility & known incompatibilities

Axiom follows semantic versioning for its public API (`axiom.Axiom`,
`axiom.Config`, `axiom.Engine`, `axiom.formatters.Formatter`). Plugin API
stability guarantees:

- **Loaded**: a formatter is registered and its external binary (if any) is
  available. Fully functional.
- **Shadow**: a formatter is registered but its external binary is missing
  (e.g. Prettier not installed). `format()` raises
  `axiom.errors.ExecutableNotFoundError`.
- **Conflict**: two plugins claim the same language or extension. Last
  registration wins; conflict is recorded in `Registry.conflicts`.
- **Override**: a plugin intentionally replaces another. Use
  `registry.register(formatter, override=True)`; recorded in
  `Registry.overrides`.

Known incompatibilities:

| Formatter | Version constraint | Notes |
|-----------|-------------------|-------|
| Black | `>=24.0,<25.0` | Black 25+ may change output formatting; pin to avoid drift. |
| ruamel.yaml | `>=0.18,<0.19` | ruamel.yaml 0.19+ may change YAML serialization. |
| Prettier | `3.x` | Prettier 2.x is not supported; Prettier 3+ required. |
| Node.js | `>=18` | Required for Prettier-backed languages. |

Black ignores `quote_style` and `trailing_commas` by design (Black decides
those). Black also does not support tabs (`indent_char`).

## Lint vs formatter policy

Axiom uses two separate tools for code quality:

- **Ruff** — lint and import sorting (`ruff check`). Configured in
  `pyproject.toml` under `[tool.ruff]`. Ruff is *not* used for formatting
  the Axiom codebase itself.
- **Black** — canonical Python formatter (`axiom --check .` / CI
  `format-check` job). Black is the single source of truth for Python
  formatting in Axiom.

This avoids conflicting style policies: Ruff flags issues, Black decides
the layout. Never run `ruff format` on Axiom source — it conflicts with
Black's output.

## License

MIT License — see `LICENSE`.
