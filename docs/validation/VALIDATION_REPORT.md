# Relatório consolidado de validação (Etapa 2, E2-D)

Escopo: o que foi exercitado, com que dados, com que resultado, e se o **núcleo logístico** é elegível ao TRL 4. A decisão sobre TRL é do proprietário; este documento é uma proposta objetiva baseada em evidência. Todo número abaixo vem de execuções no GitHub Actions citadas por ID de run; nada foi estimado à mão.

## 1. Fronteira: o que foi e o que não foi exercitado

| Exercitado | Não exercitado |
|---|---|
| Camada de dados com proveniência e SHA-256 (CVRPLIB via espelho MIT; extrato OSM) | **LoggiBUD**: dados inacessíveis (ver 3.2) |
| Verificador independente de viabilidade, solução exata de referência | Computação quântica real (QPU/híbrido): nenhuma. O "QUBO" roda em `dwave-neal`, que é **simulated annealing clássico** |
| Matriz viária real (OSRM local) em região delimitada do Rio de Janeiro | Criptografia pós-quântica (camada de segurança é simulação didática) |
| Solvers clássicos (OR-Tools, PyVRP, CP-SAT) como referência funcional | Dados reais de demanda, frota heterogênea, janelas de tempo, trânsito |
| Pipeline completo: dados → matriz → solvers → verificador → métricas → emissões estimadas → relatório/dashboard | Medição de emissões (só estimativa) |
| QUBO decomposto + SA como modalidade **experimental** | Qualquer alegação de vantagem quântica |

## 2. Reprodução (comando único)

Workflow **E2 Validation (single command)**, `.github/workflows/e2-validation.yml` (`workflow_dispatch`). Ele chama a Trilha A (`e2b-benchmark.yml`) e a Trilha B (`e2c-trackb.yml`). Cada job tem limite de 55 min; no run `50121528631` a Trilha B levou cerca de 16,5 min de relógio (grande parte baixando o PBF de 866 MB e construindo o grafo OSRM), e a Trilha A (run `50121528235`), cerca de 15 min. Downloads, OSRM e benchmarks rodam só no Actions. Testes locais: `python -m pytest -q` (149 passaram, 1 pulado, com dependências opcionais; sem elas, parte é pulada).

## 3. Dados e proveniência

### 3.1 Trilha A (CVRPLIB)
A-n32-k5, P-n16-k8 e X-n101-k25, espelho MIT (PyVRP/VRPLIB, commit `309f189…`), SHA-256 fixados em `data_layer/sources.py`; matriz original; gap contra BKS publicada (não é ótimo provado). Detalhes: [E2A_ACQUISITION.md](E2A_ACQUISITION.md), [E2B_RESULTS.md](E2B_RESULTS.md).

### 3.2 LoggiBUD: limitação registrada
- O repositório oficial `loggi/loggibud` retornou HTTP 404 pela API do GitHub no Actions (run `50115088605`) e não aparece na lista da organização.
- A única cópia achada, `thnery/loggibud` (commit `cda04c23…`), não tem LICENSE nem dados.
- O link documentado do dataset (`loggibud.s3.amazonaws.com/dataset.zip`) retorna 404.
- Consequência: **não há hash nem licença verificável de dados LoggiBUD; nenhum foi declarado**. O leitor foi corrigido ao esquema documentado (campo `region` opcional) e testado com fixture sintética, mas não foi exercitado com dados reais.

### 3.3 Trilha B (derivada do OpenStreetMap, NÃO é LoggiBUD)
- Fonte: Geofabrik `sudeste-261216.osm.pbf`, ODbL 1.0, 866.475.653 bytes, SHA-256 `64ef8e087cf26e3ff459867ee5e84fd661ac51eb4ad3189ef5b1f381030037cc` (medido no run `50119074546`; o run `50121528631` o verificou contra o valor fixado e passou). Arquivos datados do Geofabrik podem não ser retidos: limite de reprodutibilidade.
- Recorte `[-43.30,-23.02,-43.10,-22.85]` (osmium), SHA-256 do recorte `7149c7a8…ef8`; OSRM `osrm/osrm-backend:v5.25.0`, algoritmo MLD, `car.lua`, container local (a tentativa com v5.27.1 falhou: a tag não existe no Docker Hub; ver run `50119074546`).
- 40 entregas sorteadas com semente fixa (20261217) numa sub-região (Centro/Zona Sul) e ajustadas à rede por `/nearest` (máx. 233 m); **demandas sintéticas** (inteiros 1–10, soma 245), capacidade 28. Matriz de distâncias do `/table` (metros inteiros, assimétrica: 817 pares). Instância preparada versionada em `results/trackb_prepared_instance.json` (36 KB; `content_sha256` `0012bbb2…1bb0`).
- A capacidade foi escolhida antes de ver resultados. A configuração do QUBO veio das evidências do E2-B, sem novo ajuste.
- Trilha B **não tem BKS**; a referência é a melhor solução experimental entre os solvers do próprio protocolo. As trilhas nunca são misturadas (o contrato rejeita).

## 4. Resultados

### 4.1 Trilha A (E2-B, run `50106406185`; reproduzido em `50109851612`)
- PyVRP e OR-Tools atingem a BKS em A-n32-k5 e P-n16-k8. Em X-n101-k25, PyVRP: melhor 27.591 (0,00 %), média 27.655,2 (0,23 %); OR-Tools 5,68 %. CP-SAT prova ótimo só em P-n16-k8 (450); gaps de 9,18 % (A) e 15,78 % (X) no limite de tempo.
- QUBO decomposto + SA (protocolo pré-registrado): viável só em P-n16-k8 (melhor 483 = 7,33 %; média 491,6 = 9,24 %); **0/5 viáveis em A e X**. QUBO global: nenhuma leitura viável (N=560 e 2.275); X pulado (N=50.102). Causa: termo de capacidade com folga. Sem esse termo (pós-hoc): 54/54 viáveis, mas a qualidade cai com o tamanho do cluster.

### 4.2 Trilha B (run `50121528631`, 4 vCPU AMD EPYC 9V74, Python 3.11.18; 93 s de benchmark)
Custo em metros (OSRM). Referência = 227.108 m (`pyvrp_hgs_10s`, 9 rotas). Todas as 14 execuções foram viáveis segundo o verificador independente.

| Grupo | Solver | Execuções | Melhor (m) | Média (m) | Gap melhor vs ref. | Gap médio vs ref. |
|---|---|--:|--:|--:|--:|--:|
| baseline | greedy_nn | 1 | 323.890 | 323.890 | 42,61 % | 42,61 % |
| baseline | ortools_gls_10s | 1 | 231.101 | 231.101 | 1,76 % | 1,76 % |
| baseline | pyvrp_hgs_10s | 5 | 227.108 | 227.108 | 0,00 % | 0,00 % |
| exato (limite 30 s) | cpsat_30s | 1 | 259.244 | 259.244 | 14,15 % | 14,15 % |
| QUBO experimental | qubo_exp_nocap_s4 (SA, 5 sementes) | 5 | 268.601 | 271.588 | 18,27 % | 19,59 % |
| QUBO experimental | exact_seq_s4 (mesmos clusters, sequência exata) | 1 | 266.605 | 266.605 | 17,39 % | 17,39 % |

Leitura: o solver clássico (PyVRP) é a referência funcional e chega ao mesmo custo nas 5 sementes. O QUBO+SA fica ~18–20 % acima, e a sequência exata sobre os mesmos clusters (17,4 %) mostra que a perda vem principalmente do agrupamento e não da sequência. A "referência" é o melhor valor encontrado, não um ótimo provado (o CP-SAT não provou ótimo).

### 4.3 Emissões ESTIMADAS (não medidas)
Modelo e limites em [EMISSIONS_MODEL.md](EMISSIONS_MODEL.md). Para a rota de referência (227,108 km, perfil `van_diesel`): **55 / 73 / 91 kg CO2 fóssil estimados** (baixo/central/alto consumo). Para o `greedy_nn` (323,89 km): 78 / 104 / 130 kg. Esses valores são proporcionais à distância por construção e dependem de hipóteses de consumo e densidade sem fonte verificada. **Não são medições nem prova de redução de emissões**; o KPI legado de "redução %" foi removido do MVP.

## 5. Resultados negativos e limites
- QUBO+SA não é competitivo com solvers clássicos em nenhuma instância (Trilha A e B). Nada quântico foi executado.
- QUBO decomposto no protocolo original falha em instâncias maiores (0/5 viáveis em A e X).
- Trilha B: uma instância, demandas sintéticas, uma execução do protocolo, 40 clientes, sem BKS. Não generaliza para operação real nem para LoggiBUD.
- Trilha A: três instâncias, uma execução por protocolo, sem intervalos de confiança.
- Solvers com limite de tempo variam entre máquinas (ex.: PyVRP em X-n101-k25).
- Fatores IPCC conferidos via Regulamento (UE) 601/2012; PDF primário do IPCC não aberto.
- Nenhum terceiro reproduziu os resultados ainda.

## 6. Matriz de rastreabilidade (requisito → teste → evidência → critério)

| Requisito | Teste / mecanismo | Evidência | Critério |
|---|---|---|---|
| Dados com proveniência e hash | `tests/test_data_layer.py`, `data_layer/sources.py` | E2A_ACQUISITION; SHA-256 do PBF verificado no run `50121528631` | Fonte, licença, versão, SHA-256, natureza declarados |
| Limitação LoggiBUD explícita | `test_data_layer.py` (fonte e leitor/fixture) | run `50115088605` | Sem hash inventado |
| Verificador independente | `tests/` do verificador | Todas as soluções reportadas passaram pelo verificador | Cobertura única, capacidade, depósito |
| QUBO corretamente formulado | enumeração completa em 4 instâncias minúsculas | S04_RESULTS.md | Mínimo do QUBO = ótimo exato |
| Matriz viária reproduzível | `tests/test_e2c_trackb.py` (OSRM falso; recusa servidor público) | `trackb_prepared_instance.json` + run `50121528631` | Mesma semente → mesmo `content_sha256` |
| Trilhas separadas | `contract.validate` (teste de contrato) | contrato `hlq.benchmark-results/1` | Trilha B sem BKS |
| Benchmark multissolver | `benchmark.py` + protocolos pré-registrados | `results/*.json`; runs `50106406185`, `50109851612`, `50121528631` | Reprodução independente dos agregados (Trilha A confirmada) |
| Emissões estimadas, sem % de redução | `tests/test_e2c_emissions.py`, `test_e2c_trackb.py` | EMISSIONS_MODEL.md | Hipóteses, fatores, fontes e unidades declarados |
| Dashboard lê só o contrato | teste do adaptador; AppTest manual (Trilhas A e B) | `dashboard/dashboard.py` | Sem dados embutidos |

## 7. Proposta de TRL (decisão do proprietário)

TRL avaliado por subsistema, sem extrapolação entre eles (base: [TRL_ASSESSMENT.md](../audit/TRL_ASSESSMENT.md)).

| Subsistema | Proposta | Justificativa |
|---|---|---|
| **Núcleo logístico** (dados com hash, matriz original e OSRM, solvers clássicos, verificador, métricas, relatório) | **Elegível a TRL 4, com ressalvas** | Componentes validados em ambiente de laboratório controlado (runner do Actions) com dados de fonte pública, verificador independente, e reprodução comprovada da Trilha A (dois runs com os mesmos agregados) e verificação do hash na Trilha B. Ressalvas: demandas da Trilha B são sintéticas; LoggiBUD não exercitado; apenas 3 + 1 instâncias; sem reprodução por terceiros; risco de retenção do PBF datado. |
| QUBO + SA clássico (modalidade experimental) | Não proposto para TRL 4 (≈ TRL 3: prova de conceito com resultado negativo) | Viabilidade só com decomposição e sem termo de capacidade; qualidade bem pior que a clássica. |
| Subsistema quântico (QPU/híbrido) | **TRL 2** (inalterado) | Nada foi executado em hardware ou serviço quântico. |
| Camada de segurança / PQC | **TRL 1** (inalterado) | Simulação didática; não exercitada. |
| Sistema integrado completo | **Abaixo de TRL 4** (≈ TRL 2–3) | Depende de quântico e segurança, não exercitados. TRL 4 do núcleo **não** se estende ao sistema completo. |

Critérios de S10 atendidos: relatório consolidado; matriz de rastreabilidade; fronteira declarada; declaração limitada ao núcleo logístico. Pendências para consolidar: revisão externa consolidada, reprodução independente, dados reais de demanda (ou LoggiBUD acessível) e mais instâncias na Trilha B.
