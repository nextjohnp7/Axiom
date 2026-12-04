#!/usr/bin/env python3
"""Performance benchmark for the Axiom formatter.

Generates source files for JSON, YAML, JavaScript, and Markdown, formats them
repeatedly, and reports wall-clock time plus throughput. Cold start (first
call) is measured separately from warm calls.

Results are written to BENCHMARK.md.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from axiom import Axiom

REPEATS = 5
SIZES = [10, 100, 1000]  # number of top-level entries
LARGE_SIZES = [15000]  # entries that produce >1 MB source for JSON/YAML


def make_json(n: int) -> str:
    data = {
        f"key_{i:06d}": {"a": i, "b": [i, i + 1, i + 2], "c": "x" * 20}
        for i in range(n)
    }
    return json.dumps(data, separators=(",", ":"))


def make_yaml(n: int) -> str:
    lines = []
    for i in range(n):
        lines.append(f"key_{i:06d}:")
        lines.append(f"  a: {i}")
        lines.append("  b:")
        lines.append(f"    - {i}")
        lines.append(f"    - {i + 1}")
        lines.append(f"    - {i + 2}")
        lines.append(f"  c: {'x' * 20}")
    return "\n".join(lines) + "\n"


def make_js(n: int) -> str:
    lines = [
        f"const obj{i} = {{ a: {i}, b: [{i}, {i + 1}, {i + 2}] }};"
        for i in range(n)
    ]
    return "\n".join(lines) + "\n"


def make_md(n: int) -> str:
    lines = []
    for i in range(n):
        lines.append(f"# Section {i}")
        lines.append("")
        lines.append(f"Some text with **bold** and *italic* item {i}.")
        lines.append("")
        lines.append(f"- item {i}.1")
        lines.append(f"- item {i}.2")
        lines.append("")
    return "\n".join(lines) + "\n"


def _tool_version(command: list[str]) -> str:
    """Return version string for a CLI tool, or 'not installed'."""
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return result.stdout.strip().splitlines()[0]
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return "not installed"


def _dependency_versions() -> dict[str, str]:
    """Collect versions of formatters Axiom depends on."""
    versions: dict[str, str] = {}
    versions["prettier"] = _tool_version(["prettier", "--version"])
    versions["black"] = _tool_version(["black", "--version"])
    try:
        import ruamel.yaml  # type: ignore

        versions["ruamel.yaml"] = getattr(ruamel.yaml, "__version__", "unknown")
    except ImportError:
        versions["ruamel.yaml"] = "not installed"
    return versions


def bench(
    name: str, maker: Callable[[int], str], language: str, sizes: list[int]
) -> list[dict]:
    axiom = Axiom()
    results = []
    for n in sizes:
        source = maker(n)

        # Cold start: first call after fresh Axiom instance.
        cold_start = time.perf_counter()
        axiom.format_string(source, language)
        cold_seconds = time.perf_counter() - cold_start

        # Warm calls: repeated formatting of the same source.
        times = []
        for _ in range(REPEATS):
            start = time.perf_counter()
            axiom.format_string(source, language)
            times.append(time.perf_counter() - start)
        avg = sum(times) / len(times)

        results.append(
            {
                "language": language,
                "entries": n,
                "source_bytes": len(source.encode("utf-8")),
                "cold_start_seconds": round(cold_seconds, 6),
                "avg_seconds": round(avg, 6),
                "bytes_per_sec": round(len(source) / avg, 1) if avg > 0 else 0,
            }
        )
    return results


def main() -> None:
    large = "--large" in sys.argv
    sizes = LARGE_SIZES if large else SIZES
    versions = _dependency_versions()

    all_results = []
    all_results += bench("json", make_json, "json", sizes)
    all_results += bench("yaml", make_yaml, "yaml", sizes)
    all_results += bench("markdown", make_md, "markdown", sizes)
    try:
        all_results += bench("javascript", make_js, "javascript", sizes)
    except Exception as exc:  # prettier may not be available
        print(f"JavaScript benchmark skipped: {exc}")

    lines = ["# Axiom Benchmark Results", ""]
    lines.append(f"Repeats per size: {REPEATS}")
    lines.append("")
    lines.append("## Dependency versions")
    for name, ver in versions.items():
        lines.append(f"- {name}: {ver}")
    lines.append("")
    lines.append(
        "| language | entries | source bytes | cold start (s) | avg seconds | bytes/sec |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for r in all_results:
        lines.extend(
            [
                f"| {r['language']} | {r['entries']} | {r['source_bytes']} | "
                f"{r['cold_start_seconds']} | {r['avg_seconds']} | "
                f"{r['bytes_per_sec']} |",
            ]
        )
    lines.append("")

    print("\n".join(lines))

    out = Path("BENCHMARK.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
