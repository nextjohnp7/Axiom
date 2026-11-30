# Plugin development — Axiom

Axiom's formatting engine never imports language-specific formatters
directly. Languages are handled by **formatter plugins** registered through a
``Registry``. A plugin is any object that implements the ``Formatter``
interface.

## The Formatter interface

```python
from axiom.config import Config
from axiom.formatters.base import Formatter


class MyFormatter(Formatter):
    name = "my-lang"

    @property
    def extensions(self):
        return ("my",)

    @property
    def languages(self):
        return ("my-lang",)

    def format(self, source, config, language=None):
        # parse source, apply config, return formatted string
        # raise ParseError / FormattingError on failure
        return formatted
```

- `name` — human-readable formatter name.
- `extensions` — file extensions without leading dot.
- `languages` — language identifiers.
- `format(source, config, language)` — returns formatted output. ``language``
  helps multi-language formatters (e.g. Prettier) pick the right parser.
- `extension_language(ext)` — optional override mapping an extension to its
  primary language (default: first entry of ``languages``).

## Registering a plugin

### Programmatically

```python
from axiom.formatters.registry import Registry
from axiom.core import Engine
from my_plugin import MyFormatter

registry = Registry()
registry.register(MyFormatter())
engine = Engine(registry=registry)
```

### Via entry points (installed package)

In your plugin package's ``pyproject.toml``:

```toml
[project.entry-points."axiom.formatters"]
my-lang = "my_plugin:formatter"
```

The value may be a ``Formatter`` instance, a ``Formatter`` subclass, or a
callable returning one. Axiom discovers them under the group
``axiom.formatters``.

### Via a local directory (``.axiom-plugins/``)

```python
from axiom.plugins.manager import PluginManager

manager = PluginManager()
manager.load_directory(".axiom-plugins")
```

Each ``.py`` file in the directory may expose a module-level ``formatter``
instance or a ``register(manager)`` callable. Failures in one file never break
other plugins — they are recorded in ``manager.errors``.

## Example: built-in properties plugin

Axiom ships an example third-party-style plugin,
``axiom.plugins.example_properties`` (Properties / dotenv / .env), registered
under the ``axiom.formatters`` entry point as ``properties``. It demonstrates
a complete, dependency-free formatter using only the standard library.

## Isolation guarantees

- A plugin that raises during ``format`` produces a ``FormatterError`` — the
  engine reports it, never corrupts source silently.
- A plugin that fails to load is recorded in ``manager.errors``; other plugins
  continue to load.
- The core engine depends only on the ``Formatter`` ABC, not on any plugin.
