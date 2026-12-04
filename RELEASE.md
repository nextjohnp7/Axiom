# Axiom — Release notes (v0.1.0)

## What ships

A working, opinionated code formatter with a deterministic core engine,
plugin-based language support, CLI, public API, VS Code extension, CI
integration, and a web playground.

## Supported languages (v0.1.0)

| Language | Extensions | Backend | Install extra | Notes |
|----------|-----------|---------|---------------|-------|
| JSON | `.json` | stdlib `json` | — | deterministic, idempotent |
| YAML | `.yaml`, `.yml` | ruamel.yaml | `axiom[yaml]` | comment-preserving |
| JavaScript | `.js` | Prettier 3 (binary) | `prettier` binary | requires Node.js + prettier |
| TypeScript | `.ts` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| JSX | `.jsx` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| TSX | `.tsx` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| Flow | `.js` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| CSS | `.css` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| SCSS | `.scss` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| Less | `.less` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| HTML | `.html` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| GraphQL | `.graphql` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| Vue | `.vue` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| Markdown | `.md`, `.markdown` | Prettier 3 | `prettier` binary | requires Node.js + prettier |
| Properties | `.properties` | stdlib only | — | example third-party plugin |
| Dotenv / Env | `.env` | stdlib only | — | example third-party plugin |
| Python | `.py` | Black 3 (binary) | `axiom[python]` | requires `black>=24.0` |

## Developer interfaces

- CLI: `python -m axiom.cli [files...] [--check] [--stdin --language LANG] [--list-languages]`
- Console script: `axiom` (after `pip install -e .`)
- Public API: `axiom.Axiom` — `format_string`, `format_file`, `check_file`, `write_file`, `languages`
- VS Code extension: `vscode-extension/` (press F5 to develop; `vsce package` to bundle)
- CI: `.github/workflows/ci.yml` (test, lint, format-check jobs)
- Web playground: `web/app.py` (Flask) + `web/static/playground.html`

## Guarantees

- Idempotency: formatting an already-formatted file yields identical output.
- Semantic preservation: JSON/YAML round-trip parse is equal.
- Determinism: same input + same config = same output, independent of OS.
- Non-destructive: `format_file`/`check_file` never write to disk; only `write_file` does.
- Error handling: invalid syntax raises `ParseError`/`FormatterError`, never silent corruption.

## Security

- No `shell=True`, `eval`, `exec`, `compile`, or `os.system` anywhere in the codebase.
- Prettier and Black are invoked via `subprocess.run` with a list of args (no shell).
- File paths are read/written only when explicitly requested by the user (CLI `write_file` / `--check` never mutates unless asked).
- Web playground: 1 MB source limit, CORS restricted (no wildcard by default), `debug=False` by default.

## Dependencies

Runtime: Python 3.10+, stdlib only for core + JSON.

| Extra | Purpose | Package |
|-------|---------|---------|
| `axiom[yaml]` | YAML formatting | `ruamel.yaml>=0.18` |
| `axiom[python]` | Python formatting | `black>=24.0` |
| `axiom[playground]` | Web playground | `flask>=3.0` |
| `axiom[dev]` | Testing + linting | `pytest>=8.0`, `ruff>=0.8.0` |

Web languages (JavaScript, TypeScript, CSS, HTML, etc.) require the
`prettier` binary: `npm install --save-dev prettier` or set `PRETTIER_BIN`.

All dependencies are actively maintained and use permissive licenses (MIT / ISC / BSD-ish).

## Known limitations

- Prettier-backed languages require Node.js and the `prettier` binary (or `npx`); on Windows use `prettier.cmd` from a local `node_modules/.bin` install for best reliability.
- ruamel.yaml re-serializes YAML (key order and some formatting nuances may differ from the original document).
- Black ignores quote style and trailing commas (Black decides those by design).
- Entry-point plugin discovery requires the package to be installed (`pip install -e .`); directory-based plugins work without installation.
- `axiom` imports cleanly without optional extras; only calling `format()` for YAML/Python without the corresponding extra raises an informative error.

## Test status

52 tests passing in the core suite (entry-point test skipped when the package
is not installed). Core suite covers JSON, YAML, Prettier/web languages,
Python/Black, CLI, public API, plugin system, and the web playground.

## Supported extras (v0.1.0)

| Extra | Purpose | Package |
|-------|---------|---------|
| `axiom[yaml]` | YAML formatting (comment-preserving) | `ruamel.yaml>=0.18` |
| `axiom[python]` | Python formatting | `black>=24.0` |
| `axiom[playground]` | Web playground | `flask>=3.0` |
| `axiom[dev]` | Testing + linting | `pytest>=8.0`, `ruff>=0.8.0` |

Web languages (JavaScript, TypeScript, CSS, HTML, Vue, GraphQL, Markdown)
require the `prettier` binary: `npm install --save-dev prettier` or set
`PRETTIER_BIN`.

## Release process

A release is cut by pushing a Git tag matching `v*`:

1. **Tag** — create and push an annotated tag, e.g.
   `git tag -a v0.1.0 -m "Release v0.1.0" && git push origin v0.1.0`.
2. **Build** — the CI `release` workflow builds wheel + sdist with
   `python -m build` and verifies package metadata.
3. **Publish** — artifacts are published to PyPI (TestPyPI on tag push,
   PyPI on manual release) via `pypa/gh-action-pypi-publish`.
4. **Verify installation** — CI installs the built wheel from the package
   index in a clean environment and runs:
   - `pip install axiom` (core only) — imports without Black, ruamel.yaml,
     or Flask.
   - `pip install "axiom[yaml,python,playground,dev]"` — all extras.
   - `axiom --list-languages` and `axiom file.json` console-script smoke test.
   - `python -m pytest` on the installed package.

## Next steps (post-v0.1.0)

- Markdown language support
- Performance optimization for very large files (>1 MB)
- Editor integrations beyond VS Code (language server protocol)
- Additional example plugins (TOML, Markdown)
