"""Prettier-based formatter for web languages.

Wraps the Prettier binary (Node.js) as a subprocess. Prettier is the
established, syntax-aware formatter for JavaScript/TypeScript/CSS/HTML and
related formats. Axiom never re-implements these parsers.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterable
from pathlib import Path

from ..config import Config
from ..errors import (
    ExecutableNotFoundError,
    FormatterTimeoutError,
    ParseError,
)
from .base import Formatter

#: Maximum seconds to wait for Prettier to format a single file.
PRETTIER_TIMEOUT_SECONDS = 60


class PrettierFormatter(Formatter):
    name = "prettier"

    _LANG_EXT = {
        "javascript": "js",
        "typescript": "ts",
        "jsx": "jsx",
        "tsx": "tsx",
        "flow": "js",
        "css": "css",
        "scss": "scss",
        "less": "less",
        "html": "html",
        "graphql": "graphql",
        "vue": "vue",
        "markdown": "md",
    }

    def __init__(self) -> None:
        self._binary, self._use_npx = self._resolve_binary()

    @property
    def extensions(self) -> Iterable[str]:
        return tuple(sorted(set(self._LANG_EXT.values())))

    @property
    def languages(self) -> Iterable[str]:
        return tuple(sorted(self._LANG_EXT.keys()))

    def _resolve_binary(self) -> tuple[str | None, bool]:
        """Resolve the Prettier executable.

        Priority:
        1. ``PRETTIER_BIN`` environment variable (explicit user choice).
        2. Local project ``node_modules/.bin/prettier`` (most reliable,
           avoids npx shim issues on Windows).
        3. ``prettier`` on PATH.
        4. ``npx`` on PATH — only as a last resort; it downloads Prettier on
           every run and is slow, so it is used only if nothing else exists.

        Returns ``(binary_path_or_None, use_npx)``.
        """
        env = os.environ.get("PRETTIER_BIN")
        if env:
            return env, False

        # Local project install (most reliable, avoids npx shim issues on Windows).
        here = Path(__file__).resolve().parents[2]
        # .cmd first: it is directly executable via CreateProcess on Windows.
        for name in ("prettier.cmd", "prettier"):
            local = here / "node_modules" / ".bin" / name
            if local.is_file():
                return str(local), False

        # System prettier on PATH.
        found = shutil.which("prettier")
        if found:
            return found, False

        # npx as a last resort — not silent, not preferred.
        found = shutil.which("npx")
        if found:
            return found, True

        return None, False

    def _extension_for(self, language: str | None) -> str:
        if not language:
            return "js"
        return self._LANG_EXT.get(language.lower(), "js")

    def extension_language(self, ext: str) -> str:
        return self._LANG_EXT.get(ext.lower(), "js")

    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        if not self._binary:
            raise ExecutableNotFoundError(
                "Prettier is not installed. Install it with "
                "`npm install --save-dev prettier` or set PRETTIER_BIN to the "
                "prettier executable.",
                recovery="`npm install --save-dev prettier` or set PRETTIER_BIN.",
            )

        if self._use_npx:
            # npx is a last resort; make the cost visible instead of silent.
            import warnings

            warnings.warn(
                "Using npx to run Prettier (slow, downloads on every run). "
                "Install Prettier locally: `npm install --save-dev prettier` "
                "or set PRETTIER_BIN to the prettier executable.",
                stacklevel=2,
            )

        ext = self._extension_for(language)
        args = [self._binary]
        if self._use_npx:
            args.append("prettier")
        args += [
            "--print-width",
            str(config.line_width),
            "--tab-width",
            str(config.indent_width),
        ]
        if config.indent_char == "\t":
            args.append("--use-tabs")
        if config.quote_style == "single":
            args.append("--single-quote")
        if not config.semicolons:
            args.append("--no-semi")
        trailing = config.trailing_commas
        if trailing == "none":
            args += ["--trailing-comma", "none"]
        elif trailing == "es5":
            args += ["--trailing-comma", "es5"]
        else:
            args += ["--trailing-comma", "all"]

        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", suffix=f".{ext}", delete=False, encoding="utf-8"
            ) as tmp:
                tmp.write(source)
                tmp_path = tmp.name
            args.append(tmp_path)
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=PRETTIER_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as exc:
            raise ExecutableNotFoundError(
                f"Prettier binary not found: {self._binary}",
                recovery="`npm install --save-dev prettier` or set PRETTIER_BIN.",
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise FormatterTimeoutError(
                f"Prettier timed out after {PRETTIER_TIMEOUT_SECONDS}s "
                f"formatting {language or 'unknown'} source",
                recovery="Use a smaller file or increase PRETTIER_TIMEOUT_SECONDS.",
            ) from exc
        finally:
            if tmp_path is not None:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        if result.returncode != 0:
            stderr = result.stderr.strip()
            # Prettier prints a human-readable syntax error to stderr.
            # Include exit code and language for debugging.
            detail = stderr or f"exit code {result.returncode}"
            raise ParseError(
                f"Prettier failed to format {language or 'unknown'} source: {detail}"
            )

        out = result.stdout
        if not out.endswith("\n"):
            out += "\n"
        return out

    def is_available(self) -> bool:
        """Prettier is available only if its binary was resolved."""
        return self._binary is not None
