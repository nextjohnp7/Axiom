# Axiom

Opinionated, production-ready code formatter. Eliminates style debates by
providing a consistent formatting standard with minimal configuration.

## Status

Phase 1 (foundation) complete: core engine, configuration, formatter registry,
JSON formatter, CLI, public API, and test infrastructure.

## Supported languages

- `json`
- `yaml` / `yml` (ruamel.yaml, comment-preserving)
- `javascript`, `typescript`, `jsx`, `tsx`, `css`, `scss`, `less`, `html`,
  `graphql`, `vue` (via Prettier; requires the `prettier` binary)

## Quick start

```bash
# Format a file
python -m axiom.cli file.json

# Check without modifying
python -m axiom.cli --check file.json

# Format from stdin
echo '{"a":1}' | python -m axiom.cli --stdin --language json

# List languages
python -m axiom.cli --list-languages
```

## Public API

```python
from axiom import Axiom

axiom = Axiom()
out = axiom.format_string('{"a":1}', "json")
assert axiom.check_file("file.json")
```

## Roadmap

See the project specification (Phase 2-7): additional languages (JS/TS/CSS/
HTML/YAML/Markdown), Prettier integration, VS Code extension, CI support,
web playground, plugin architecture, and stabilization.

## Plugin architecture

Axiom uses a formatter plugin system. Languages are registered through a
``Registry``; the core engine never imports language-specific formatters.
See `PLUGINS.md` for the plugin development guide, and
`axiom/plugins/example_properties.py` for a complete example plugin
(Properties / dotenv / .env).
