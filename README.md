# Hubstry Quantum-Ready Sustainable Logistics Platform

<p align="center">
  <a href="https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum/actions/workflows/ci.yml"><img src="https://github.com/Hubstry-DeepTech/hubstry-logistics-quantum/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/D_Wave-Ocean_SDK-7F2DB0?logo=dwave&logoColor=white" alt="D-Wave Ocean SDK">
  <img src="https://img.shields.io/badge/License-CC_BY--NC--SA_4.0-lightgrey" alt="CC BY-NC-SA 4.0">
  <img src="https://img.shields.io/badge/PQC-simula%C3%A7%C3%A3o%20did%C3%A1tica-lightgrey" alt="PQC — simulação didática">
</p>

> Demonstrador local de otimização de rotas com dados de exemplo, QUBO, simulated annealing clássico, métricas ambientais estimadas e uma camada de segurança didática.

## Estado atual

Este repositório é um demonstrador local, não um sistema de gestão de frotas em produção.

- O QUBO (Quadratic Unconstrained Binary Optimization, otimização binária quadrática sem restrições) pode ser amostrado pelo `dwave-neal`, que executa **simulated annealing clássico**. Nenhum solver quântico, híbrido ou QPU foi exercitado neste projeto.
- A formulação legada (usada pelo MVP e pelo benchmark) tem erros documentados em [QUBO_REVIEW.md](docs/audit/QUBO_REVIEW.md) e não deve ser apresentada como CVRP/VRP validado. Uma formulação corrigida (`core_layer/qubo_cvrp.py`) foi validada por enumeração completa apenas em 4 instâncias minúsculas (≤ 22 variáveis), contra uma referência exata e um verificador independente; ver [S04_RESULTS.md](docs/validation/S04_RESULTS.md). Não há alegação de desempenho, escala ou integração ao MVP.
- A camada de criptografia pós-quântica é uma simulação arquitetural e não oferece segurança para dados reais. Ver [AUDIT.md](docs/audit/AUDIT.md).
- Métricas ambientais do demonstrador são estimativas; emissões não foram medidas. Ver [RISKS.md](docs/audit/RISKS.md).
- O TRL (Technology Readiness Level, nível de maturidade tecnológica) é avaliado separadamente por subsistema em [TRL_ASSESSMENT.md](docs/audit/TRL_ASSESSMENT.md). TRL 4 é uma meta futura condicionada a validação reproduzível, não um estado declarado do sistema.
- `data/porto_taxi_sample.csv` é uma **amostra ilustrativa de proveniência não verificada**. Ela não comprova trajetórias reais e não é classificada como sintética sem evidência. Ver [data/README.md](data/README.md) e [PROVENANCE.md](docs/audit/PROVENANCE.md).

## Componentes do demonstrador

- `run_mvp.py`: orquestra o fluxo local.
- `iot_layer/`: lê a amostra CSV ou gera pontos simulados e calcula distâncias Haversine.
- `core_layer/`: contém SA Python, BQM opcional com `neal`, solver OR-Tools opcional e cálculo de indicadores.
- `security_layer/`: demonstração didática baseada em SHA3/XOR/MAC; não é PQC de produção.
- `dashboard/`: visualização Streamlit de artefato legado de apresentação. Ver [dashboard/README.md](dashboard/README.md).

## Dados e resultados históricos

Os arquivos `benchmark_results.json` e `dashboard/data/benchmark_results.json` são artefatos **legados e não reproduzidos**. Foram gerados/apresentados com a amostra ilustrativa e distâncias em linha reta (Haversine); não são evidência científica validada, não demonstram redução operacional de emissões e não permitem conclusão de competitividade entre solvers.

Os dois arquivos têm produtores, consumidores e esquemas diferentes. A documentação de proveniência registra essa distinção; a unificação está planejada para S05 e não é implementada nesta versão.

## Execução local

```bash
# Fluxo local com dependências padrão
python run_mvp.py

# Modo opcional com dwave-neal, se instalado
python -m pip install -r requirements-dwave.txt
python run_mvp.py --dwave
```

A execução local não valida a formulação matemática, não mede emissões e não comprova desempenho relativo.

## Suporte Python

- **Versão mínima requerida:** Python 3.11.
- **Versões efetivamente testadas pela CI no PR #5:** Python 3.11 e 3.15, ambas aprovadas na execução `50060890526`. Compatibilidade futura só deve ser declarada após novos jobs aprovados.
- **Dockerfile:** `python:3.11-slim`.

## Camada de dados e pesquisa (Etapa 1)

`data_layer/` define instâncias imutáveis com proveniência, leitores CVRPLIB/Solomon e LoggiBUD e download verificado por SHA-256 (ver [data_layer/README.md](data_layer/README.md)). As dependências de pesquisa são opcionais: `python -m pip install -r requirements-research.txt`. O caminho padrão (`python run_mvp.py`) continua em stdlib.

## Documentação de auditoria

- [Arquitetura, alegações e hipóteses](docs/audit/AUDIT.md)
- [Revisão da formulação QUBO](docs/audit/QUBO_REVIEW.md)
- [Autoria e hipóteses de inovação](docs/audit/AUTHORSHIP.md)
- [Proveniência e licenças](docs/audit/PROVENANCE.md)
- [TRL por subsistema](docs/audit/TRL_ASSESSMENT.md)
- [Riscos](docs/audit/RISKS.md)
- [Planejamento pós-S00](docs/specs/README.md)

## Roadmap

Os sprints S02–S10 permanecem em HOLD. A sequência e os portões de autorização estão em [docs/specs/README.md](docs/specs/README.md). Nenhum sprint futuro está implementado por este documento.

## Licença

[CC BY-NC-SA 4.0](LICENSE). A licença do repositório não substitui os direitos e licenças específicos de dados e dependências de terceiros.
