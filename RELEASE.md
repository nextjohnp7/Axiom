# Axiom — Release notes (v0.1.0)

## What ships

A working, opinionated code formatter with a deterministic core engine,
plugin-based language support, CLI, public API, VS Code extension, CI
integration, and a web playground.

## Supported languages (v0.1.0)

| Language | Extensions | Backend | Notes |
|----------|-----------|---------|-------|
| JSON | .json | stdlib `json` | deterministic, idempotent |
| YAML | .yaml, .yml | ruamel.yaml | comment-preserving |
| JavaScript | .js | Prettier 3 (binary) | requires Node.js + prettier |
| TypeScript | .ts | Prettier 3 | requires Node.js + prettier |
| JSX | .jsx | Prettier 3 | requires Node.js + prettier |
| TSX | .tsx | Prettier 3 | requires Node.js + prettier |
| Flow | .js | Prettier 3 | requires Node.js + prettier |
| CSS | .css | Prettier 3 | requires Node.js + prettier |
| SCSS | .scss | Prettier 3 | requires Node.js + prettier |
| Less | .less | Prettier 3 | requires Node.js + prettier |
| HTML | .html | Prettier 3 | requires Node.js + prettier |
| GraphQL | .graphql | Prettier 3 | requires Node.js + prettier |
| Vue | .vue | Prettier 3 | requires Node.js + prettier |
| Properties | .properties | stdlib only | example third-party plugin |
| Dotenv / Env | .env | stdlib only | example third-party plugin |

## Developer interfaces

- CLI: `python -m axiom.cli [files...] [--check] [--stdin --language LANG] [--list-languages]`
- Console script: `axiom` (after `pip install -e .`)
- Public API: `axiom.Axiom` — `format_string`, `format_file`, `check_file`, `write_file`, `languages`
- VS Code extension: `vscode-extension/` (press F5 to develop; `vsce package` to bundle)
- CI: `.github/workflows/format-check.yml` + `scripts/ci-check.py`
- Web playground: `web/app.py` (Flask) + `web/static/playground.html`

## Guarantees

- Idempotency: formatting an already-formatted file yields identical output.
- Semantic preservation: JSON/YAML round-trip parse is equal.
- Determinism: same input + same config = same output, independent of OS.
- Non-destructive: `format_file`/`check_file` never write to disk; only `write_file` does.
- Error handling: invalid syntax raises `ParseError`/`FormatterError`, never silent corruption.

## Security

- No `shell=True`, `eval`, `exec`, `compile`, or `os.system` anywhere in the codebase.
- Prettier is invoked via `subprocess.run` with a list of args (no shell).
- File paths are read/written only when explicitly requested by the user (CLI `write_file` / `--check` never mutates unless asked).

## Dependencies

Runtime: Python 3.10+, stdlib only for core + JSON.
Optional: ruamel.yaml (YAML), Flask (playground), Prettier 3 binary (web languages).
Dev: pytest.

All dependencies are actively maintained and use permissive licenses (MIT / ISC / BSD-ish).

## Known limitations

- Prettier-backed languages require Node.js and the `prettier` binary (or `npx`); on Windows use `prettier.cmd` from a local `node_modules/.bin` install for best reliability.
- ruamel.yaml re-serializes YAML (key order and some formatting nuances may differ from the original document).
- Entry-point plugin discovery requires the package to be installed (`pip install -e .`); directory-based plugins work without installation.

## Test status

42 passed, 1 skipped (entry-point test skipped when package not installed).

## Next steps (post-v0.1.0)

- Markdown language support
- Performance optimization for very large files (>1 MB)
- Editor integrations beyond VS Code (language server protocol)
- Additional example plugins (TOML, Markdown)
