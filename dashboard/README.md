# Painel de resultados do benchmark

Aplicacao Streamlit que le **somente** o contrato canonico `hlq.benchmark-results/1` (ver `hlq_bench/contract.py`), por padrao `results/benchmark_results.json` (Trilha A); a barra lateral tambem oferece `results/trackb_results.json` (Trilha B, sem BKS, com emissoes ESTIMADAS). Outro caminho: variavel de ambiente `HLQ_RESULTS`.

- Nao ha dados embutidos nem reserva. Sem arquivo valido, o painel mostra o erro e para.
- Mostra por instancia: viabilidade (verificador independente), custo, gap contra a BKS publicada (BKS nao e otimo comprovado), tempo, timeouts e erros, alem do protocolo, ambiente e limitacoes registradas.
- Nao avalia maturidade (TRL), nao mede emissoes e nao indica vantagem quantica. Uma execucao em runner do GitHub Actions nao e prova de desempenho geral.

Os dois `benchmark_results.json` anteriores (esquemas incompativeis, nao reproduzidos) foram preservados em [`docs/legacy/`](../docs/legacy/README.md) e **nao** sao mais lidos pelo painel.

## Executar

```bash
python -m pip install -r dashboard/requirements.txt
streamlit run dashboard/dashboard.py
```

Produzir novos resultados: workflow **E2-B Benchmark** (GitHub Actions) ou `python benchmark.py --protocol benchmarks/protocol_e2b.json --out results/benchmark_results.json` em ambiente autorizado.

Licenca: CC BY-NC-SA 4.0.
