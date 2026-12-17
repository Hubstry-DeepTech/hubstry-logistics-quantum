# S00 — Auditoria técnica e científica

**Escopo:** leitura estática e histórico Git do repositório. Nenhum benchmark, contêiner, dashboard, dependência opcional ou serviço externo foi executado.

**Commit auditado:** `1129c1bc80ec2f8ccc86b36731e9b1dd8af4d31b` (`main`, 2026-08-17, merge do PR #3).

## Arquitetura real

| Área | Estado encontrado | Evidência |
|---|---|---|
| `run_mvp.py` | Orquestra simulador, otimizador, cálculo de sustentabilidade e envelope de segurança local. | `run_mvp.py:40-83` |
| `simulation/` | `FleetSimulator` encadeia componentes locais; não há ambiente operacional. | `simulation/simulate_fleet.py:39-89` |
| `iot_layer/` | Lê CSV local, seleciona seis entregas com seed e calcula matriz Haversine. Não há MQTT, REST, telemetria ao vivo ou malha viária. | `iot_layer/iot_bridge.py:126-160` |
| `core_layer/` | Contém SA Python, BQM + `neal` opcional, solver OR-Tools separado e cálculo de KPI. A formulação BQM não representa rota VRP válida. | `core_layer/quantum_optimizer.py:56-246`; `core_layer/ortools_solver.py:45-153` |
| `security_layer/` | Demonstração didática SHA3/XOR/MAC. Não implementa KEM, assinatura pública, AEAD, TLS nem gestão operacional de chaves. | `security_layer/pqc_wrapper.py:57-202`; `security_layer/security_bridge.py:27-142` |
| `dashboard/` | Aplicação Streamlit com resultados próprios/hardcoded, desconectada do JSON gravado por `benchmark.py`; há chamada a `subprocess` sem import. | `dashboard/dashboard.py:1-128,280-310` |
| `benchmark.py` | Compara SA local, `neal` e OR-Tools em seis entregas. Não fixa ambiente, não repete execuções e não valida equivalência de formulação. | `benchmark.py:34-182` |
| CI / Docker | CI executa smoke tests e MVP em Python 3.9/3.11. Docker instala `requirements.txt` vazio; dependências são ranges sem lock. | `.github/workflows/ci.yml:1-25`; `Dockerfile`; `requirements*.txt` |

## Hipóteses H1–H7

| Hipótese | Status | Evidência |
|---|---|---|
| H1 — CSV Porto manual, parcelas inventadas, sem dataset de trajetórias real no histórico | **Confirmada parcialmente.** Há 30 linhas de coordenadas/`parcels`, sem ID de táxi, timestamp, trilha, script de extração, licença ou cadeia de custódia. O único commit que introduziu o CSV é `5378137`; inspeção de todo o histórico não encontrou carregamento de trajetórias. Deve ser tratado como **amostra ilustrativa de proveniência não verificada**. A origem manual, a invenção de cada parcela e a classificação como sintética não são demonstráveis apenas pelo repositório. | `data/porto_taxi_sample.csv:1-31`; `git log --all -- data/porto_taxi_sample.csv`; SHA-256 `ab744966…14bff36c` |
| H2 — Distâncias Haversine, não malha viária | **Confirmada.** | `iot_layer/iot_bridge.py` (matriz Haversine); inexistência de OSRM/roteamento viário |
| H3 — Benchmark de seis entregas; OR-Tools supera QUBO | **Confirmada para o artefato publicado, não reexecutada.** JSON contém 6 entregas e 40,86 km (OR-Tools), 43,14 km (`neal`) e 46,61 km (SA). | `benchmark.py:48-60`; `benchmark_results.json` |
| H4 — Badge “CO₂ Reduction 48.6%” sem base reproduzível | **Confirmada.** O valor está no README/JSON, mas sem comando registrado, versões, hardware, rotas ou baseline operacional. A baseline é sintética. | `README.md:11`; `benchmark_results.json`; `core_layer/sustainability_calc.py:82-166` |
| H5 — D-Wave somente `neal` local; sem híbrido/QPU exercitados | **Confirmada.** Não há `DWaveSampler`, solver híbrido, embedding, credencial usada ou resultado QPU. | `core_layer/quantum_optimizer.py:34-41,249-`; `requirements-dwave.txt` |
| H6 — `pqc_wrapper.py` simula PQC | **Confirmada.** O próprio módulo declara placeholders e implementa XOR com SHA3 e MAC simétrico. | `security_layer/pqc_wrapper.py:57-73,94-202` |
| H7 — Scripts avulsos e JSON duplicado | **Confirmada.** Há `fix_readme_accents.py`, `update_readme.py`, JSON na raiz e outro em `dashboard/data/`, com hashes e esquemas diferentes. | raiz; `dashboard/data/benchmark_results.json`; hashes S00 |

## Afirmações materiais do README

| Afirmação | Classificação | Evidência / motivo |
|---|---|---|
| Pipeline local IoT + QUBO + CO₂ + camada didática de segurança | **verificada** como demonstrador local simulado | `run_mvp.py:40-83`; módulos citados |
| Arquitetura pronta para produção | **falsa** | não há serviço, persistência, autenticação, dados vivos, observabilidade ou segurança aplicável; `config/settings.py` define desenvolvimento |
| QUBO mapeia VRP resolvível por annealers | **falsa** como formulação VRP correta | não há variável de arco/posição, cobertura exata ou capacidade válida; ver `QUBO_REVIEW.md` |
| Integração `dimod` + `neal` | **verificada condicionalmente** à instalação opcional | `core_layer/quantum_optimizer.py:34-41,249-` |
| “Trocar para `DWaveSampler()`” e rodar QPU sem mudança | **falsa** | nenhum import/integração/embedding/QPU existe |
| Não reivindica vantagem quântica | **verificada** como ressalva documental | `README.md:101-126` |
| MVP validado | **não verificada** | smoke tests e um JSON não formam validação independente/reproduzível |
| PQC é simulação sem garantia | **verificada** | `README.md:128-161`; `pqc_wrapper.py` |
| Dados GPS reais de 442 táxis do Porto | **não verificada** | CSV não possui proveniência ou dados de trajetória verificáveis |
| Números 43,14 km / 48,6% | **verificada** apenas como conteúdo do JSON; **não verificada** como resultado científico | `benchmark_results.json` sem ambiente/metadados |
| `neal` fecha 66% do gap | **falsa** | com os próprios valores, o fechamento é aproximadamente 60,3% |
| `neal` 7,5× mais rápido | **verificada** apenas para o único artefato armazenado | 7,7304 / 1,0256 ≈ 7,54 |
| Dashboard é evidência de TRL 4→5 | **falsa** | interface não prova maturidade; dados divergentes e falha de rerun |
| Haversine/GPS-aware routing | **verificada** somente como Haversine, não como roteamento viário | `iot_bridge.py` |
| Tracking UE 2030 / redução vs. baseline 1990 | **não verificada** | não existe baseline de 1990 nem inventário de emissões |
| Originalidade/titularidade absoluta | **não verificada** | log prova autoria declarada de commits, não originalidade, direitos exclusivos ou direitos sobre dados de terceiros |

## Qualidade e reprodutibilidade

- **Testes:** somente `tests/test_smoke.py`, sete smoke tests. Não cobrem QUBO, viabilidade, QPU, dashboard, OSRM, proveniência ou adversários criptográficos.
- **Cobertura:** não medida; não há configuração/relatório de cobertura.
- **CI:** executa `pytest -q` e `python run_mvp.py` em 3.9 e 3.11. Não instala dependências opcionais e contradiz o badge Python 3.8+.
- **Docker:** imagem sem digest fixado e com `requirements.txt` sem dependências; não valida OR-Tools, Ocean ou dashboard.
- **Dependências:** apenas limites mínimos; sem lockfile, hashes, SBOM ou inventário de licenças.
- **Reprodutibilidade:** seed existe para o fluxo local, mas não há manifestação de ambiente, hardware, versões, instância, resultados por repetição nem comando que reconstitua números publicados.

## Conclusão

O repositório é defensável como demonstrador didático local de composição de componentes. Não há evidência para apresentar o núcleo como VRP-QUBO validado, a camada como PQC, o caminho como integração QPU, os números ambientais como redução operacional, ou o sistema como TRL 4–5.

## Complemento: demais afirmações materiais do README

Afirmações meramente editoriais (títulos, traduções, instruções de instalação) não são hipóteses técnicas e não foram classificadas. As afirmações materiais restantes são:

| Afirmação | Classificação | Evidência / motivo |
|---|---|---|
| Saída esperada: pipeline ~0,07 s, 12 variáveis, 1 veículo, ~43 km, ~13 kg, ~49%, ~88% | **não verificada** | não há execução S00 nem ambiente que reproduza o bloco; 12 variáveis é condicional a N=7/K=2; CO₂ e progresso são estimativas sobre baseline sintética |
| Conceitos de `iot-protocol-hubstry`, `gurudev-core`, `hubstry-security` integrados | **não verificada** | não há checkout/referência versionada desses repositórios no escopo auditado; há apenas comentários e módulos locais |
| GPS real em tabela de repositórios integrados | **não verificada** | contradita por ausência de cadeia de custódia do CSV |
| QUBO pronto para annealers e upgrade sem alteração | **falsa** | BQM não é VRP válido e não há adaptador QPU/embedding; ver `QUBO_REVIEW.md` |
| OR-Tools GLS para CVRP | **verificada** como implementação/adaptador condicional | `core_layer/ortools_solver.py`; não comprova padrão de indústria ou equivalência experimental |
| Configuração ajusta tamanho de frota | **não verificada** conforme descrita | constantes existem, mas `FLEET_SIZE` não limita o tamanho estimado do solver |
| Configuração ajusta algoritmo PQC/rotação | **não verificada** como controle de segurança | os nomes são placeholders; rotação não é automática e não mantém envelopes antigos |
| `USE_REAL_DATA=True` fornece dados reais | **falsa** | ativa apenas a leitura do CSV sem proveniência verificada |
| Estrutura de arquivos retrata módulos existentes | **verificada parcialmente** | módulos listados existem; comentários “GPS reais”, “telemetria” e “QUBO VRP” carregam as limitações já classificadas |
| Roadmap: QPU, ingestão ao vivo, multi-depósito, QAOA e produção pendentes | **verificada** por ausência de implementação no commit | busca de código/arquitetura S00 |
| Roadmap: dataset GPS real integrado | **não verificada** | ausência de origem e licença do CSV |
| Dashboard Streamlit com visualização | **verificada** como código, **não verificada** como resultado auditável | código Streamlit existe; dados são divergentes/hardcoded e rerun falha sem import `subprocess` |
