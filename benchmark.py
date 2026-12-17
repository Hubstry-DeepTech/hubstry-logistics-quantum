#!/usr/bin/env python3
"""
Benchmark multissolver reprodutivel (E2-B, Trilha A).

    python benchmark.py --protocol benchmarks/protocol_e2b.json --out artifacts/results.json

Grava UM documento no contrato canonico `hlq.benchmark-results/1`
(ver hlq_bench/contract.py). Roda no GitHub Actions (workflow E2-B Benchmark);
nao execute campanhas pesadas em maquina pessoal.

O executor legado esta em legacy/benchmark_legacy.py (apenas referencia).
"""

import sys

from hlq_bench.runner import main

if __name__ == "__main__":
    sys.exit(main())
