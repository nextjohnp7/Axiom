# Axiom Format (VS Code)

Format documents with the [Axiom](https://github.com/nextjohnp7/Axiom)
opinionated code formatter directly inside Visual Studio Code.

## Requirements

- Axiom installed and importable as a Python module (`axiom.cli`).
- Python (`python` or `python3` on PATH) or the `axiom` console script.
- For Python formatting: `black>=24.0` (`pip install axiom[python]`).
- For web languages: `prettier` binary (`npm install --save-dev prettier`).

Install Axiom:

```bash
pip install -e .
# or
pip install -e ".[python]"   # for Python formatting
npm install --save-dev prettier   # for JS/TS/CSS/HTML support
```

## Usage

Open a supported file and run **Format Document** (`Shift+Alt+F` on Windows/
Linux, `Shift+Option+F` on macOS), or enable **Format On Save** in VS Code
settings.

## Supported languages

JSON, YAML, JavaScript, TypeScript, JSX, TSX, CSS, SCSS, Less, HTML,
GraphQL, Vue, Python, Markdown.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `axiomFormat.command` | `python` | Command to run the Axiom CLI (`python`, `python3`, or `axiom`). |
| `axiomFormat.args` | `["-m", "axiom.cli", "--stdin", "--language", "${languageId}"]` | CLI args. Must contain `--stdin` and `--language` so source is sent via stdin and the language is always correct. |

Axiom validates that `--stdin` and `--language` are present in `args`. If
either is missing, VS Code shows an error message and formatting is skipped
to avoid corrupting the document.

If the Axiom CLI is not found (`ENOENT`), VS Code shows a clear message:
`Axiom CLI not found: "python" is not on PATH. Install Axiom (...)`.

Axiom reuses the same core engine as its CLI and public API, so formatting in
VS Code produces identical output to running `axiom` on the command line.

## Development

No build step required. Open this folder in VS Code and press `F5` to launch
an Extension Development Host.
