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
| Python | `.py` | Black 3 (binary) | `axiom[python]` |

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

Not every option applies to every formatter. Black, for example, ignores
quote style and trailing commas (Black decides those by design). JSON
only uses `indent_width`.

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

45 tests passing, 1 skipped (entry-point test skipped when package not
installed). Run with:

```bash
pip install -e ".[dev]"
python -m pytest tests/
```

## Benchmark

See `BENCHMARK.md` for measured formatting throughput (JSON ~5 MB/s, YAML
~89 KB/s, JavaScript via Prettier ~56 KB/s).

## License

MIT License — see `LICENSE`.
