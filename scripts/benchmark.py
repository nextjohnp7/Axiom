#!/usr/bin/env python3
"""Performance benchmark for the Axiom formatter.

Generates large source files for JSON, YAML, and JavaScript, formats them
once, and reports wall-clock time plus formatted-size ratio. Results are
printed to stdout and appended to BENCHMARK.md for the record.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from axiom import Axiom

REPEATS = 3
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
        f"const obj{i} = {{ a: {i}, b: [{i}, {i + 1}, {i + 2}] }};" for i in range(n)
    ]
    return "\n".join(lines) + "\n"


def bench(
    name: str, maker, language: str, sizes: list[int] | None = None
) -> list[dict]:
    axiom = Axiom()
    sizes = sizes or SIZES
    results = []
    for n in sizes:
        source = maker(n)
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
                "avg_seconds": round(avg, 6),
                "bytes_per_sec": round(len(source) / avg, 1) if avg > 0 else 0,
            }
        )
    return results


def main() -> None:
    large = "--large" in sys.argv
    sizes = LARGE_SIZES if large else SIZES
    all_results = []
    all_results += bench("json", make_json, "json", sizes)
    all_results += bench("yaml", make_yaml, "yaml", sizes)
    try:
        all_results += bench("js", make_js, "javascript", sizes)
    except Exception as exc:  # prettier may not be available
        print(f"JS benchmark skipped: {exc}")

    lines = ["# Axiom Benchmark Results", "", f"Repeats per size: {REPEATS}", ""]
    lines.append("| language | entries | source bytes | avg seconds | bytes/sec |")
    lines.append("| --- | --- | --- | --- | --- |")
    for r in all_results:
        lines.extend(
            [
                f"| {r['language']} | {r['entries']} | {r['source_bytes']} | "
                f"{r['avg_seconds']} | {r['bytes_per_sec']} |",
            ]
        )
    lines.append("")
    print("\n".join(lines))

    out = Path("BENCHMARK.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
