# Artefatos de benchmark legados (preservados)

Os dois `benchmark_results.json` anteriores ao E2-B foram **movidos sem alteracao** (SHA-256 identico ao registrado no S00) e **substituidos** pelo contrato canonico `hlq.benchmark-results/1` (`results/benchmark_results.json`, ver `hlq_bench/contract.py`).

| Arquivo | Origem | SHA-256 |
|---|---|---|
| `benchmark_results.root.legacy.json` | antigo `benchmark_results.json` da raiz (produzido por `benchmark.py` legado) | `455f48851f0fc3d327dc5a2f9859929e8e23d3f537c612aceb7d85f98e7e362a` |
| `benchmark_results.dashboard.legacy.json` | antigo `dashboard/data/benchmark_results.json` (estatico, consumido pelo dashboard antigo) | `a1533853c2e3046e5c90364e26ea2f7a8abdf97572649597ed743f69c3dda220` |

Ambos sao **legados, nao reproduzidos e sem valor de evidencia**: amostra de proveniencia nao verificada, formulacao QUBO legada invalida, uma unica execucao, esquemas incompativeis entre si. Mantidos apenas para rastreabilidade.
