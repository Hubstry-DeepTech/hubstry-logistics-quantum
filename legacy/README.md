# Legado (somente referencia)

- `benchmark_legacy.py`: executor exploratorio anterior ao E2-B. Usa a formulacao QUBO legada (com erros documentados em `docs/audit/QUBO_REVIEW.md`). Nao e evidencia cientifica.
- O motor QUBO legado continua em `core_layer/quantum_optimizer.py`, marcado como legado/deprecado; o MVP so o usa com `python run_mvp.py --legacy`.
