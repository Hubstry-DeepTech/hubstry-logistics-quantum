# Dashboard do demonstrador

Aplicação Streamlit que apresenta um **artefato legado de demonstração**. Ela não é evidência de TRL, desempenho, redução de emissões, proveniência de dados ou validação científica.

## Dados exibidos

O dashboard consome exclusivamente `dashboard/data/benchmark_results.json`, um artefato estático de apresentação. Se o arquivo estiver ausente ou não passar na validação interna, a interface usa dados de fallback também embutidos no código.

O `benchmark.py` produz outro arquivo, `benchmark_results.json` na raiz. Ele possui esquema diferente (`results`) do esquema aceito pelo dashboard (`solvers` e `locations`). Executar `benchmark.py` não atualiza automaticamente o arquivo consumido pela interface. Os dois artefatos são legados, não reproduzidos e não são evidência científica validada.

A origem da amostra exibida é de proveniência não verificada. Consulte [../data/README.md](../data/README.md) e [../docs/audit/PROVENANCE.md](../docs/audit/PROVENANCE.md).

A unificação de produtor, consumidor e esquema é tarefa planejada para S05. Esta versão não altera a integração funcional.

## Arquivos

| Arquivo | Função |
|---|---|
| `dashboard.py` | Aplicação Streamlit e dados de fallback legados |
| `requirements.txt` | Dependências do dashboard |
| `data/benchmark_results.json` | Artefato estático de apresentação consumido pelo dashboard |

## Execução local

```bash
python -m pip install -r dashboard/requirements.txt
streamlit run dashboard/dashboard.py
```

A execução da interface não revalida os resultados nem transforma suas métricas em evidência operacional. O botão de reexecução permanece um comportamento legado: o produtor escreve o JSON da raiz, cujo esquema não é consumido pelo dashboard.

## Licença

CC BY-NC-SA 4.0 — Hubstry DeepTech.
