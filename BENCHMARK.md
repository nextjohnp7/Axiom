# Axiom Benchmark Results

Repeats per size: 7

## Runtime environment
- os: Windows
- os_version: 10
- python: 3.11.9
- architecture: AMD64

## Dependency versions
- prettier: not installed
- black: black, 26.1.0 (compiled: yes)
- ruamel.yaml: 0.19.1

| language | entries | source bytes | cold start (s) | p50 (s) | p95 (s) | bytes/sec |
| --- | --- | --- | --- | --- | --- | --- |
| json | 10 | 604 | 0.000213 | 0.000126 | 0.000146 | 4782264.5 |
| json | 100 | 6367 | 0.001121 | 0.001166 | 0.001337 | 5458676.3 |
| json | 1000 | 67570 | 0.011234 | 0.011545 | 0.012223 | 5852547.3 |
| yaml | 10 | 743 | 0.017114 | 0.015725 | 0.019193 | 47248.1 |
| yaml | 100 | 7766 | 0.156786 | 0.157763 | 0.180584 | 49225.8 |
| yaml | 1000 | 81569 | 1.620903 | 1.85485 | 2.53518 | 43976.1 |
| markdown | 10 | 820 | 0.579296 | 0.397861 | 0.453251 | 2061.0 |
| markdown | 100 | 8560 | 0.933327 | 0.558393 | 0.582995 | 15329.7 |
| markdown | 1000 | 89560 | 2.001729 | 1.9961 | 4.151399 | 44867.5 |
| javascript | 10 | 373 | 0.986648 | 0.828157 | 1.922176 | 450.4 |
| javascript | 100 | 4156 | 1.046562 | 0.501196 | 0.605437 | 8292.2 |
| javascript | 1000 | 46459 | 0.936592 | 0.99467 | 1.588474 | 46708.0 |

