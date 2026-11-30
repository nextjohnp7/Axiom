# Axiom Format (VS Code)

Format documents with the [Axiom](https://github.com/nextjohnp7/Axiom)
opinionated code formatter directly inside Visual Studio Code.

## Requirements

- Axiom installed and importable as a Python module (`axiom.cli`).
- Python (`python` on PATH) or the `axiom` console script.

Install Axiom:

```bash
pip install -e .
# or
npm install --save-dev prettier   # for JS/TS/CSS/HTML support
```

## Usage

Open a supported file and run **Format Document** (`Shift+Alt+F` on Windows/
Linux, `Shift+Option+F` on macOS), or enable **Format On Save** in VS Code
settings.

## Supported languages

JSON, YAML, JavaScript, TypeScript, JSX, TSX, CSS, SCSS, Less, HTML,
GraphQL, Vue.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `axiomFormat.command` | `python` | Command to run the Axiom CLI. |
| `axiomFormat.args` | `["-m", "axiom.cli", "--stdin", "--language", "${languageId}"]` | CLI arguments. |

Axiom reuses the same core engine as its CLI and public API, so formatting in
VS Code produces identical output to running `axiom` on the command line.

## Development

No build step required. Open this folder in VS Code and press `F5` to launch
an Extension Development Host.
