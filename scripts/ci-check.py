#!/usr/bin/env python3
"""Local CI helper: run Axiom format check on files or directories.

Exits non-zero if any file is not formatted correctly, mirroring CI behavior.
Intended to be run before pushing or in a pre-commit hook.
"""

from __future__ import annotations

import sys

from axiom.cli import main


def main_cli(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        argv = ["--check", "."]
    return main(["--check", *argv])


if __name__ == "__main__":
    raise SystemExit(main_cli())
