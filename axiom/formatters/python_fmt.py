"""Python formatter wrapping Black CLI.

Black is the established, opinionated Python formatter. It has almost no
configuration (by design), so Axiom passes through only line-length and lets
Black decide the rest. Black is an optional dependency: install with
``pip install axiom[python]``.

Error handling:
- ``UnsupportedLanguageError`` — Black binary is not installed.
- ``ParseError`` — Black rejected the source (invalid Python syntax).
- ``FormattingError`` — Black timed out or failed for another reason.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterable

from ..config import Config
from ..errors import (
    ExecutableNotFoundError,
    FormatterTimeoutError,
    ParseError,
)
from .base import Formatter

#: Maximum seconds to wait for Black to format a single file.
BLACK_TIMEOUT_SECONDS = 60


class BlackFormatter(Formatter):
    name = "python"

    @property
    def extensions(self) -> Iterable[str]:
        return ("py",)

    @property
    def languages(self) -> Iterable[str]:
        return ("python", "py")

    def _resolve_binary(self) -> str | None:
        """Resolve the Black executable.

        Priority:
        1. ``BLACK_BIN`` environment variable.
        2. ``black`` on PATH.
        """
        import os
        import shutil

        env = os.environ.get("BLACK_BIN")
        if env:
            return env
        return shutil.which("black")

    def __init__(self) -> None:
        self._binary = self._resolve_binary()

    def _extension_for(self, language: str | None) -> str:
        if not language:
            return "py"
        mapping = {"python": "py", "py": "py"}
        return mapping.get(language.lower(), "py")

    def extension_language(self, ext: str) -> str:
        return "python"

    def format(
        self, source: str, config: Config, language: str | None = None
    ) -> str:
        if not self._binary:
            raise ExecutableNotFoundError(
                "Black is not installed. Install it with "
                "`pip install axiom[python]` or set BLACK_BIN to the black "
                "executable.",
                recovery="`pip install axiom[python]` or set BLACK_BIN.",
            )

        # Black reads from stdin when given "-" as the file argument.
        args = [
            self._binary,
            "-",
            "--quiet",
            f"--line-length={config.line_width}",
        ]
        if config.indent_char == "\t":
            # Black uses spaces only; --skip-string-normalization is unrelated.
            # Black does not support tabs, so we warn via the error path if
            # the user insists on tabs. Black simply ignores tab config.
            pass

        try:
            result = subprocess.run(
                args,
                input=source,
                capture_output=True,
                text=True,
                timeout=BLACK_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as exc:
            raise ExecutableNotFoundError(
                f"Black binary not found: {self._binary}",
                recovery="`pip install axiom[python]` or set BLACK_BIN.",
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise FormatterTimeoutError(
                f"Black timed out after {BLACK_TIMEOUT_SECONDS}s "
                f"formatting {language or 'python'} source",
                recovery="Use a smaller file or increase BLACK_TIMEOUT_SECONDS.",
            ) from exc

        if result.returncode != 0:
            stderr = result.stderr.strip()
            # Black prints "cannot parse" for invalid Python syntax.
            detail = stderr or f"exit code {result.returncode}"
            raise ParseError(
                f"Black failed to format {language or 'python'} source: {detail}"
            )

        out = result.stdout
        if not out.endswith("\n"):
            out += "\n"
        return out

    def is_available(self) -> bool:
        """Black is available only if its binary was resolved."""
        return self._binary is not None
