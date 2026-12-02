# Axiom Benchmark Results

Repeats per size: 5

## Dependency versions
- prettier: not installed
- black: black, 26.1.0 (compiled: yes)
- ruamel.yaml: 0.18.17

| language | entries | source bytes | cold start (s) | avg seconds | bytes/sec |
| --- | --- | --- | --- | --- | --- |
| json | 10 | 604 | 2144.386362 | 0.000127 | 4767919.2 |
| json | 100 | 6367 | 2144.387532 | 0.0014 | 4547532.3 |
| json | 1000 | 67570 | 2144.400056 | 0.015136 | 4464191.3 |
| yaml | 10 | 743 | 2144.529833 | 0.010143 | 73252.8 |
| yaml | 100 | 7766 | 2144.594953 | 0.102965 | 75423.8 |
| yaml | 1000 | 81569 | 2145.210506 | 1.068651 | 76328.9 |
| markdown | 10 | 820 | 2151.62099 | 1.034758 | 792.5 |
| markdown | 100 | 8560 | 2162.589269 | 1.171829 | 7304.8 |
| markdown | 1000 | 89560 | 2169.568345 | 5.531454 | 16191.0 |
| javascript | 10 | 373 | 2199.717271 | 0.916744 | 406.9 |
| javascript | 100 | 4156 | 2207.087498 | 1.120082 | 3710.4 |
| javascript | 1000 | 46459 | 2213.770642 | 2.694517 | 17242.1 |

